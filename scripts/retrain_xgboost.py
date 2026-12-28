"""Uji lanjutan 3: XGBoost dilatih ulang berkala dengan data penuh. Rancangan: reports/uji_lanjutan_rancangan.md.

    python scripts/retrain_xgboost.py check                          # cara ini menghasilkan model yang sama dengan uji penuh?
    python scripts/retrain_xgboost.py train --cuts 2025-01-01 2025-10-01 2026-07-01

Tiap proses `train` mengerjakan tanggal pembaruannya berurutan, jadi beberapa proses bisa dijalankan bersamaan dengan tanggal berbeda.
Model yang sudah jadi dilewati.
"""

import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd

from full_experiment import load, stay_awake
from screen_models import xgb_inputs
from whocry import settings
from whocry.features.build import sample_index

CUTS = [f"{d:%Y-%m-%d}" for d in pd.date_range("2025-01-01", "2026-10-01", freq="QS")]
HOURS = (1, 3, 6, 9, 12, 18, 24)
EMBARGO_H = 24                       # nilai jam-jam terakhir sebelum pembaruan belum final
BASE = "xgboost_S4_d6_s0"            # model uji penuh
PARAMS = dict(objective="reg:squarederror", tree_method="hist", max_depth=6, eta=0.1, subsample=0.8, colsample_bytree=0.5, min_child_weight=20, seed=0)


def tree_counts(work):
    """Jumlah pohon tiap (jam, variabel) dari model uji penuh, hasil penghentian dini pada 2024."""
    return pd.read_json(work / "model" / BASE / "ringkasan.jsonl", lines=True).drop_duplicates(["h", "k"], keep="last").set_index(["h", "k"])["pohon"]


def last_target(times, cut):
    """Jam sasaran terakhir yang boleh dilatih untuk pembaruan pada tanggal `cut`."""
    return times.get_loc(pd.Timestamp(cut)) - EMBARGO_H - 1


def do_train(a):
    import xgboost as xgb

    stay_awake()
    data, index, meta = load(a.work, "S4", test=True)
    trees, test = tree_counts(a.work), index["test"]
    for cut in a.cuts:
        folder = a.out / cut
        folder.mkdir(parents=True, exist_ok=True)
        jobs = [(h, k) for h in a.hours for k in range(data.n_targets) if not (folder / f"h{h:02d}_k{k}.npy").exists()]
        if not jobs:
            continue
        t0, idx = time.time(), sample_index(data.X, (0, last_target(meta["times"], cut)))
        dt = xgb.QuantileDMatrix(xgb_inputs(data, idx), nthread=a.threads)
        rows = test[test[:, 0] >= meta["times"].get_loc(pd.Timestamp(cut))]
        ds = xgb.QuantileDMatrix(xgb_inputs(data, rows), ref=dt, nthread=a.threads)
        print(f"{cut}: {len(idx)} contoh sampai {meta['times'][idx[-1, 0] + data.n_out]}, dinilai pada {len(rows)}; siap {time.time() - t0:.0f} detik", flush=True)
        for h, k in jobs:
            t0 = time.time()
            dt.set_label(data.X[idx[:, 0] + h, idx[:, 1], k])
            b = xgb.train(PARAMS | {"nthread": a.threads}, dt, int(trees[h, k]))
            b.save_model(folder / f"h{h:02d}_k{k}.ubj")
            part = folder / f"sementara_h{h:02d}_k{k}.npy"
            np.save(part, b.predict(ds))                                     # skala ternormalisasi, urutan baris = waktu uji sejak `cut`
            part.replace(folder / f"h{h:02d}_k{k}.npy")
            print(f"{time.strftime('%d %H.%M')}  {cut} jam {h:2d} target {k}  {trees[h, k]} pohon  {time.time() - t0:.0f} detik", flush=True)


def do_check(a):
    """Latih satu model kecil dengan data 2017–2023: prediksinya harus sama dengan model uji penuh."""
    import xgboost as xgb

    data, index, meta = load(a.work, "S4", test=True)
    idx, some, (h, k) = index["train"], index["test"][::97], (24, 2)
    dt = xgb.QuantileDMatrix(xgb_inputs(data, idx), nthread=a.threads)
    dt.set_label(data.X[idx[:, 0] + h, idx[:, 1], k])
    b = xgb.train(PARAMS | {"nthread": a.threads}, dt, int(tree_counts(a.work)[h, k]))
    x = xgb_inputs(data, some)
    old = xgb.Booster(model_file=a.work / "model" / BASE / f"h{h:02d}_k{k}.ubj").predict(xgb.DMatrix(x))
    print("selisih terbesar terhadap model uji penuh:", np.abs(b.predict(xgb.DMatrix(x)) - old).max(), "| lewat QuantileDMatrix:",
          np.abs(b.predict(xgb.QuantileDMatrix(x, ref=dt)) - old).max(), "| simpangan baku tebakan:", old.std())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("task", choices=["check", "train"])
    ap.add_argument("--work", type=Path, default=settings.ROOT / "outputs" / "penuh")
    ap.add_argument("--out", type=Path, default=settings.ROOT / "outputs" / "lanjutan" / "latih_ulang")
    ap.add_argument("--cuts", nargs="+", default=CUTS)
    ap.add_argument("--hours", type=int, nargs="+", default=HOURS)
    ap.add_argument("--threads", type=int, default=4)
    a = ap.parse_args()
    {"check": do_check, "train": do_train}[a.task](a)


if __name__ == "__main__":
    main()
