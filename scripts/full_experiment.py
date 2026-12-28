"""Uji penuh: latih 2017–2023, pilih setelan pada 2024, nilai pada 2025–2026. Rancangan: reports/uji_penuh_rancangan.md.

    python scripts/full_experiment.py prepare --work <folder>              # data sampai 2024, untuk melatih
    python scripts/full_experiment.py train-all --work <folder>            # semua model, tiga proses sekaligus
    python scripts/full_experiment.py prepare --work <folder> --test       # setelah data 2025–2026 diunduh
    python scripts/full_experiment.py test-all --work <folder>             # prediksi, SARIMA, dan pelatihan ulang

Satu langkah saja juga bisa, misalnya:

    python scripts/full_experiment.py train --work <folder> --model gru --variant S4 --seed 0
    python scripts/full_experiment.py retrain --work <folder> --run R2R-1 --seed 0

Hasil tiap langkah disimpan di <folder>, dan langkah yang sudah selesai dilewati, jadi bisa dilanjutkan bila terhenti.
"""

import argparse
import copy
import json
import pickle
import subprocess
import sys
import threading
import time
from collections import deque
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from run_experiment import load as load_hourly
from screen_models import FIT_DAYS, SARIMA_LOCS, _sarima_month, climatology, xgb_inputs
from whocry import settings
from whocry.features.build import inverse_targets, prepare
from whocry.retrain import RetrainConfig, simulate
from whocry.train import TrainConfig, fit, make_model, predict, set_seed

TEST_END = "2026-12-20 23:00"        # beberapa hari sebelum pengunduhan, supaya semua nilainya sudah final
SARIMA_STEP_H = 21                   # tidak habis dibagi 24, sehingga semua jam terbit terwakili
NAIVE = ("persistence", "seasonal_naive", "climatology")
DEPTHS, DEPTH_HOURS = (4, 6, 8), (1, 3, 6, 12, 24)
HOUR_BLOCKS = ((1, 2), (3, 6), (7, 13), (14, 24))     # pekerjaan XGBoost dipecah supaya bisa dibagi ke beberapa jalur
MAX_TREES = 2000                     # jam-jam pertama butuh jauh lebih banyak pohon daripada di data sampel
RUNS = {                             # angka di belakang = perbarui tiap n minggu
    "R0": dict(strategy="R0"),
    "R1-4-jendela": dict(strategy="R1", every=4, window_weeks=52),
    "R2R-1": dict(strategy="R2R"),
    "R2R-4": dict(strategy="R2R", every=4),
    "KONTROL-1": dict(strategy="R2R", old_data_only=True),     # latihan tambahan tanpa data baru
    "R4-1": dict(strategy="R4"),
    "ONLINE": dict(strategy="ONLINE", batch_size=256),         # sekitar 4 langkah kecil per hari, sama dengan seleksi
}


def config(model, seed):
    """Setelan pelatihan penuh, sama dengan kaggle/train.py."""
    return TrainConfig(model=model, hidden=128, layers=1, dropout=0.0, lr=1e-3, seed=seed, max_train_samples=1_000_000,
                       max_epochs=20 if model == "linear" else 30, patience=5)


def save(work, name, data, index, meta):
    """Dua array terbesar disimpan sebagai .npy, supaya bisa dipetakan dari disk dan dipakai bersama oleh beberapa proses."""
    np.save(work / f"{name}_X.npy", data.X)
    np.save(work / f"{name}_jam.npy", data._hourly)
    small = copy.copy(data)
    small.X = small._hourly = None
    with open(work / f"{name}.sementara", "wb") as f:
        pickle.dump((small, index, meta), f, protocol=5)
    (work / f"{name}.sementara").replace(work / f"{name}.pkl")


def load(work, variant, test=False):
    name = f"{variant}{'_uji' if test else ''}"
    with open(work / f"{name}.pkl", "rb") as f:
        data, index, meta = pickle.load(f)
    if data.X is None:
        data.X, data._hourly = (np.asarray(np.load(work / f"{name}_{k}.npy", mmap_mode="r")) for k in ("X", "jam"))
    return data, index, meta


