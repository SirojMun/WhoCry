"""Kalibrasi peluang hujan: jumlah hujan prediksi per 6 jam -> peluang hujan >= 1 mm yang sebenarnya.

Model dilatih dengan MSE, jadi angka mm-nya cenderung terlalu kecil dan tidak bisa dibaca sebagai peluang.
Regresi isotonik memetakan angka itu ke seberapa sering hujan benar-benar turun, terpisah untuk tiap
jendela (0-6, 6-12, 12-18, 18-24 jam ke depan). Memakai tahun 2024 (validasi); data 2025+ tetap untuk uji akhir.

    python scripts/fit_rain_chance.py --model-dir <data-live>/models/current [--data hourly.parquet]

Keluaran: config/peluang_hujan_ecmwf.json, termasuk hasil uji silang antar-bulan. Aplikasi sejak 28 Desember 2026 memakai
config/peluang_hujan.json dari scripts/fit_rain_chance_station.py, yang disesuaikan dengan laporan bandara.
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression

from whocry import settings
from whocry.features.build import sample_index
from whocry.realtime.app_data import RAIN_EVENT_MM, window_totals
from whocry.realtime.predict import load_artifact
from whocry.realtime.retrain_live import build_data
from whocry.train import predict

GRID = [0, 0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1, 1.5, 2, 3, 4, 5, 7, 10, 15, 20, 30]   # mm per jendela
BINS = [0, 0.2, 0.4, 0.6, 0.8, 1.0001]
WET_MONTHS = (11, 12, 1, 2, 3, 4)


def fit_curves(total, event):
    """Satu kurva peluang per jendela (selalu naik), disimpan pada titik GRID."""
    return np.stack([IsotonicRegression(y_min=0, y_max=1, out_of_bounds="clip")
                     .fit(total[:, w], event[:, w]).predict(GRID) for w in range(total.shape[1])])


def apply_curves(curves, total):
    return np.stack([np.interp(total[:, w], GRID, curves[w]) for w in range(total.shape[1])], axis=1)


def reliability(p, event):
    """Peluang yang disebut dan kejadian nyata (%) per kelompok peluang."""
    b = np.digitize(p, BINS[1:-1])
    return [dict(disebut=round(100 * p[b == i].mean(), 1), terjadi=round(100 * event[b == i].mean(), 1), n=int((b == i).sum()))
            for i in range(len(BINS) - 1) if (b == i).any()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=settings.DATA_DIR / "processed" / "hourly.parquet")
    ap.add_argument("--model-dir", type=Path, required=True)
    ap.add_argument("--year", type=int, default=2024)
    ap.add_argument("--stride", type=int, default=3, help="jarak antarwaktu terbit (jam)")
    ap.add_argument("--out", type=Path, default=settings.ROOT / "config" / "peluang_hujan_ecmwf.json")
    a = ap.parse_args()

    locations = pd.read_csv(settings.LOCATIONS_CSV, dtype={"adm2": str, "adm4_bmkg": str})
    hourly = pd.read_parquet(a.data)
    hourly = hourly[hourly["time"].dt.year == a.year].astype({"adm2": str})
    art = load_artifact(a.model_dir, locations)
    data, times = build_data(hourly, locations, art)
    idx = sample_index(data.X, (0, len(times) - 1), stride=a.stride)
    y, p = predict(art["model"], data.precompute(), idx, art["x_scaler"])
    total, event = window_totals(p[..., 3]), window_totals(y[..., 3]) >= RAIN_EVENT_MM
    month = times[idx[:, 0]].month.to_numpy()

    # Uji silang: kurva dari bulan ganjil dinilai pada bulan genap, dan sebaliknya.
    cv = np.zeros(total.shape)
    for fold in (0, 1):
        cv[month % 2 == fold] = apply_curves(fit_curves(total[month % 2 != fold], event[month % 2 != fold]), total[month % 2 == fold])
    wet = np.isin(month, WET_MONTHS)
    base = np.where(wet[:, None], event[wet].mean(0), event[~wet].mean(0))
    test = dict(semua=reliability(cv, event), november_april=reliability(cv[wet], event[wet]),
                mei_oktober=reliability(cv[~wet], event[~wet]),
                lebih_baik_dari_frekuensi_musiman_pct=round(100 * (1 - ((cv - event) ** 2).mean() / ((base - event) ** 2).mean()), 1))
    out = dict(model=art["name"], tahun=a.year, sampel=len(idx), kejadian=f"hujan >= {RAIN_EVENT_MM:g} mm per 6 jam",
               mm=GRID, peluang=fit_curves(total, event).round(4).tolist(), uji_silang=test)
    a.out.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    for k, v in test.items():
        print(k, "->", " | ".join(f"disebut {r['disebut']:.0f}% terjadi {r['terjadi']:.0f}% (n={r['n']})" for r in v)
              if isinstance(v, list) else v)
    print("tersimpan", a.out)


if __name__ == "__main__":
    main()
