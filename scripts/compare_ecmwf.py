"""Uji lanjutan 1 dan 2: WhoCry lawan prakiraan ECMWF sendiri dan lawan alat ukur bandara. Rancangan: reports/uji_lanjutan_rancangan.md.

    python scripts/compare_ecmwf.py download      # 261 prakiraan, dua hari kuota gratis Open-Meteo; bisa dilanjutkan kapan saja
    python scripts/compare_ecmwf.py stations      # laporan bandara Semarang dan YIA
    python scripts/compare_ecmwf.py predict       # XGBoost dan GRU dengan masukan seperti live, pada waktu terbit yang sama

Hasilnya diolah oleh scripts/follow_up_report.py.
"""

import argparse
import dataclasses
import gzip
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from full_experiment import config, load, stay_awake
from screen_models import xgb_inputs
from whocry import settings
from whocry.data.openmeteo import _get, make_session
from whocry.data.stations import request_iem
from whocry.features.build import DYNAMIC_NAMES, TARGET_NAMES, WIND_IDX, inverse_targets, to_array
from whocry.realtime.predict import FETCH_VARS
from whocry.train import make_model

SINGLE_RUNS_URL = "https://single-runs-api.open-meteo.com/v1/forecast"
META_URL = "https://api.open-meteo.com/data/ecmwf_ifs/static/meta.json"
RUNS = pd.date_range("2025-01-02", "2026-12-18", freq="66h")      # 66 jam: jam mulai 00, 18, 12, 06 UTC bergantian
DAY_LIMIT, PAUSE_S = 8500, 45                                     # di bawah batas gratis 10.000 per hari dan 5.000 per jam
DELAY_H = 7                                                       # prakiraan baru tersedia sekitar 6 jam 35 menit setelah jam mulainya
LAGS = np.arange(DELAY_H, DELAY_H + 6)                            # waktu terbit yang dilayani satu prakiraan, sampai prakiraan berikutnya tersedia
AIRPORTS = {"WAHS": "2023-01-01", "WAHI": "2025-10-01"}           # Semarang sejak 2023 untuk memilih jendela koreksi bias; YIA baru mulai 28 Oktober 2025


def spread(items):
    """Urutan yang menyebar: bila unduhan terhenti, bagian yang sudah ada tetap mewakili seluruh masa uji."""
    n = len(items)
    bits = max(1, (n - 1).bit_length())
    return [items[i] for i in (int(f"{j:0{bits}b}"[::-1], 2) for j in range(2 ** bits)) if i < n]


def do_download(a):
    stay_awake()
    folder, ledger = a.work / "ecmwf", a.work / "kuota.json"
    folder.mkdir(parents=True, exist_ok=True)
    locations = pd.read_csv(settings.LOCATIONS_CSV, dtype={"adm2": str})
    used = json.loads(ledger.read_text()) if ledger.exists() else {}
    weight, session, checked = len(locations) * len(FETCH_VARS) / 10, make_session(), 0
    for run in spread(list(RUNS)):
        out = folder / f"{run:%Y%m%d%H}.json.gz"
        if out.exists():
            continue
        while used.get(day := f"{pd.Timestamp.now(tz='UTC'):%Y-%m-%d}", 0) + weight > DAY_LIMIT:
            time.sleep(60)                                        # kuota harian dihitung ulang mulai 00 UTC
        if time.time() - checked > 600:                           # catat kapan tiap prakiraan baru benar-benar tersedia
            checked = time.time()
            m = _get(session, META_URL, {})
            with open(a.work / "ketersediaan.jsonl", "a") as f:
                f.write(json.dumps({k: m[f"last_run_{k}_time"] for k in ("initialisation", "availability")}) + "\n")
        t0 = time.time()
        payload = _get(session, SINGLE_RUNS_URL, dict(
            latitude=",".join(map(str, locations["lat"])), longitude=",".join(map(str, locations["lon"])),
            hourly=",".join(FETCH_VARS), models=settings.OPENMETEO_MODEL, run=f"{run:%Y-%m-%dT%H:%M}", forecast_days=2))
        assert len(payload) == len(locations) and all(d["hourly"]["time"][0] == f"{run:%Y-%m-%dT%H:%M}" and len(d["hourly"]["time"]) == 48 for d in payload)
        part = out.with_suffix(".sementara")
        part.write_bytes(gzip.compress(json.dumps([d["hourly"] for d in payload]).encode()))
        part.replace(out)
        used[day] = used.get(day, 0) + weight
        ledger.write_text(json.dumps(used))
        print(f"{time.strftime('%d %H.%M.%S')}  {run:%Y-%m-%d %H} UTC  kuota hari ini {used[day]:.0f}", flush=True)
        time.sleep(max(0, PAUSE_S - (time.time() - t0)))
    print("selesai", len(list(folder.glob("*.json.gz"))), "dari", len(RUNS), flush=True)


def do_stations(a):
    """Laporan METAR mentah; suhu, kelembapan, dan kode cuaca."""
    folder = a.work / "stasiun"
    folder.mkdir(parents=True, exist_ok=True)
    for icao, start in AIRPORTS.items():
        if not (folder / f"{icao}.csv").exists():
            text = request_iem(make_session(), icao, start, "2026-12-27", ("tmpc", "relh", "wxcodes"))
            (folder / f"{icao}.csv").write_text(text, encoding="utf-8", newline="")
            time.sleep(5)