def do_prepare(a):
    hourly, locations = load_hourly()
    hourly = hourly[hourly["time"] <= pd.Timestamp(TEST_END if a.test else "2024-12-31 23:00")]
    a.work.mkdir(parents=True, exist_ok=True)
    for variant in ("S0", "S4"):
        data, index, meta = prepare(hourly, locations, variant)
        if a.test:                       # model dilatih dengan berkas tanpa data uji; normalisasinya harus sama
            old = load(a.work, variant)[2]
            assert np.array_equal(old["x_scaler"].mean, meta["x_scaler"].mean) and np.array_equal(old["x_scaler"].std, meta["x_scaler"].std)
        data.precompute()
        save(a.work, f"{variant}{'_uji' if a.test else ''}", data, index, meta)
        print(variant, "fitur", data.n_features, {k: len(v) for k, v in index.items()}, meta["times"][-1], flush=True)
    if a.test:
        idx = index["test"]
        np.savez_compressed(a.work / "truth.npz", idx=idx, issued=meta["times"][idx[:, 0]].to_numpy(), adm2=locations["adm2"].to_numpy(str)[idx[:, 1]],
                            y=inverse_targets(data.batch(idx)[1], meta["x_scaler"]).astype("float32"))
        idx = index["val"]
        np.savez_compressed(a.work / "truth_val.npz", idx=idx, y=inverse_targets(data.batch(idx)[1], meta["x_scaler"])[..., 3].astype("float32"))


def train_xgboost(a, folder):
    """Satu model per (horizon, target); berhenti bila galat validasi tidak turun selama 15 pohon."""
    import xgboost as xgb

    data, index, _ = load(a.work, a.variant)
    jobs = [(h, k) for h in (a.hours or range(1, data.n_out + 1)) for k in range(data.n_targets)]
    jobs = [j for j in jobs if not (folder / f"h{j[0]:02d}_k{j[1]}.ubj").exists()]
    if not jobs:
        return
    folder.mkdir(parents=True, exist_ok=True)
    params = dict(objective="reg:squarederror", tree_method="hist", max_depth=a.depth, eta=0.1, subsample=0.8,
                  colsample_bytree=0.5, min_child_weight=20, seed=a.seed, nthread=a.threads)
    target = lambda part, h, k: data.X[index[part][:, 0] + h, index[part][:, 1], k]
    dt = xgb.QuantileDMatrix(xgb_inputs(data, index["train"]), nthread=a.threads)
    dv = xgb.QuantileDMatrix(xgb_inputs(data, index["val"]), ref=dt, nthread=a.threads)
    for h, k in jobs:
        t0 = time.time()
        dt.set_label(target("train", h, k))
        dv.set_label(target("val", h, k))
        b = xgb.train(params, dt, MAX_TREES, evals=[(dv, "val")], early_stopping_rounds=15, verbose_eval=False)
        part = folder / f"sementara_h{h:02d}_k{k}.ubj"
        b[: b.best_iteration + 1].save_model(part)
        part.replace(folder / f"h{h:02d}_k{k}.ubj")
        with open(folder / "ringkasan.jsonl", "a") as f:
            f.write(json.dumps(dict(h=h, k=k, val=b.best_score ** 2, pohon=b.best_iteration + 1, detik=round(time.time() - t0, 1))) + "\n")
        print(f"jam {h:2d} target {k}  val {b.best_score ** 2:.4f}  {b.best_iteration + 1} pohon  {time.time() - t0:.0f} detik", flush=True)


