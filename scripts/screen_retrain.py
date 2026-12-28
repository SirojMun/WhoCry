"""Seleksi strategi pelatihan ulang pada data sampel: simulasi walk-forward mingguan sepanjang 2024.

Memakai folder kerja dan model GRU S4 dari scripts/screen_models.py (dilatih pada 2017–2022):

    python scripts/screen_retrain.py --work <folder> --hidden 64 --seed 0 --run R2R-1

Jumlah sampel dikecilkan, tetapi ukuran batch ikut dikecilkan sehingga jumlah langkah gradien per pembaruan
kira-kira sama dengan simulasi penuh. Kerapatan data historis 2023–2024 disamakan dengan sampel 2017–2022.
"""

import argparse
from pathlib import Path

import numpy as np
import torch

from screen_models import load
from whocry.retrain import RetrainConfig, simulate
from whocry.train import TrainConfig, make_model, set_seed

SAMPLED = dict(batch_size=256, recent_max_samples=13_000, full_epochs=3, full_max_samples=50_000)
RUNS = {   # angka di belakang = perbarui tiap n minggu
    "R0": dict(strategy="R0"),
    "R1-1": dict(strategy="R1"),
    "R1-4": dict(strategy="R1", every=4),
    "R1-4-jendela": dict(strategy="R1", every=4, window_weeks=52),
    "R2-1": dict(strategy="R2"),
    "R2-4": dict(strategy="R2", every=4),
    "R3": dict(strategy="R3"),
    "R2R-1": dict(strategy="R2R"),
    "R2R-2": dict(strategy="R2R", every=2),
    "R2R-4": dict(strategy="R2R", every=4),
    "R2R-8": dict(strategy="R2R", every=8),
    "KONTROL-1": dict(strategy="R2R", old_data_only=True),   # latihan tambahan tanpa data baru
    "KONTROL-4": dict(strategy="R2R", old_data_only=True, every=4),
    "R4-1": dict(strategy="R4"),
    "R4-4": dict(strategy="R4", every=4),
    "EWC-1": dict(strategy="EWC"),
    "EWC-4": dict(strategy="EWC", every=4),
    "DRIFT": dict(strategy="DRIFT"),
    "COST": dict(strategy="COST"),
    "ONLINE": dict(strategy="ONLINE"),
    "ENS": dict(strategy="ENS"),
}
BLOCK_H = 72


def history_mask(data, index, meta, rng):
    """Semua jam sampel 2017–2022, ditambah blok acak 72 jam pada 2023–2024 dengan kerapatan yang sama."""
    T, start = len(meta["times"]), meta["bounds"]["val"][0]
    mask = np.zeros(T, dtype=bool)
    mask[np.unique(index["train"][:, 0])] = True
    valid = BLOCK_H - data.n_in - data.n_out + 1
    n_blocks = round(mask[:start].mean() * (T - start) / valid)
    for s in rng.choice(np.arange(start, T - BLOCK_H), n_blocks, replace=False):
        mask[s + data.n_in - 1:s + data.n_in - 1 + valid] = True
    return mask


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--run", required=True, choices=RUNS)
    ap.add_argument("--hidden", type=int, default=64)
    ap.add_argument("--reg", action="store_true", help="model awal = setelan teregularisasi")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--threads", type=int, default=3)
    a = ap.parse_args()
    torch.set_num_threads(a.threads)
    data, index, meta = load(a.work, "S4")
    cfg = TrainConfig(model="gru", hidden=a.hidden, dropout=0.2 if a.reg else 0.0, seed=a.seed)
    base = make_model(cfg, data)
    base.load_state_dict(torch.load(a.work / "pred" / f"gru_S4_h{a.hidden}{'r' if a.reg else ''}_s{a.seed}.pt"))
    set_seed(a.seed)
    weeks = simulate(base, lambda: make_model(cfg, data), data, meta,
                     RetrainConfig(**(SAMPLED | RUNS[a.run]), seed=a.seed), log=lambda *_: None,
                     history_mask=history_mask(data, index, meta, np.random.default_rng(0)))
    (a.work / "retrain").mkdir(exist_ok=True)
    weeks.assign(run=a.run, seed=a.seed).to_csv(a.work / "retrain" / f"{a.run}_s{a.seed}.csv", index=False)
    print(a.run, a.seed, "norm_mae", round(np.average(weeks["norm_mae"], weights=weeks["n"]), 4),
          "pembaruan", int(weeks["updated"].sum()), "detik", round(weeks["update_seconds"].sum()), flush=True)


if __name__ == "__main__":
    main()
