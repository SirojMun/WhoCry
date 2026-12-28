"""Simulasi walk-forward strategi pelatihan ulang pada periode uji.

R0 statis · R1 latih ulang penuh dari nol · R2 fine-tune data terbaru · R3 R2 bila galat naik ·
R2R fine-tune data terbaru + replay sampel historis · R4 R2R dengan gerbang champion–challenger
(model baru hanya dipakai bila lebih baik pada minggu terakhir yang tidak ikut dilatih).

Pembanding dari referensi:
EWC fine-tune data terbaru dengan penalti Fisher agar bobot penting tidak bergeser (Kirkpatrick dkk. 2017) ·
DRIFT R2R bila uji Page–Hinkley pada galat harian memberi alarm ·
COST R2R bila akumulasi kenaikan galat melewati biaya pelatihan (gagasan Mahadevan & Mathioudakis 2024,
disederhanakan) · ONLINE langkah gradien kecil tiap hari dari data hari itu ·
ENS bobot daring antara model statis dan model ONLINE (gagasan OneNet, Zhang dkk. 2023, disederhanakan).
Frekuensi (`every`) dan jendela geser (`window_weeks`) berlaku untuk strategi mingguan.

Setiap minggu: (1) model saat ini memprediksi sampel minggu itu, galatnya dicatat;
(2) model diperbarui sesuai strategi, hanya memakai sampel yang targetnya sudah
diketahui pada akhir minggu itu (t + horizon <= akhir minggu).
"""

import copy
import time
from dataclasses import dataclass

import numpy as np
import pandas as pd
import torch
from torch import nn

from whocry.features.build import TARGET_NAMES, inverse_targets, sample_index
from whocry.train import device, iterate, predict

STRATEGIES = ("R0", "R1", "R2", "R3", "R2R", "R4", "EWC", "DRIFT", "COST", "ONLINE", "ENS")
DAILY = ("ONLINE", "ENS")
HOURS_PER_WEEK = 24 * 7


@dataclass
class RetrainConfig:
    strategy: str = "R2"
    finetune_weeks: int = 8       # R2/R3: jendela data terbaru
    finetune_epochs: int = 2
    finetune_lr: float = 3e-4
    full_epochs: int = 10         # R1: jumlah epoch latih ulang penuh
    full_max_samples: int = 500_000
    trigger_ratio: float = 1.1    # R3: ambang galat relatif terhadap galat validasi
    replay_ratio: float = 1.0     # R2R/R4: sampel historis acak per sampel terbaru
    replay_lr: float = 1e-4       # R2R/R4: lr kecil agar tidak "lupa" pola lama
    replay_epochs: int = 1
    gate_margin: float = 0.01     # R4: challenger harus >= 1% lebih baik dari champion
    batch_size: int = 1024
    seed: int = 0
    every: int = 1                # perbarui tiap n minggu
    window_weeks: int | None = None        # R1: hanya memakai n minggu terakhir (None = semua data)
    recent_max_samples: int | None = None  # batasi sampel terbaru per pembaruan (mode sampel)
    old_data_only: bool = False   # kontrol R2R: jumlah langkah sama, tetapi hanya data latih awal (tanpa data baru)
    ewc_lambda: float = 1.0       # 1 = data lama berbobot sama dengan data terbaru
    ph_delta: float = 0.25        # DRIFT: toleransi, dalam simpangan baku galat harian validasi
    ph_threshold: float = 5.0     # DRIFT: ambang alarm, satuan yang sama
    cost_budget: float = 0.2      # COST: akumulasi kenaikan galat relatif yang setara dengan satu pelatihan
    online_lr: float = 1e-4
    ens_eta: float = 5.0          # ENS: laju pembaruan bobot (exponentiated gradient)


def _fisher(model, data, idx, batch_size, rng):
    """Diagonal Gauss–Newton loss MSE pada data lama, ditaksir dengan proyeksi tanda acak."""
    dev = device()
    model = copy.deepcopy(model).train().to(dev)   # cuDNN butuh mode latih untuk backward RNN
    params = list(model.parameters())
    total, n = [torch.zeros_like(p) for p in params], 0
    for x, y in iterate(data, idx, batch_size, shuffle=True, rng=rng):
        out = model(x.to(dev))
        sign = torch.from_numpy(rng.choice([-1.0, 1.0], size=tuple(out.shape)).astype("float32")).to(dev)
        for acc, g in zip(total, torch.autograd.grad((out * sign).sum(), params)):
            acc += g ** 2
        n += y.numel()
    return [2 * t / n for t in total]


def _train_epochs(model, data, idx, epochs, lr, batch_size, rng, weight_decay=1e-4, penalty=None):
    dev = device()
    model.train().to(dev)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=weight_decay)
    loss_fn = nn.MSELoss()
    for _ in range(epochs):
        for x, y in iterate(data, idx, batch_size, shuffle=True, rng=rng):
            x, y = x.to(dev), y.to(dev)
            opt.zero_grad()
            loss = loss_fn(model(x), y)
            if penalty is not None:   # EWC: (lambda/2) * jumlah F * (theta - theta_lama)^2
                lam, fisher, anchor = penalty
                loss = loss + lam / 2 * sum((f * (p - a) ** 2).sum()
                                            for f, p, a in zip(fisher, model.parameters(), anchor))
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
    return model