def do_train(a):
    torch.set_num_threads(a.threads)
    folder = a.work / "model"
    folder.mkdir(exist_ok=True)
    if a.model == "xgboost":
        return train_xgboost(a, folder / f"xgboost_{a.variant}_d{a.depth}_s{a.seed}")
    out = folder / f"{a.model}_{a.variant}_s{a.seed}"
    if out.with_suffix(".json").exists():
        return print(out.name, "sudah ada")
    data, index, _ = load(a.work, a.variant)
    checkpoint = out.with_suffix(".lanjut")
    model, history = fit(config(a.model, a.seed), data, index, log=lambda s: print(s, flush=True), checkpoint=checkpoint)
    torch.save(model.cpu().state_dict(), out.with_suffix(".pt"))
    out.with_suffix(".json").write_text(json.dumps(dict(
        model=a.model, variant=a.variant, seed=a.seed, val_loss=min(h["val_loss"] for h in history), epochs=len(history),
        seconds=sum(h["seconds"] for h in history), n_params=sum(p.numel() for p in model.parameters()), history=history)))
    checkpoint.unlink()
    print(out.name, "val", min(h["val_loss"] for h in history), "epoch", len(history), flush=True)


def predict_xgboost(folder, data, idx, x_scaler, threads):
    import xgboost as xgb

    p = np.empty((len(idx), data.n_out, data.n_targets), "float32")
    d = xgb.DMatrix(xgb_inputs(data, idx), nthread=threads)
    for f in folder.glob("h*_k*.ubj"):
        p[:, int(f.stem[1:3]) - 1, int(f.stem[-1])] = xgb.Booster({"nthread": threads}, model_file=f).predict(d)
    return inverse_targets(p, x_scaler)


def do_predict(a):
    """Prediksi data uji (semua variabel) dan prediksi hujan pada data validasi (untuk memilih ambang)."""
    torch.set_num_threads(a.threads)
    for d in ("pred", "val_rain"):
        (a.work / d).mkdir(exist_ok=True)
    whole = [f for f in (a.work / "model").glob("xgboost_*") if len(list(f.glob("h*.ubj"))) == 96]
    names = [f"{n}_S0_s0" for n in NAIVE] + [f.stem for f in (a.work / "model").glob("*.json")] + [f.name for f in whole]
    for variant in ("S0", "S4"):
        todo = [n for n in names if f"_{variant}_" in n and not (a.work / "val_rain" / f"{n}.npy").exists()]
        if not todo:
            continue
        data, index, meta = load(a.work, variant, test=True)
        for name in todo:
            t0, kind = time.time(), name.split(f"_{variant}_")[0]
            if kind not in ("climatology", "xgboost"):
                model = make_model(config(kind, 0), data)
                if kind not in NAIVE:
                    model.load_state_dict(torch.load(a.work / "model" / f"{name}.pt"))
            for part, folder in (("test", "pred"), ("val", "val_rain")):
                idx = index[part]
                if kind == "climatology":
                    p = inverse_targets(climatology(data, {"test": idx}, meta), meta["x_scaler"])
                elif kind == "xgboost":
                    p = predict_xgboost(a.work / "model" / name, data, idx, meta["x_scaler"], a.threads)
                else:
                    p = predict(model, data, idx, meta["x_scaler"])[1]
                np.save(a.work / folder / f"{name}.npy", (p if part == "test" else p[..., 3]).astype("float32"))
            print(name, round(time.time() - t0), "detik", flush=True)


def do_sarima(a):
    """SARIMA di 4 lokasi, dicocokkan ulang tiap awal bulan pada 28 hari terakhir; baris lain dibiarkan NaN."""
    data, index, meta = load(a.work, "S0", test=True)
    locs = pd.read_csv(settings.LOCATIONS_CSV, dtype={"adm2": str})["adm2"].tolist()
    idx, times = index["test"], meta["times"]
    issue = np.unique(idx[:, 0])[::SARIMA_STEP_H]
    row = {(t, l): i for i, (t, l) in enumerate(map(tuple, idx))}
    p, jobs, t0 = np.full((len(idx), data.n_out, data.n_targets), np.nan, "float32"), [], time.time()
    for l in map(locs.index, SARIMA_LOCS):
        for first in pd.date_range(times[issue[0]].normalize(), times[issue[-1]], freq="MS"):
            ts = issue[(times[issue] >= first) & (times[issue] < first + pd.offsets.MonthBegin())]
            start = times.get_loc(first)
            lo = start - 24 * FIT_DAYS
            for k in range(data.n_targets):
                jobs.append((data.X[lo:ts.max() + 1, l, k].astype("float64"), start - lo, ts - lo, (l, k, tuple(ts))))
    with ProcessPoolExecutor(a.threads) as ex:
        for (l, k, ts), out in ex.map(_sarima_month, jobs):
            p[[row[(t, l)] for t in ts], :, k] = out
    (a.work / "pred").mkdir(exist_ok=True)
    np.save(a.work / "pred" / "sarima_S0_s0.npy", inverse_targets(p, meta["x_scaler"]).astype("float32"))
    print("sarima", len(jobs), "pencocokan", round(time.time() - t0), "detik", flush=True)


