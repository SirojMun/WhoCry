"""Seleksi model pada data sampel sebelum pelatihan penuh di Kaggle.

Latih: potongan acak 2017–2022 (replay/pool.parquet), early stopping: 2023, penilaian: 2024.
Data uji akhir (2025 dan sesudahnya) sengaja tidak disentuh.

    python scripts/screen_models.py prepare --pool <pool.parquet> --dense <folder parquet 2023–2024> --work <folder>
    python scripts/screen_models.py train --work <folder> --model gru --variant S4 --hidden 64 --seed 0
    python scripts/screen_models.py sarima --work <folder>
    python scripts/screen_models.py xgb-retrain --work <folder> --xgb-device cuda

Tiap run menulis prediksi 2024 ke <work>/pred/<nama>.npy dan ringkasannya ke <nama>.json;
scripts/screen_report.py mengolahnya menjadi laporan.
"""

import argparse
import json
import pickle
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from whocry import settings
from whocry.features.build import TARGET_NAMES, inverse_targets, prepare
from whocry.train import TrainConfig, fit, predict

TRAIN_END, VAL_END = "2022-12-31 23:00", "2023-12-31 23:00"
VAL_STEP_H, TEST_STEP_H = 29, 7      # tidak habis dibagi 24, sehingga semua jam terbit terwakili
SARIMA_LOCS = ["33.74", "33.07", "33.01", "34.71"]   # pantai utara, pegunungan, pantai selatan, pedalaman
SARIMA_EVERY = 3                     # setiap 3 waktu uji (21 jam)
FIT_DAYS = 28


def load_hourly(pool, dense):
    old = pd.read_parquet(pool)
    old["adm2"] = old["adm2"].astype(str)
    new = pd.concat([pd.read_parquet(p) for p in sorted(Path(dense).glob("*.parquet"))], ignore_index=True)
    old = old[old["time"] < new["time"].min()]
    return pd.concat([old, new[old.columns]], ignore_index=True)


def every(idx, hours):
    t = idx[:, 0]
    return idx[(t - t[0]) % hours == 0]


def do_prepare(a):
    locations = pd.read_csv(settings.LOCATIONS_CSV, dtype={"adm2": str, "adm4_bmkg": str})
    hourly = load_hourly(a.pool, a.dense)
    a.work.mkdir(parents=True, exist_ok=True)
    for variant in ("S0", "S4"):
        data, index, meta = prepare(hourly, locations, variant, train_end=TRAIN_END, val_end=VAL_END)
        full = {k: len(v) for k, v in index.items()}
        index = dict(train=index["train"], val=every(index["val"], VAL_STEP_H), test=every(index["test"], TEST_STEP_H))
        data.precompute()
        with open(a.work / f"{variant}.pkl", "wb") as f:
            pickle.dump((data, index, meta), f, protocol=5)
        print(variant, "fitur", data.n_features, "sampel penuh", full, "dipakai", {k: len(v) for k, v in index.items()})
    idx = index["test"]
    y = inverse_targets(data.batch(idx)[1], meta["x_scaler"])
    np.savez_compressed(a.work / "truth.npz", y=y.astype("float32"), idx=idx,
                        issued=meta["times"][idx[:, 0]].to_numpy(), adm2=locations["adm2"].to_numpy(str)[idx[:, 1]])


def load(work, variant):
    with open(work / f"{variant}.pkl", "rb") as f:
        return pickle.load(f)


def take_blocks(idx, frac, rng):
    """Sebagian potongan waktu (blok jam berurutan) dari sampel latih, untuk kurva belajar."""
    t = idx[:, 0]
    block = np.cumsum(np.diff(t, prepend=t[0]) > 1)
    keep = rng.permutation(block[-1] + 1)[: round(frac * (block[-1] + 1))]
    return idx[np.isin(block, keep)]


def save(work, name, p, **info):
    folder = work / ("pred" if info.get("frac", 1.0) == 1.0 else "pred_frac")
    folder.mkdir(exist_ok=True)
    np.save(folder / f"{name}.npy", p.astype("float32"))
    (folder / f"{name}.json").write_text(json.dumps(info))
    print(name, {k: v for k, v in info.items() if k in ("val_loss", "seconds", "epochs", "n_params")}, flush=True)


def climatology(data, index, meta):
    """Rerata periode latih per bulan (jendela 3 bulan), jam, dan lokasi."""
    hi = meta["bounds"]["train"][1] + 1
    X, times = data.X[:hi, :, : data.n_targets], meta["times"]
    table = np.stack([[np.nanmean(X[(((times[:hi].month - m + 1) % 12) < 3) & (times[:hi].hour == h)], axis=0)
                       for h in range(24)] for m in range(1, 13)])                   # [12, 24, L, K]
    tout = times[(index["test"][:, 0][:, None] + data._offsets_out).ravel()]
    loc = np.repeat(index["test"][:, 1], data.n_out)
    return table[tout.month - 1, tout.hour, loc].reshape(-1, data.n_out, data.n_targets)