def read_run(path, locations):
    """Satu prakiraan: nilai ternormalisasi log hujan [48, L, F] seperti keluaran to_array, dalam urutan DYNAMIC_NAMES."""
    hourly = json.loads(gzip.decompress(path.read_bytes()))
    frame = pd.concat([pd.DataFrame(h).assign(adm2=a) for a, h in zip(locations["adm2"], hourly)], ignore_index=True)
    frame["time"] = pd.to_datetime(frame["time"])
    frame[FETCH_VARS] = frame[FETCH_VARS].astype("float32")
    return to_array(frame, locations)


def as_issued(data, times, run, forecast, x_scaler):
    """Data seperti yang terlihat saat terbit: arsip sampai R+5, prakiraan R sesudahnya. Baris keluaran: LAGS x lokasi."""
    r, first = times.get_loc(run), DELAY_H - data.n_in + 1        # jam pertama yang dipakai, relatif terhadap R
    keep = slice(r + first, r + LAGS[-1] + 1)
    X, wind, new = data.X[keep].copy(), data.wind[keep].copy(), slice(6 - first, None)
    X[new], wind[new] = x_scaler.transform(forecast[6:LAGS[-1] + 1]), forecast[6:LAGS[-1] + 1][..., WIND_IDX]
    view = dataclasses.replace(data, X=X, wind=wind, T_feat=data.T_feat[keep])
    rows = np.array([(lag - first, l) for lag in LAGS for l in range(data.n_locations)])
    return view, rows


def do_predict(a):
    import xgboost as xgb

    torch.set_num_threads(a.threads)
    locations = pd.read_csv(settings.LOCATIONS_CSV, dtype={"adm2": str})
    data, index, meta = load(a.full, "S4", test=True)
    times, test, L = meta["times"], index["test"], len(locations)
    assert np.array_equal(test[:, 0], np.repeat(np.arange(test[0, 0], test[-1, 0] + 1), L)) and np.array_equal(test[:L, 1], np.arange(L))
    runs = [r for r in RUNS if (a.work / "ecmwf" / f"{r:%Y%m%d%H}.json.gz").exists()]
    n, K, fc, trees, nets, gap, same = len(LAGS) * L, data.n_targets, [], [], [], [], []
    for run in runs:
        forecast, hours = read_run(a.work / "ecmwf" / f"{run:%Y%m%d%H}.json.gz", locations)
        assert hours[0] == run and np.isfinite(forecast[1:]).all()
        view, rows = as_issued(data, times, run, forecast, meta["x_scaler"])
        trees.append(xgb_inputs(view, rows))
        nets.append(view.batch_inputs(rows))
        real = meta["x_scaler"].inverse(data.X[times.get_loc(run):times.get_loc(run) + 48])
        same.append((np.abs(forecast - real)[..., :3] < 0.051).all(axis=2).mean(axis=1) > 0.5)      # jam yang arsipnya berasal dari prakiraan ini
        f, r = (np.concatenate([x[..., :3], np.expm1(x[..., 3:4])], axis=2) for x in (forecast[..., :K], real[..., :K]))
        gap.append((f - r)[LAGS])
        fc.append(np.stack([f[lag + 1:lag + 25].transpose(1, 0, 2) for lag in LAGS]).reshape(n, 24, K))
    issue = np.array([times.get_loc(r) + lag for r in runs for lag in LAGS])
    out = a.work / "uji1"
    out.mkdir(exist_ok=True)
    save = lambda name, p: np.save(out / f"{name}.npy", p.astype("float32"))
    same = np.stack(same)                                                                             # [run, 48]
    np.savez_compressed(out / "baris.npz", run=np.array(runs, "datetime64[ns]"), row=((issue - test[0, 0])[:, None] * L + np.arange(L)).ravel(),
                        same=np.stack([same[i, lag + 1:lag + 25] for i in range(len(runs)) for lag in LAGS]), same_run=same, gap=np.stack(gap).astype("float32"))
    save("ecmwf", np.concatenate(fc))
    x, d = np.concatenate(nets), xgb.DMatrix(np.concatenate(trees), nthread=a.threads)
    for seed in range(2):
        p = np.empty((len(x), 24, K), "float32")
        for f in (a.full / "model" / f"xgboost_S4_d6_s{seed}").glob("h*_k*.ubj"):
            p[:, int(f.stem[1:3]) - 1, int(f.stem[-1])] = xgb.Booster({"nthread": a.threads}, model_file=f).predict(d)
        save(f"xgboost_s{seed}", inverse_targets(p, meta["x_scaler"]))
    for seed in range(3):
        model = make_model(config("gru", seed), data)
        model.load_state_dict(torch.load(a.full / "model" / f"gru_S4_s{seed}.pt"))
        with torch.no_grad():
            p = np.concatenate([model.eval()(torch.from_numpy(b)).numpy() for b in np.array_split(x, max(1, len(x) // 4096))])
        save(f"gru_s{seed}", inverse_targets(p, meta["x_scaler"]))
    print(len(runs), "prakiraan,", len(x), "baris", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("task", choices=["download", "stations", "predict"])
    ap.add_argument("--work", type=Path, default=settings.ROOT / "outputs" / "lanjutan")
    ap.add_argument("--full", type=Path, default=settings.ROOT / "outputs" / "penuh", help="folder uji penuh: data dan model")
    ap.add_argument("--threads", type=int, default=4)
    a = ap.parse_args()
    {"download": do_download, "stations": do_stations, "predict": do_predict}[a.task](a)


if __name__ == "__main__":
    main()