def do_retrain(a):
    """Simulasi mingguan pada data uji, mulai dari GRU S4 yang dilatih pada 2017–2023."""
    torch.set_num_threads(a.threads)
    out = a.work / "retrain" / f"{a.run}_s{a.seed}.csv"
    if out.exists():
        return print(out.name, "sudah ada")
    out.parent.mkdir(exist_ok=True)
    data, _, meta = load(a.work, "S4", test=True)
    cfg = config("gru", a.seed)
    base = make_model(cfg, data)
    base.load_state_dict(torch.load(a.work / "model" / f"gru_S4_s{a.seed}.pt"))
    set_seed(a.seed)
    rcfg = RetrainConfig(**(dict(full_epochs=3, full_max_samples=200_000, seed=a.seed) | RUNS[a.run]))
    weeks = simulate(base, lambda: make_model(cfg, data), data, meta, rcfg, log=lambda s: print(s, flush=True))
    weeks.assign(run=a.run, seed=a.seed).to_csv(out, index=False)


def best_depth(work):
    """Kedalaman pohon dengan rata-rata galat kuadrat validasi terendah pada DEPTH_HOURS."""
    rows = pd.concat([pd.read_json(work / "model" / f"xgboost_S4_d{d}_s0" / "ringkasan.jsonl", lines=True).assign(depth=d) for d in DEPTHS])
    rows = rows[rows["h"].isin(DEPTH_HOURS)].drop_duplicates(["depth", "h", "k"], keep="last")
    table = rows.pivot_table(index="h", columns="depth", values="val")
    assert rows.groupby("depth").size().eq(len(DEPTH_HOURS) * 4).all()
    print(table.round(4).to_string(), "\nrerata", rows.groupby("depth")["val"].mean().round(5).to_dict(), flush=True)
    return int(rows.groupby("depth")["val"].mean().idxmin())


def run_job(a, job):
    """Satu perintah di proses sendiri dengan prioritas rendah, supaya komputer tetap nyaman dipakai."""
    logs, t0 = a.work / "log", time.time()
    logs.mkdir(exist_ok=True)
    name = "_".join(j.lstrip("-") for j in job.split())
    with open(logs / f"{name}.txt", "a", encoding="utf-8") as f:
        code = subprocess.run([sys.executable, __file__, *job.split(), "--work", str(a.work), "--threads", str(a.threads)], stdout=f, stderr=f,
                              creationflags=getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)).returncode
    print(f"{time.strftime('%d %H.%M')}  {name}: {'selesai' if code == 0 else f'GAGAL ({code})'}, {(time.time() - t0) / 60:.0f} menit", flush=True)
    return code == 0


def run_lanes(a, *orders, failed=None):
    """Beberapa jalur sekaligus; tiap jalur mengambil pekerjaan dari antrean pertama di susunannya yang belum kosong.

    Pekerjaan berupa fungsi menambah isi antrean, jadi jalur yang kehabisan pekerjaan menunggu fungsi itu selesai dulu.
    """
    lock, failed, adding = threading.Lock(), [] if failed is None else failed, []

    def lane(order):
        while True:
            with lock:
                job = next((q.popleft() for q in order if q), None)
                if callable(job):
                    adding.append(job)
            if job is None and not adding:
                return
            if job is None:
                time.sleep(5)
            elif callable(job):
                try:
                    job()
                finally:
                    adding.remove(job)
            elif not run_job(a, job):
                failed.append(job)

    with ThreadPoolExecutor(len(orders)) as ex:
        list(ex.map(lane, orders))
    if failed:
        sys.exit(f"{len(failed)} langkah gagal, lihat {a.work / 'log'}: {failed}")