def xgb_inputs(data, idx):
    """Masukan XGBoost: 24 jam terakhir tiap target + semua fitur pada jam terakhir."""
    K, n = data.n_targets, len(idx)
    x = np.empty((n, data.n_in * K + data.n_features - K), "float32")
    for i in range(0, n, 20_000):                # per potongan: jendela lengkapnya terlalu besar untuk memori
        a = data.batch_inputs(idx[i:i + 20_000])
        x[i:i + 20_000] = np.concatenate([a[:, :, :K].reshape(len(a), -1), a[:, -1, K:]], axis=1)
    return x


def xgb_table(data, idx):
    """Masukan dan target XGBoost; target [N, n_out, K]."""
    return xgb_inputs(data, idx), data.X[idx[:, :1] + data._offsets_out, idx[:, 1:], :data.n_targets]


def do_xgb_retrain(a, rounds=120):
    """XGBoost dilatih ulang tiap awal triwulan 2024: statis, semua data, atau jendela 52 minggu terakhir."""
    import xgboost as xgb

    data, index, meta = load(a.work, "S4")
    params = dict(objective="reg:squarederror", tree_method="hist", max_depth=4, eta=0.1, subsample=0.8,
                  colsample_bytree=0.5, min_child_weight=20, seed=a.seed, device=a.xgb_device, nthread=a.threads)
    test, T = index["test"], len(meta["times"])
    dense = np.array([(t, l) for t in range(meta["bounds"]["val"][0] + data.n_in - 1, T - data.n_out, 3)
                      for l in range(data.n_locations)])                             # 2023–2024, tiap 3 jam
    quarters = [meta["times"].get_loc(pd.Timestamp(2024, m, 1)) for m in (1, 4, 7, 10)] + [T]
    for mode in ("statis", "semua", "jendela"):
        t0, p = time.time(), np.empty((len(test), data.n_out, data.n_targets), "float32")
        for q, (lo, hi) in enumerate(zip(quarters[:-1], quarters[1:])):
            if mode == "statis" and q == 0:
                lo, hi = quarters[0], T
            elif mode == "statis":
                break
            seen = dense[(dense[:, 0] + data.n_out < lo) & (dense[:, 0] >= lo - 52 * 168)]
            train = {"statis": index["train"], "jendela": seen, "semua": np.concatenate([index["train"], seen])}[mode]
            rows = np.flatnonzero((test[:, 0] >= lo) & (test[:, 0] < hi))
            x, y = xgb_table(data, train)
            dt = xgb.QuantileDMatrix(x)
            ds = xgb.QuantileDMatrix(xgb_table(data, test[rows])[0], ref=dt)
            for h in range(data.n_out):
                for k in range(data.n_targets):
                    dt.set_label(y[:, h, k])
                    p[rows, h, k] = xgb.train(params, dt, rounds).predict(ds)
        (a.work / "pred_retrain").mkdir(exist_ok=True)
        np.save(a.work / "pred_retrain" / f"{mode}.npy", inverse_targets(p, meta["x_scaler"]).astype("float32"))
        print("xgboost", mode, f"{time.time() - t0:.0f} detik", flush=True)


def xgboost_model(data, index, seed, depth, device, rounds=300):
    """Satu model per (horizon, target)."""
    import xgboost as xgb

    K = data.n_targets
    (xt, yt), (xv, yv), (xs, _) = (xgb_table(data, index[k]) for k in ("train", "val", "test"))
    dt = xgb.QuantileDMatrix(xt)
    dv, ds = xgb.QuantileDMatrix(xv, ref=dt), xgb.QuantileDMatrix(xs, ref=dt)
    p, val, trees = np.empty((len(xs), data.n_out, K), "float32"), [], []
    params = dict(objective="reg:squarederror", tree_method="hist", max_depth=depth, eta=0.1, subsample=0.8,
                  colsample_bytree=0.5, min_child_weight=20, seed=seed, device=device,
                  nthread=torch.get_num_threads())
    for h in range(data.n_out):
        for k in range(K):
            dt.set_label(yt[:, h, k])
            dv.set_label(yv[:, h, k])
            b = xgb.train(params, dt, rounds, evals=[(dv, "val")], early_stopping_rounds=15, verbose_eval=False)
            p[:, h, k] = b.predict(ds, iteration_range=(0, b.best_iteration + 1))
            val.append(b.best_score ** 2)
            trees.append(b.best_iteration + 1)
    return p, float(np.mean(val)), int(np.sum(trees))


