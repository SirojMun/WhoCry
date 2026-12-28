"""Peluang hujan di aplikasi, disesuaikan dengan hujan yang benar-benar dilaporkan bandara.

Kalibrasi lama (scripts/fit_rain_chance.py) memakai data ECMWF sebagai kenyataan, sehingga angkanya terlalu yakin (reports/uji_lanjutan.md bagian 2).
Di sini jumlah hujan 6 jam menurut aplikasi (rata-rata GRU dan prakiraan ECMWF) dipetakan ke seberapa sering bandara Ahmad Yani, Semarang, melaporkan hujan.
Bentuk kurvanya dipilih dengan uji silang antarbulan pada 2024. Data 2025-2026 hanya untuk memeriksa hasilnya, di Semarang dan YIA.

    python scripts/fetch_rain_runs.py                 # prakiraan hujan ECMWF 2024
    python scripts/compare_ecmwf.py stations          # laporan bandara
    python scripts/fit_rain_chance_station.py --model-dir data/live/models/current

Keluaran: config/peluang_hujan.json
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

from compare_ecmwf import LAGS, RUNS as TEST_RUNS, as_issued, read_run
from fetch_rain_runs import OUT as RAIN_2024
from fit_rain_chance import GRID
from follow_up_report import Airport
from whocry import settings
from whocry.features.build import inverse_targets
from whocry.realtime.app_data import CALIBRATION, window_totals
from whocry.realtime.predict import load_artifact
from whocry.realtime.retrain_live import build_data

OLD = settings.ROOT / "config" / "peluang_hujan_ecmwf.json"
PORTS = {"Semarang": ("WAHS", "33.74"), "YIA": ("WAHI", "34.01")}
OFFSET_MM = 0.1                                   # log(hujan + 0,1 mm): hujan nol tetap punya nilai
BINS = (15, 30, 45, 60)                           # batas kelompok peluang (%) di halaman Akurasi


class Logistic:
    """p = 1 / (1 + exp(-(a + b log(mm + 0,1)))), satu kurva untuk keempat jendela."""

    def fit(self, mm, event):
        ok = np.isfinite(event)
        self.model = LogisticRegression(C=1e6).fit(np.log(mm[ok] + OFFSET_MM)[:, None], event[ok])
        return self

    def predict(self, mm):
        return self.model.predict_proba(np.log(np.ravel(mm) + OFFSET_MM)[:, None])[:, 1].reshape(np.shape(mm))


class LogisticPerWindow:
    """Seperti Logistic, tetapi tiap jendela punya kurva sendiri."""

    def fit(self, mm, event):
        self.parts = [Logistic().fit(mm[:, w], event[:, w]) for w in range(4)]
        return self

    def predict(self, mm):
        return np.stack([p.predict(mm[:, w]) for w, p in enumerate(self.parts)], axis=1)


class Isotonic:
    """Kurva bebas yang selalu naik, satu untuk keempat jendela."""

    def fit(self, mm, event):
        ok = np.isfinite(event)
        self.model = IsotonicRegression(y_min=0, y_max=1, out_of_bounds="clip").fit(mm[ok], event[ok])
        return self

    def predict(self, mm):
        return self.model.predict(np.ravel(mm)).reshape(np.shape(mm))


class Constant:
    """Selalu menyebut frekuensi rata-rata; pembanding paling sederhana."""

    def fit(self, mm, event):
        self.p = np.nanmean(event)
        return self

    def predict(self, mm):
        return np.full(np.shape(mm), self.p)


def rain_events(port, issued):
    """Ada laporan hujan dalam tiap jendela 6 jam [n, 4]; NaN bila laporannya tidak lengkap."""
    return port.wet[port.valid(issued)].reshape(-1, 4, 6).max(axis=2)          # max meneruskan NaN


def gru(art, x):
    with torch.no_grad():
        y = np.concatenate([art["model"](torch.from_numpy(b)).numpy() for b in np.array_split(x, max(1, len(x) // 4096))])
    return inverse_targets(y, art["x_scaler"])[..., 3]


def fit_data(art, hourly, locations, port, place):
    """Tahun 2024: jumlah hujan per jendela menurut aplikasi, kejadian di bandara, dan bulannya."""
    runs = {pd.Timestamp(r): np.array(v, "float64") for r, v in json.loads(RAIN_2024.read_text()).items() if v}
    data, times = build_data(hourly[(hourly["time"] >= "2024-03-01") & (hourly["time"] < "2025-01-01")], locations, art)
    issued = pd.DatetimeIndex([r + pd.Timedelta(hours=int(lag)) for r in runs for lag in LAGS])
    own = gru(art, data.batch_inputs(np.column_stack([times.get_indexer(issued), np.full(len(issued), place)])))
    ecmwf = np.array([mm[lag + 1:lag + 25] for mm in runs.values() for lag in LAGS])
    return window_totals((own + ecmwf) / 2), window_totals(own), rain_events(port, issued), issued


def test_data(art, hourly, locations, work):
    """2025-2026: 261 prakiraan uji lanjutan dengan masukan seperti saat berjalan. Keluaran per bandara, sama seperti fit_data."""
    data, times = build_data(hourly[hourly["time"] >= "2024-12-25"], locations, art)
    own, ecmwf, issued = [], [], []
    for run in TEST_RUNS:
        forecast, _ = read_run(work / "ecmwf" / f"{run:%Y%m%d%H}.json.gz", locations)
        view, rows = as_issued(data, times, run, forecast, art["x_scaler"])
        own.append(gru(art, view.batch_inputs(rows)).reshape(len(LAGS), len(locations), 24))
        rain = np.expm1(forecast[..., 3])
        ecmwf.append(np.stack([rain[lag + 1:lag + 25].T for lag in LAGS]))
        issued += [run + pd.Timedelta(hours=int(lag)) for lag in LAGS]
    own, ecmwf = np.concatenate(own), np.concatenate(ecmwf)
    return window_totals((own + ecmwf) / 2), window_totals(own), pd.DatetimeIndex(issued)


def brier(p, event, ok):
    return ((p - event) ** 2)[ok].mean()


def table(p, event, ok, bins=BINS):
    p, e = 100 * p[ok], event[ok]
    b = np.digitize(p, bins)
    return [dict(disebut=round(float(p[b == i].mean())), terjadi=round(float(100 * e[b == i].mean())), n=int((b == i).sum())) for i in range(len(bins) + 1) if (b == i).any()]


def old_chance(calib, mm):
    return np.stack([np.interp(mm[:, w], calib["mm"], calib["peluang"][w]) for w in range(4)], axis=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-dir", type=Path, required=True)
    ap.add_argument("--work", type=Path, default=settings.ROOT / "outputs" / "lanjutan")
    ap.add_argument("--out", type=Path, default=CALIBRATION)
    a = ap.parse_args()
    locations = pd.read_csv(settings.LOCATIONS_CSV, dtype={"adm2": str, "adm4_bmkg": str})
    place = {name: locations["adm2"].tolist().index(code) for name, (_, code) in PORTS.items()}
    ports = {name: Airport(a.work, icao, code) for name, (icao, code) in PORTS.items()}
    hourly = pd.read_parquet(settings.DATA_DIR / "processed" / "hourly.parquet", filters=[("time", ">=", pd.Timestamp("2024-03-01"))]).astype({"adm2": str})
    art, old = load_artifact(a.model_dir, locations), json.loads(OLD.read_text(encoding="utf-8"))

    mm, own, event, issued = fit_data(art, hourly, locations, ports["Semarang"], place["Semarang"])
    month, whole = issued.month.to_numpy(), np.isfinite(event)                # jendela yang laporannya tidak lengkap dilewati
    print(f"2024: {len(mm)} waktu terbit, {whole.sum()} jendela lengkap, hujan di {100 * event[whole].mean():.0f}%; per bulan", {int(m): int(whole[month == m].sum()) for m in np.unique(month)})
    score = {}
    for form in (Constant, Logistic, LogisticPerWindow, Isotonic):             # kurva dari bulan ganjil dinilai pada bulan genap, dan sebaliknya
        p = np.empty(event.shape)
        for fold in (0, 1):
            p[month % 2 == fold] = form().fit(mm[month % 2 != fold], event[month % 2 != fold]).predict(mm[month % 2 == fold])
        score[form] = brier(p, event, whole)
        print(f"  uji silang {form.__name__:18s} Brier {score[form]:.4f}", table(p, event, whole))
    print(f"  kalibrasi lama, GRU saja    Brier {brier(old_chance(old, own), event, whole):.4f}", table(old_chance(old, own), event, whole))
    form = min((Logistic, LogisticPerWindow, Isotonic), key=score.get)
    curve = form().fit(mm, event)
    grid = np.repeat(np.array(GRID, "float64")[:, None], 4, axis=1)
    curves = curve.predict(grid).T
    print("dipilih:", form.__name__, [f"{g:g} mm {100 * p:.0f}%" for g, p in zip(GRID, curves[0])])

    T, own, issued = test_data(art, hourly, locations, a.work)
    checks, all_p, all_e = {}, [], []
    for name, port in ports.items():
        e = rain_events(port, issued)
        ok, new, was = np.isfinite(e), np.stack([np.interp(T[:, place[name], w], GRID, curves[w]) for w in range(4)], axis=1), old_chance(old, own[:, place[name]])
        base = np.full(e.shape, event[whole].mean())
        checks[name] = dict(brier_baru=round(brier(new, e, ok), 4), brier_lama=round(brier(was, e, ok), 4), brier_frekuensi_2024=round(brier(base, e, ok), 4), kelompok=table(new, e, ok))
        print(f"2025-2026 {name}: hujan {100 * e[ok].mean():.0f}%, Brier baru {checks[name]['brier_baru']}, lama {checks[name]['brier_lama']}, selalu frekuensi 2024 {checks[name]['brier_frekuensi_2024']}")
        print("   baru", checks[name]["kelompok"], "\n   lama", table(was, e, ok))
        all_p.append(new[ok]); all_e.append(e[ok])
    p, e = np.concatenate(all_p), np.concatenate(all_e)
    out = dict(model=art["name"] + "+ecmwf", tahun=2024, sampel=int(whole.sum()), kejadian="bandara Ahmad Yani melaporkan hujan dalam 6 jam itu", bentuk=form.__name__,
               mm=GRID, peluang=curves.round(4).tolist(), uji_silang={f.__name__: round(s, 4) for f, s in score.items()},
               uji_bandara=table(p, e, np.ones(len(p), bool)), uji_2025_2026=checks)
    a.out.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print("dua bandara digabung", out["uji_bandara"], "\ntersimpan", a.out)


if __name__ == "__main__":
    main()