@torch.no_grad()
def _norm_predict(model, data, idx, batch_size=4096):
    """Prediksi dan target dalam skala ternormalisasi."""
    dev = device()
    model.eval().to(dev)
    out = [(model(x.to(dev)).cpu().numpy(), y.numpy()) for x, y in iterate(data, idx, batch_size, shuffle=False)]
    return np.concatenate([p for p, _ in out]), np.concatenate([y for _, y in out])


def _daily_norm_mae(model, data, idx):
    """Rerata galat ternormalisasi per hari (24 jam waktu terbit)."""
    p, y = _norm_predict(model, data, idx)
    day = (idx[:, 0] - idx[0, 0]) // 24
    n = np.bincount(day)
    return np.bincount(day, np.abs(p - y).mean(axis=(1, 2)))[n > 0] / n[n > 0]


@torch.no_grad()
def _norm_mae(model, data, idx, batch_size=4096):
    dev = device()
    model.eval().to(dev)
    total, n = 0.0, 0
    for x, y in iterate(data, idx, batch_size, shuffle=False):
        total += (model(x.to(dev)).cpu() - y).abs().sum().item()
        n += y.numel()
    return total / max(n, 1)


class _PageHinkley:
    """Alarm bila galat harian (dibakukan terhadap periode validasi) naik secara menetap."""

    def __init__(self, delta, threshold):
        self.delta, self.threshold = delta, threshold
        self.reset()

    def reset(self):
        self.total = self.low = 0.0

    def add(self, z):
        self.total += z - self.delta
        self.low = min(self.low, self.total)
        return self.total - self.low > self.threshold