def do_train(a):
    torch.set_num_threads(a.threads)
    data, index, meta = load(a.work, a.variant)
    name = f"{a.model}_{a.variant}_h{a.hidden}{'r' if a.reg else ''}_s{a.seed}"
    t0 = time.time()
    info = dict(model=a.model, variant=a.variant, hidden=a.hidden, reg=a.reg, seed=a.seed, frac=a.frac)
    if a.frac < 1:
        name += f"_f{round(100 * a.frac)}"
        index["train"] = take_blocks(index["train"], a.frac, np.random.default_rng(a.seed))
    if a.model == "climatology":
        return save(a.work, name, inverse_targets(climatology(data, index, meta), meta["x_scaler"]), **info, seconds=0)
    if a.model == "xgboost":
        p, val, trees = xgboost_model(data, index, a.seed, a.hidden, a.xgb_device)
        return save(a.work, name, inverse_targets(p, meta["x_scaler"]), **info, val_loss=val, n_params=trees,
                    seconds=time.time() - t0)
    if a.model == "gnn":
        data.group = data.n_locations
    base = a.model.removesuffix("_res")
    cfg = TrainConfig(model=base, residual=base != a.model, hidden=a.hidden, seed=a.seed,
                      dropout=0.2 if a.reg else 0.0, lr=3e-4 if a.reg else 1e-3, weight_decay=1e-2 if a.reg else 1e-4,
                      max_epochs=a.epochs, patience=4, max_train_samples=a.samples, batch_size=a.batch_size)
    model, history = fit(cfg, data, index, log=lambda *_: None)
    seconds = time.time() - t0
    _, p = predict(model, data, index["test"], meta["x_scaler"])
    save(a.work, name, p, **info, seconds=seconds, epochs=len(history),
         val_loss=min((h["val_loss"] for h in history), default=None),
         n_params=sum(q.numel() for q in model.parameters()))
    if history and a.frac == 1:
        torch.save(model.cpu().state_dict(), a.work / "pred" / f"{name}.pt")


def _sarima_month(job):
    """Fit pada 28 hari sebelum awal bulan, lalu prakiraan 24 jam dari tiap waktu terbit di bulan itu."""
    import warnings

    from statsmodels.tsa.statespace.sarimax import SARIMAX

    warnings.filterwarnings("ignore")
    series, start, origins, tag = job                       # series mulai FIT_DAYS sebelum `start`
    kw = dict(order=(2, 0, 1), seasonal_order=(0, 1, 1, 24))   # batas stasioner bawaan: tanpa itu prakiraan hujan meledak
    mean, std = series[:start].mean(), max(series[:start].std(), 1e-3)
    z = (series - mean) / std
    fitted = SARIMAX(z[:start], **kw).fit(disp=False, maxiter=30, method="lbfgs")
    out = []
    for o in origins:                                       # o = posisi jam terbit di `series`
        window = z[max(0, o + 1 - 24 * 14):o + 1]           # 14 hari cukup untuk menginisialisasi filter
        out.append(SARIMAX(window, **kw).filter(fitted.params).forecast(24) * std + mean)
    return tag, np.array(out)


def do_sarima(a):
    data, index, meta = load(a.work, "S0")
    locs = pd.read_csv(settings.LOCATIONS_CSV, dtype={"adm2": str})["adm2"].tolist()
    idx, times = index["test"], meta["times"]
    issue = np.unique(idx[:, 0])[::SARIMA_EVERY]
    p = np.full((len(idx), data.n_out, data.n_targets), np.nan, "float32")
    row = {(t, l): i for i, (t, l) in enumerate(map(tuple, idx))}
    jobs, t0 = [], time.time()
    for adm2 in SARIMA_LOCS:
        l = locs.index(adm2)
        for month in range(1, 13):
            ts = issue[times[issue].month == month]
            first = times.get_loc(pd.Timestamp(2024, month, 1))
            lo = first - 24 * FIT_DAYS
            for k in range(data.n_targets):
                jobs.append((data.X[lo:ts.max() + 1, l, k].astype("float64"), first - lo, ts - lo, (l, k, tuple(ts))))
    with ProcessPoolExecutor(a.threads) as ex:
        for (l, k, ts), out in ex.map(_sarima_month, jobs):
            p[[row[(t, l)] for t in ts], :, k] = out
    save(a.work, "sarima_S0_h0_s0", inverse_targets(p, meta["x_scaler"]), model="sarima", variant="S0", hidden=0, seed=0,
         seconds=time.time() - t0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("task", choices=["prepare", "train", "sarima", "xgb-retrain"])
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--pool", type=Path)
    ap.add_argument("--dense", type=Path)
    ap.add_argument("--model", default="gru")
    ap.add_argument("--variant", default="S4", choices=["S0", "S4"])
    ap.add_argument("--hidden", type=int, default=64, help="ukuran tersembunyi; untuk xgboost = kedalaman pohon")
    ap.add_argument("--reg", action="store_true", help="setelan teregularisasi: dropout 0,2, lr 3e-4, weight decay 1e-2")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--frac", type=float, default=1.0, help="bagian data latih yang dipakai (kurva belajar)")
    ap.add_argument("--epochs", type=int, default=20)
    ap.add_argument("--samples", type=int, default=60_000, help="sampel acak per epoch")
    ap.add_argument("--batch-size", type=int, default=512)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--xgb-device", default="cpu", help="cuda bila ada GPU")
    a = ap.parse_args()
    {"prepare": do_prepare, "train": do_train, "sarima": do_sarima, "xgb-retrain": do_xgb_retrain}[a.task](a)


if __name__ == "__main__":
    main()