def stay_awake():
    """Windows: cegah laptop tidur sendiri selama proses ini berjalan, hanya bila tercolok listrik."""
    if sys.platform == "win32":
        import ctypes

        power = (ctypes.c_byte * 12)()
        if ctypes.windll.kernel32.GetSystemPowerStatus(power) and power[0] == 1:
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)      # berlaku sampai proses ini berakhir


def do_train_all(a):
    """Satu jalur untuk XGBoost, sisanya untuk jaringan saraf; jalur yang selesai lebih dulu membantu yang lain."""
    stay_awake()
    nets = lambda s, pairs: [f"train --model {m} --variant {v} --seed {s}" for m, v in pairs]
    deep = (("gru", "S4"), ("lstm", "S4"), ("tcn", "S4"), ("gru", "S0"))
    linear = [j for s in range(3) for j in nets(s, (("linear", "S4"), ("linear", "S0")))]
    networks, trees, failed = deque(nets(0, deep[:1]) + linear + nets(0, deep[1:]) + nets(1, deep) + nets(2, deep)), deque(), []
    if a.only == "trees":
        networks.clear()

    def choose():
        """Setelah semua model pemilihan kedalaman jadi: pilih kedalaman, lalu tambahkan model lengkapnya ke antrean."""
        need = [a.work / "model" / f"xgboost_S4_d{d}_s0" / f"h{h:02d}_k{k}.ubj" for d in DEPTHS for h in DEPTH_HOURS for k in range(4)]
        while not all(f.exists() for f in need):
            if any("xgboost" in job for job in failed):
                return
            time.sleep(20)
        d = best_depth(a.work)
        print("kedalaman terpilih:", d, flush=True)
        trees.extend(f"train --model xgboost --depth {d}{more} --hours {' '.join(map(str, range(lo, hi + 1)))}"
                     for more in ("", " --variant S0", " --seed 1") for lo, hi in HOUR_BLOCKS)

    trees.extend([f"train --model xgboost --depth {d} --hours {h}" for h in DEPTH_HOURS for d in DEPTHS] + [choose])
    run_lanes(a, (trees, networks), *[(networks, trees)] * (a.lanes - 1), failed=failed)


def do_test_all(a):
    stay_awake()
    jobs = deque(["predict", "sarima"] + [f"retrain --run {r} --seed {s}" for s in range(3) for r in RUNS])
    run_lanes(a, *[(jobs,)] * a.lanes)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("task", choices=["prepare", "train", "train-all", "predict", "sarima", "retrain", "test-all"])
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--test", action="store_true", help="prepare: sertakan data uji")
    ap.add_argument("--model", default="gru", choices=["linear", "lstm", "gru", "tcn", "xgboost"])
    ap.add_argument("--variant", default="S4", choices=["S0", "S4"])
    ap.add_argument("--depth", type=int, default=4, help="xgboost: kedalaman pohon")
    ap.add_argument("--hours", type=int, nargs="*", help="xgboost: hanya horizon ini")
    ap.add_argument("--run", default="R0", choices=RUNS)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--lanes", type=int, default=3, help="train-all/test-all: proses bersamaan, masing-masing --threads utas")
    ap.add_argument("--only", choices=["trees"], help="train-all: hanya XGBoost")
    a = ap.parse_args()
    {"prepare": do_prepare, "train": do_train, "train-all": do_train_all, "predict": do_predict, "sarima": do_sarima,
     "retrain": do_retrain, "test-all": do_test_all}[a.task](a)


if __name__ == "__main__":
    main()