def simulate(base_model, model_factory, data, meta, rcfg, log=print, history_mask=None):
    """Jalankan satu strategi. model_factory() membuat model baru (untuk R1).

    history_mask [T] (opsional): jam yang boleh dipakai sebagai data historis (R1 tanpa jendela dan replay),
    agar kerapatan data lama dan baru sebanding saat memakai data sampel.

    Keluaran: DataFrame per minggu (per hari untuk ONLINE/ENS) berisi MAE per target (skala asli),
    apakah model diperbarui, durasi pembaruan, dan jumlah sampel yang dilatih (termasuk challenger yang ditolak).
    """
    if rcfg.strategy not in STRATEGIES:
        raise ValueError(rcfg.strategy)
    rng = np.random.default_rng(rcfg.seed)
    model = copy.deepcopy(base_model)
    T = data.X.shape[0]
    all_idx = sample_index(data.X, (0, T - 1), n_in=data.n_in, n_out=data.n_out)
    test_lo = meta["bounds"]["test"][0]
    val_lo, val_hi = meta["bounds"]["val"]
    val_idx = all_idx[(all_idx[:, 0] - data.n_in + 1 >= val_lo) & (all_idx[:, 0] + data.n_out <= val_hi)]
    ref_mae = _norm_mae(model, data, val_idx)
    in_history = np.ones(T, dtype=bool) if history_mask is None else np.asarray(history_mask, dtype=bool)
    kind = rcfg.strategy
    if kind == "EWC":
        old = all_idx[(all_idx[:, 0] + data.n_out < val_lo) & in_history[all_idx[:, 0]]]
        fisher = _fisher(model, data, old[rng.choice(len(old), min(len(old), 20_000), replace=False)],
                         rcfg.batch_size, rng)
        penalty = (rcfg.ewc_lambda, fisher, [p.detach().clone() for p in model.to(device()).parameters()])
    if kind == "DRIFT":
        daily = _daily_norm_mae(model, data, val_idx)
        detector, day_mean, day_std = _PageHinkley(rcfg.ph_delta, rcfg.ph_threshold), daily.mean(), daily.std()
    if kind == "ENS":
        weights, previous = np.full((2, data.n_targets), 0.5), None
    excess = 0.0

    def pick(idx, limit):
        return idx if not limit or len(idx) <= limit else idx[rng.choice(len(idx), limit, replace=False)]

    def learn(net, idx, epochs, lr, **kw):
        nonlocal trained
        trained += epochs * len(idx)
        return _train_epochs(net, data, idx, epochs, lr, rcfg.batch_size, rng, **kw)

    rows = []
    step = 24 if kind in DAILY else HOURS_PER_WEEK
    week_starts = range(test_lo + data.n_in - 1, T - data.n_out, step)
    for w, ws in enumerate(week_starts):
        we = ws + step  # eksklusif
        week_idx = all_idx[(all_idx[:, 0] >= ws) & (all_idx[:, 0] < we)]
        if len(week_idx) == 0:
            continue
        if kind == "ENS":
            pn, yn = _norm_predict(model, data, week_idx)
            both = np.stack([_norm_predict(base_model, data, week_idx)[0], pn])      # [2, N, H, K]
            pn = np.einsum("mk,mnhk->nhk", weights, both)
            y, p = inverse_targets(yn, meta["x_scaler"]), inverse_targets(pn, meta["x_scaler"])
            week_norm_mae = float(np.abs(pn - yn).mean())
            if previous is not None:   # target hari sebelumnya kini sudah teramati seluruhnya
                weights = weights * np.exp(-rcfg.ens_eta * previous)
                weights = weights / weights.sum(axis=0)
            previous = ((both - yn) ** 2).mean(axis=(1, 2))
        else:
            y, p = predict(model, data, week_idx, meta["x_scaler"])
            week_norm_mae = _norm_mae(model, data, week_idx)
        mae = np.abs(p - y).mean(axis=(0, 1))

        # Sampel yang targetnya sudah teramati di akhir minggu ini.
        known = all_idx[all_idx[:, 0] + data.n_out < we]
        recent = known[known[:, 0] >= we - rcfg.finetune_weeks * HOURS_PER_WEEK]
        updated, trained, t0 = False, 0, time.time()
        due = (w + 1) % rcfg.every == 0
        seen = known[known[:, 0] >= ws - data.n_out]   # tujuh hari terakhir yang targetnya sudah teramati
        if kind == "DRIFT":
            due = any([detector.add((e - day_mean) / day_std) for e in _daily_norm_mae(model, data, seen)])
            if due:
                detector.reset()
        elif kind == "COST":
            excess += max(_norm_mae(model, data, seen) / ref_mae - 1, 0)
            due = excess > rcfg.cost_budget
            if due:
                excess = 0.0
        if not due:
            pass
        elif kind in DAILY:
            fresh = known[known[:, 0] >= we - data.n_out - step]
            model, updated = learn(model, fresh, 1, rcfg.online_lr), True
        elif kind == "EWC":
            model = learn(model, pick(recent, rcfg.recent_max_samples), rcfg.finetune_epochs, rcfg.replay_lr, penalty=penalty)
            updated = True
        elif kind in ("R2R", "R4", "DRIFT", "COST"):
            # R4 menyisihkan minggu terakhir yang sudah teramati sebagai data uji gerbang. Sampel latih
            # berhenti n_out jam sebelum gerbang agar target latih tidak tumpang tindih dengan target gerbang.
            gate_start = we - data.n_out - HOURS_PER_WEEK
            gate = known[known[:, 0] >= gate_start] if rcfg.strategy == "R4" else known[:0]
            train_known = known[known[:, 0] < gate_start - data.n_out] if rcfg.strategy == "R4" else known
            recent_tr = train_known[train_known[:, 0] >= we - rcfg.finetune_weeks * HOURS_PER_WEEK]
            recent_tr = pick(recent_tr, rcfg.recent_max_samples)
            older = train_known[train_known[:, 0] < we - rcfg.finetune_weeks * HOURS_PER_WEEK]
            older = older[in_history[older[:, 0]]]
            n_rep = min(len(older), int(len(recent_tr) * rcfg.replay_ratio))
            mix = np.concatenate([recent_tr, older[rng.choice(len(older), n_rep, replace=False)]])
            if rcfg.old_data_only:
                first = older[older[:, 0] + data.n_out < val_lo]
                mix = first[rng.choice(len(first), min(len(first), len(mix)), replace=False)]
            challenger = learn(copy.deepcopy(model), mix, rcfg.replay_epochs, rcfg.replay_lr)
            if rcfg.strategy != "R4" or (
                    _norm_mae(challenger, data, gate) < (1 - rcfg.gate_margin) * _norm_mae(model, data, gate)):
                model, updated = challenger, True
        elif rcfg.strategy == "R1":
            pool = known[in_history[known[:, 0]]] if rcfg.window_weeks is None else \
                known[known[:, 0] >= we - rcfg.window_weeks * HOURS_PER_WEEK]
            sub = pick(pool, rcfg.full_max_samples)
            model = learn(model_factory(), sub, rcfg.full_epochs, 1e-3)
            updated = True
        elif rcfg.strategy == "R2" or (
                rcfg.strategy == "R3" and _norm_mae(model, data, seen) > rcfg.trigger_ratio * ref_mae):
            model = learn(model, pick(recent, rcfg.recent_max_samples), rcfg.finetune_epochs, rcfg.finetune_lr)
            updated = True

        row = dict(week=w, start=meta["times"][ws], n=len(week_idx), updated=updated,
                   update_seconds=time.time() - t0, trained=trained, norm_mae=week_norm_mae)
        row.update({f"mae_{name}": mae[k] for k, name in enumerate(TARGET_NAMES)})
        rows.append(row)
        log(f"{rcfg.strategy} minggu {w:3d} {row['start']:%Y-%m-%d}  norm_mae {week_norm_mae:.4f}"
            f"{'  (diperbarui)' if updated else ''}")
    return pd.DataFrame(rows)
