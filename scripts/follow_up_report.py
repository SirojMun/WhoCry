"""Olah hasil compare_ecmwf.py dan retrain_xgboost.py menjadi tabel dan grafik, menurut reports/uji_lanjutan_rancangan.md.

    python scripts/follow_up_report.py                      # semua bagian
    python scripts/follow_up_report.py --only ecmwf         # satu bagian saja: ecmwf, stasiun, atau retrain

Tiap bagian disimpan di outputs/lanjutan/bagian_*.md, lalu digabung menjadi reports/uji_lanjutan_tabel.md. Grafiknya di
reports/figures/uji_lanjutan_*.png.
"""

import argparse
import json
import pickle
import re
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from full_experiment import load, predict_xgboost
from full_report import IFS_50R1, MONTHS, UNITS, by_half, csi, group_mean, marked, ribuan
from retrain_xgboost import BASE, CUTS, HOURS
from screen_report import BLUE, GRID, GROUPS, MUTED, SEASONS, TARGETS, YELLOW, fdr, lines, md
from whocry import settings
from whocry.data.stations import parse_iem, parse_iem_rain
from whocry.evaluate import diebold_mariano
from whocry.features.build import TARGET_NAMES, inverse_targets
from whocry.realtime.app_data import RAIN_EVENT_MM, window_totals

VIOLET = "#7a5bd0"
NAIVE = {"Nilai terakhir": "persistence_S0_s0", "Nilai 24 jam lalu": "seasonal_naive_S0_s0", "Klimatologi": "climatology_S0_s0"}
ECMWF, XGB, GRU, MIX, XGB_FINAL, GRU_FINAL = "ECMWF", "XGBoost live", "GRU live", "Gabungan", "XGBoost final", "GRU final"
MIX_GRU = "Gabungan GRU"                              # tambahan, tidak ada di rancangan: GRU adalah model yang berjalan di HP
SPLICE_6H = pd.Timestamp("2025-09-30")                # mulai hari ini arsip disambung tiap 6 jam, sebelumnya 12 jam
PAIRS = ((XGB, ECMWF), (MIX, ECMWF), (MIX, XGB), (GRU, ECMWF), (XGB, GRU), (XGB, XGB_FINAL), (GRU, GRU_FINAL))
REGIONS = pd.read_csv(settings.LOCATIONS_CSV, dtype={"adm2": str})["adm2"].tolist()
AIRPORT_REGIONS = {"Semarang": ("WAHS", "33.74"), "Yogyakarta (YIA)": ("WAHI", "34.01")}
MEASURED, WINDOWS = TARGET_NAMES[:2], (7, 14, 30, 60, 90)
STATION, ARCHIVE = "Alat ukur 24 jam sebelumnya", "Arsip ECMWF"
FULL_SOURCES = {"XGBoost": [f"xgboost_S4_d6_s{s}" for s in range(2)]} | {n: [f"{f}_S4_s{s}" for s in range(3)] for n, f in (
    ("GRU", "gru"), ("TCN", "tcn"), ("LSTM", "lstm"), ("Regresi linier", "linear"))} | {n: [f] for n, f in NAIVE.items() if n != "Nilai terakhir"}
STATION_PAIRS = tuple(("XGBoost", b) for b in ("GRU", "TCN", "LSTM", "Regresi linier", STATION)) + (("GRU", STATION),)
STATION_RUN_PAIRS = ((XGB, ECMWF), (MIX, ECMWF), (MIX, XGB), (ECMWF, STATION), (XGB, STATION), (XGB, XGB_FINAL))
OWN_WINDOWS = {"60 hari sebelumnya": (0, 60), "90 hari sebelumnya": (0, 90), "30 hari sebelum dan sesudahnya": (-30, 30)}
OWN_PAIRS = ((XGB, ECMWF), (MIX, ECMWF), (MIX, XGB), (MIX_GRU, ECMWF))
RAIN_PAIRS = (("XGBoost", "Klimatologi"), ("XGBoost", "GRU"), ("XGBoost", STATION), (ARCHIVE, "XGBoost"))
SCHEDULES = {"K0": CUTS[:1], "T12": CUTS[::4], "T6": CUTS[::2], "T3": CUTS}
LEAD_GROUPS = {"1 jam": [0], "3 dan 6 jam": [1, 2], "9 dan 12 jam": [3, 4], "18 dan 24 jam": [5, 6]}      # letak di HOURS
AFTER_UPDATE = pd.Timestamp("2026-07-01")      # pembaruan pertama yang data latihnya memuat IFS 50r1
RAIN_RUN_PAIRS = ((XGB, ECMWF), (MIX, ECMWF), (MIX, XGB), (XGB, "Klimatologi"))


# ---------- Uji 1: lawan prakiraan ECMWF ----------

class Runs:
    """Galat semua sumber pada waktu terbit Uji 1: [prakiraan ECMWF, 6 jam terbit, 24 jam ke depan, variabel], rata-rata 40 wilayah."""

    def __init__(self, work, full):
        b, t = np.load(work / "uji1" / "baris.npz"), np.load(full / "truth.npz", allow_pickle=True)
        self.row, self.run = b["row"], pd.DatetimeIndex(b["run"])
        self.shape = (len(self.run), 6, len(self.row) // len(self.run) // 6)
        self.fresh = ~b["same"].reshape(len(self.run), 6, 24)                     # jawabannya bukan dari prakiraan yang sama
        self.same_run, self.gap = b["same_run"], b["gap"]
        self.issued = pd.DatetimeIndex(t["issued"][self.row]).to_numpy().reshape(self.shape)[..., 0]
        assert ((self.issued - self.run.to_numpy()[:, None]) == np.arange(7, 13) * np.timedelta64(1, "h")).all()
        self.y = t["y"][self.row]
        live, final = (lambda n: np.load(work / "uji1" / f"{n}.npy")), (lambda n: np.load(full / "pred" / f"{n}.npy", mmap_mode="r")[self.row])
        fc, trees = live("ecmwf"), [live(f"xgboost_s{s}") for s in range(2)]
        self.pred = {ECMWF: [fc], XGB: trees, MIX: [(fc + p) / 2 for p in trees], GRU: (nets := [live(f"gru_s{s}") for s in range(3)]),
                     MIX_GRU: [(fc + p) / 2 for p in nets],
                     XGB_FINAL: [final(f"xgboost_S4_d6_s{s}") for s in range(2)], GRU_FINAL: [final(f"gru_S4_s{s}") for s in range(3)],
                     **{n: [final(f)] for n, f in NAIVE.items()}}
        self.abs, self.sq = {}, {}
        for n, seeds in self.pred.items():                                        # seperti uji penuh: rata-rata galat antar-seed, bukan galat dari rata-rata
            e = [np.abs(p - self.y).astype("float64").reshape(*self.shape, 24, 4) for p in seeds]
            self.abs[n], self.sq[n] = np.mean([x.mean(axis=2) for x in e], axis=0), np.mean([(x ** 2).mean(axis=2) for x in e], axis=0)

    def cells(self, err, keep):
        """Galat per kelompok jam pada pasangan `keep` [R, 6, 24]: seluruhnya [G, K] dan per prakiraan [R, G, K] (NaN bila kosong)."""
        total = np.stack([np.einsum("rihk,rih->rk", err[:, :, s], keep[:, :, s]) for s in GROUPS.values()], axis=1)
        count = np.stack([keep[:, :, s].sum(axis=(1, 2)) for s in GROUPS.values()], axis=1)[..., None]
        with np.errstate(invalid="ignore"):
            return total.sum(axis=0) / count.sum(axis=0), total / count

    def evaluate(self, keep):
        """Semua sumber pada `keep`: {ukuran: ({sumber: [G, K]}, {sumber: [R, G, K]}, acuan naif terbaik [G, K])}."""
        out = {}
        for name, table in (("MAE", self.abs), ("RMSE", self.sq)):
            c = {n: self.cells(e, keep) for n, e in table.items()}
            out[name] = {n: v[0] for n, v in c.items()}, {n: v[1] for n, v in c.items()}, np.min([c[n][0] for n in NAIVE], axis=0)
        return out


def score(cell, base, measure):
    """Skor uji penuh: rata-rata rasio terhadap naif terbaik di 16 sel, dikurangi 1, dalam persen. Untuk RMSE masukannya galat kuadrat."""
    r = cell / base
    return 100 * ((np.sqrt(r) if measure == "RMSE" else r).mean() - 1)


def paired(ev, pairs, measures=("MAE", "RMSE")):
    """Selisih skor tiap pasangan dan uji Diebold–Mariano dengan satu prakiraan ECMWF sebagai ulangan."""
    rows = []
    for m in measures:
        cell, series, base = ev[m]
        for a, b in pairs:
            ok = np.isfinite(series[a]).any(axis=(1, 2))
            x, y = (np.nanmean(series[n][ok] / base, axis=(1, 2)) for n in (a, b))
            rows.append(dict(ukuran=m, a=a, b=b, selisih=100 * ((100 + score(cell[a], base, m)) / (100 + score(cell[b], base, m)) - 1),
                             p=diebold_mariano(x, y, h=2)[1], n=len(x)))
    t = pd.DataFrame(rows)
    t["nyata"] = fdr(t["p"])
    return t


def cell_pairs(ev, pairs):
    """Selisih per variabel x kelompok jam, * = nyata (FDR atas semua sel dan kedua ukuran di tabel ini)."""
    rows = []
    for m in ev:
        cell, series, _ = ev[m]
        for a, b in pairs:
            for j, v in enumerate(TARGETS):
                for i, g in enumerate(GROUPS):
                    x, y = series[a][:, i, j], series[b][:, i, j]
                    ok, r = np.isfinite(x), cell[a][i, j] / cell[b][i, j]
                    rows.append(dict(ukuran=m, a=a, b=b, variabel=v, jam=g, selisih=100 * ((np.sqrt(r) if m == "RMSE" else r) - 1), p=diebold_mariano(x[ok], y[ok], h=2)[1]))
    t = pd.DataFrame(rows)
    t["nyata"] = fdr(t["p"])
    t["isi"] = marked(t)
    return t


def weight_curve(R, keep):
    """Skor gabungan untuk beberapa bobot XGBoost live (0 = ECMWF saja, 1 = XGBoost saja). Hanya untuk melihat kepekaannya."""
    base = {m: np.min([R.cells(e[n], keep)[0] for n in NAIVE], axis=0) for m, e in (("MAE", R.abs), ("RMSE", R.sq))}
    rows, fc = {}, R.pred[ECMWF][0]
    for w in (0, 0.25, 0.4, 0.5, 0.6, 0.75, 1):
        e = [np.abs(fc + w * (p - fc) - R.y).astype("float64").reshape(*R.shape, 24, 4) for p in R.pred[XGB]]
        rows[f"{w:g}"] = {"MAE": score(R.cells(np.mean([x.mean(axis=2) for x in e], axis=0), keep)[0], base["MAE"], "MAE"),
                          "RMSE": score(R.cells(np.mean([(x ** 2).mean(axis=2) for x in e], axis=0), keep)[0], base["RMSE"], "RMSE")}
    return pd.DataFrame(rows)


def rain_rows(R, full, keep):
    """Deteksi hujan >= 1 mm/jam. Ambang tebakan 1 mm, dan ambang dari data 2024 untuk model (ECMWF tidak punya prakiraan 2024 di sini)."""
    seen, grid, wet = np.load(full / "truth_val.npz")["y"] >= 1.0, np.arange(0.1, 1.05, 0.05), R.y[..., 3] >= 1.0
    mask, count = np.repeat(keep.reshape(-1, 24), R.shape[2], axis=0), lambda f, o: ((f & o).sum(), (~f & o).sum(), (f & ~o).sum())
    best = lambda f: grid[np.argmax([csi(*count(np.load(full / "val_rain" / f"{f}.npy") >= q, seen))["CSI"] for q in grid])]
    tuned, rows = {XGB: [best(f"xgboost_S4_d6_s{s}") for s in range(2)], GRU: [best(f"gru_S4_s{s}") for s in range(3)]}, []
    for n, qs in ((ECMWF, [1.0]), (XGB, [1.0] * 2), (XGB, tuned[XGB]), (GRU, tuned[GRU]), (MIX, [1.0] * 2)):
        parts = [{"ambang (mm)": q, **csi(*count((p[..., 3] >= q)[mask], wet[mask]))} for p, q in zip(R.pred[n], qs)]
        rows.append({"sumber": n} | pd.DataFrame(parts).mean().to_dict())
    return pd.DataFrame(rows)


def run_curves(R, keep, path):
    """MAE dan RMSE menurut jam ke depan, satu kolom per variabel."""
    fig, axes = plt.subplots(2, 4, figsize=(12, 5.6), constrained_layout=True)
    w = keep.sum(axis=(0, 1))[:, None]
    lead = lambda e: np.einsum("rihk,rih->hk", e, keep) / w
    for row, (m, table) in enumerate((("MAE", R.abs), ("RMSE", R.sq))):
        curve = {n: lead(table[n]) for n in (ECMWF, XGB, MIX, *NAIVE)}
        curve["Naif terbaik"] = np.min([curve.pop(n) for n in NAIVE], axis=0)
        for j, ax in enumerate(axes[row]):
            for (n, c), (color, style) in zip(curve.items(), ((YELLOW, "-"), (BLUE, "-"), (VIOLET, "-"), (MUTED, "--"))):
                ax.plot(range(1, 25), np.sqrt(c[:, j]) if m == "RMSE" else c[:, j], color=color, linestyle=style, linewidth=2, label=n)
            ax.set_title(f"{m} {TARGETS[j].lower()} ({UNITS[j]})", loc="left", fontsize=10)
            ax.set_xticks([1, 6, 12, 18, 24])
            ax.set_ylim(0)
            ax.grid(axis="y", color=GRID, linewidth=0.8)
            ax.set_axisbelow(True)
    for ax in axes[1]:
        ax.set_xlabel("Jam ke depan")
    fig.legend(*axes[0, 0].get_legend_handles_labels(), frameon=False, ncol=4, loc="outside lower center", fontsize=9)
    fig.suptitle("WhoCry dan prakiraan ECMWF dengan data yang sama-sama sudah ada saat terbit, 30 September 2025 – 18 Desember 2026", x=0.01, ha="left", fontsize=11)
    fig.savefig(path)
    plt.close(fig)


def part_ecmwf(a, figs):
    R = Runs(a.work, a.full)
    parts = {"utama": R.fresh, "tanpa pengecualian": np.ones_like(R.fresh), "sejak 30-9-2025": R.fresh & (R.run >= SPLICE_6H)[:, None, None]}
    ev, held = {k: R.evaluate(m) for k, m in parts.items()}, ~R.fresh.all(axis=(1, 2))
    t = ["## Uji 1. WhoCry lawan prakiraan ECMWF", "", f"{len(R.run)} prakiraan ECMWF, {ribuan(len(R.row))} prakiraan WhoCry pada waktu terbit yang sama. Dikeluarkan karena jawabannya "
         f"berasal dari prakiraan yang sama: {100 * (1 - R.fresh.mean()):.1f}% pasangan, dari {(held & (R.run < SPLICE_6H)).sum()} prakiraan sebelum {SPLICE_6H:%d-%m-%Y} dan "
         f"{(held & (R.run >= SPLICE_6H)).sum()} sesudahnya.", "",
         "### Skor (persen terhadap naif terbaik, negatif = lebih baik)", ""]
    table = pd.DataFrame({f"{m} {k}": {n: score(c, e[m][2], m) for n, c in e[m][0].items()} for k, e in ev.items() for m in ("MAE", "RMSE")}).sort_values("MAE utama")
    t += [md(table, "+.1f"), "", "### Selisih skor", "", "Selisih galat a terhadap b dalam persen; negatif berarti a lebih baik. Diebold–Mariano per prakiraan ECMWF, FDR 5%.", ""]
    tests = pd.concat([paired(ev[k], PAIRS).assign(bagian=k) for k in parts], ignore_index=True)
    tests.round(5).to_csv(a.out / "uji_lanjutan_ecmwf.csv", index=False)
    for k in parts:
        g = tests[tests["bagian"] == k].assign(nyata=lambda d: np.where(d["nyata"], "ya", "tidak"))
        t += [f"**{k.capitalize()}**", "", md(g[["ukuran", "a", "b", "selisih", "p", "nyata", "n"]].astype({"n": str}), ".3f", False), ""]
    main = ev["utama"]
    for m in ("MAE", "RMSE"):
        t += [f"### {m} dalam satuan asli", ""]
        for j, (v, u) in enumerate(zip(TARGETS, UNITS)):
            cell = {n: np.sqrt(c[:, j]) if m == "RMSE" else c[:, j] for n, c in main[m][0].items()}
            t += [f"**{v} ({u})**", "", md(pd.DataFrame(cell, index=list(GROUPS)).T, ".3f"), ""]
    c = cell_pairs(main, ((XGB, ECMWF), (MIX, ECMWF), (MIX, XGB)))
    for (x, y), g in c.groupby(["a", "b"], sort=False):
        t += [f"### {x} terhadap {y}, per variabel dan jam (%)", ""]
        for m, q in g.groupby("ukuran", sort=False):
            t += [f"**{m}**", "", q.pivot(index="variabel", columns="jam", values="isi").loc[TARGETS, list(GROUPS)].rename_axis(None).to_markdown(disable_numparse=True), ""]
    extra = paired(main, ((MIX_GRU, ECMWF), (MIX_GRU, GRU), (MIX_GRU, MIX)))
    t += ["### Tambahan, tidak ada di rancangan", "", "**Gabungan 50:50 antara ECMWF dan GRU live**", "", md(extra.assign(nyata=np.where(extra["nyata"], "ya", "tidak"))[["ukuran", "a", "b", "selisih", "p", "nyata"]], ".3f", False), "",
          "**Skor gabungan menurut bobot XGBoost live** (0 = ECMWF saja, 1 = XGBoost saja)", "", md(weight_curve(R, R.fresh), "+.1f"), ""]
    month = pd.DatetimeIndex(R.issued.ravel()).month.to_numpy().reshape(R.issued.shape)
    seasons = {n: R.fresh & np.isin(month, ms)[..., None] for n, ms in SEASONS.items()}
    seasons |= {"sebelum IFS 50r1": R.fresh & (R.run < IFS_50R1)[:, None, None], "sesudah IFS 50r1": R.fresh & (R.run >= IFS_50R1)[:, None, None]}
    by = {n: R.evaluate(m) for n, m in seasons.items()}
    for m in ("MAE", "RMSE"):
        t += [f"### Skor {m} per musim, sebelum dan sesudah IFS 50r1", "", md(pd.DataFrame({n: {s: score(e[m][0][s], e[m][2], m) for s in (ECMWF, XGB, MIX, GRU, MIX_GRU)} for n, e in by.items()}), "+.1f"), ""]
    t += ["### Deteksi hujan ≥ 1 mm/jam menurut arsip ECMWF", "", md(rain_rows(R, a.full, R.fresh), ".3f", False), ""]
    live = R.run >= "2026-10-01"
    g = pd.DataFrame({"simulasi, Okt–Des 2026": np.abs(R.gap[live]).mean(axis=(0, 1, 2)), "tercatat di sistem live": (0.52, 3.15, 12.9, 0.25), "simulasi, sejak 30-9-2025": np.abs(R.gap[R.run >= SPLICE_6H]).mean(axis=(0, 1, 2)),
                      "simulasi, semua": np.abs(R.gap).mean(axis=(0, 1, 2))}, index=TARGETS)
    hours = pd.DataFrame({f"{n}, mulai {h}": R.same_run[(old == (R.run < SPLICE_6H)) & np.isin(R.run.hour, hs)].mean(axis=0) for n, old in (("sebelum 30-9-2025", True), ("sejak 30-9-2025", False))
                          for h, hs in (("00/12", (0, 12)), ("06/18", (6, 18)))}).T
    t += ["### Pemeriksaan simulasi: selisih masukan pada jam terbit (MAE terhadap data final)", "", md(g, ".2f"), "",
          "### Bagian jam yang arsipnya sama persis dengan prakiraan itu, menurut jam sejak dimulai", "", md(hours[[0, 1, 5, 6, 7, 11, 12, 13, 24]], ".2f"), ""]
    run_curves(R, parts["sejak 30-9-2025"], figs / "uji_lanjutan_ecmwf.png")
    return t


# ---------- Uji 2: lawan alat ukur bandara ----------

def past_bias(diff, days):
    """Rata-rata selisih pada jam yang sama selama `days` hari terakhir; nilai termuda berumur 24 jam sebelum jam sasaran.

    diff: deret per jam yang mulai pukul 00 dan panjangnya hari penuh. Kosong bila datanya kurang dari separuh.
    """
    return pd.DataFrame(np.asarray(diff).reshape(-1, 24)).rolling(days, min_periods=(days + 1) // 2).mean().shift(1).to_numpy().ravel()


class Airport:
    """Satu bandara: alat ukur, arsip ECMWF wilayahnya, dan prediksi untuk wilayah itu, pada kisi jam yang sama."""

    def __init__(self, work, icao, adm2):
        text = (work / "stasiun" / f"{icao}.csv").read_text(encoding="utf-8")
        obs, wet = parse_iem(text), parse_iem_rain(text)
        grid = pd.read_parquet(settings.DATA_DIR / "processed" / "hourly.parquet", columns=["time", *TARGET_NAMES],
                               filters=[("adm2", "==", adm2), ("time", ">=", pd.Timestamp("2023-01-01"))]).set_index("time").sort_index()
        self.times = pd.date_range("2023-01-01", grid.index[-1].normalize() + pd.Timedelta(hours=23), freq="h")
        self.grid, self.obs = grid.reindex(self.times), obs.reindex(self.times)
        self.wet = wet.astype(float).reindex(self.times).to_numpy()
        self.adm2 = adm2

    def bias(self, v, days):
        return past_bias(self.grid[v] - self.obs[v], days)

    def valid(self, issued):
        """Letak jam sasaran di kisi: [waktu terbit, 24]."""
        return self.times.get_indexer(pd.DatetimeIndex(issued))[:, None] + np.arange(1, 25)


def pick_window(a, port):
    """Jendela koreksi bias dengan galat XGBoost terendah pada 2024 di Semarang (rata-rata suhu dan kelembapan, relatif terhadap tanpa koreksi)."""
    cache = a.work / "xgboost_2024_semarang.npz"
    if not cache.exists():
        data, index, meta = load(a.full, "S4", test=True)
        idx = index["val"][index["val"][:, 1] == REGIONS.index(port.adm2)]
        np.savez_compressed(cache, issued=meta["times"][idx[:, 0]].to_numpy(), p=predict_xgboost(a.full / "model" / BASE, data, idx, meta["x_scaler"], a.threads).astype("float32"))
    c = np.load(cache)
    valid, rows = port.valid(c["issued"]), {}
    for k, v in enumerate(MEASURED):
        err = c["p"][..., k] - port.obs[v].to_numpy()[valid]
        fixes = {n: port.bias(v, n)[valid] for n in WINDOWS}
        ok = np.isfinite(err) & np.all([np.isfinite(f) for f in fixes.values()], axis=0)
        rows[TARGETS[k]] = {"tanpa koreksi": np.abs(err[ok]).mean()} | {f"{n} hari": np.abs((err - f)[ok]).mean() for n, f in fixes.items()}
    t = pd.DataFrame(rows)
    return WINDOWS[int(np.argmin((t / t.iloc[0]).mean(axis=1).iloc[1:]))], t


def against_station(port, sources, issued, days, block):
    """Galat tiap sumber terhadap alat ukur, dengan dan tanpa koreksi bias, pada pasangan yang lengkap untuk semua sumber.

    sources: {nama: [prediksi per seed [n, 24, 2]]}. block: nomor ulangan (hari atau prakiraan ECMWF) tiap waktu terbit.
    Keluaran: tabel dan galat harian {(variabel, sumber): deret}.
    """
    valid, rows, series = port.valid(issued), [], {}
    for k, v in enumerate(MEASURED):
        obs, fix = port.obs[v].to_numpy(), port.bias(v, days)[valid]
        y, before, archive = obs[valid], obs[valid - 24], port.grid[v].to_numpy()[valid]
        ok = np.isfinite(y) & np.isfinite(before) & np.isfinite(fix)
        fixed = {n: [p[..., k] - fix for p in ps] for n, ps in sources.items()} | {STATION: [before], ARCHIVE: [archive - fix]}
        raw = {n: [p[..., k] for p in ps] for n, ps in sources.items()} | {STATION: [before], ARCHIVE: [archive]}
        for n in fixed:
            e, plain = (np.mean([np.where(ok, np.abs(p - y), 0) for p in ps], axis=0) for ps in (fixed[n], raw[n]))
            row = {"variabel": TARGETS[k], "sumber": n, "MAE tanpa koreksi": plain.sum() / ok.sum(), "MAE": e.sum() / ok.sum()}
            row |= {g: e[:, s].sum() / ok[:, s].sum() for g, s in GROUPS.items()}
            row["MAE terhadap arsip ECMWF"] = np.nan if n in (STATION, ARCHIVE) else np.mean([np.abs(p - archive)[ok].mean() for p in raw[n]])
            rows.append(row | {"n": int(ok.sum())})
            count = np.bincount(block, ok.sum(axis=1), block.max() + 1)
            series[TARGETS[k], n] = (np.bincount(block, e.sum(axis=1), block.max() + 1) / np.where(count > 0, count, np.nan))
    return pd.DataFrame(rows), series


def station_tests(series, pairs):
    """Diebold–Mariano tiap pasangan sumber untuk semua (bandara, variabel); FDR atas seluruh tabel."""
    rows = []
    for (port, v), s in series.items():
        for a, b in pairs:
            ok = np.isfinite(s[a])
            rows.append({"bandara": port, "variabel": v, "a": a, "b": b, "selisih": 100 * (s[a][ok].mean() / s[b][ok].mean() - 1), "p": diebold_mariano(s[a][ok], s[b][ok], h=2)[1], "n": int(ok.sum())})
    t = pd.DataFrame(rows)
    t["nyata"] = fdr(t["p"])
    return t


def own_bias(err, run, hour, gap, window):
    """Bias sumber itu sendiri: rata-rata galatnya pada jam yang sama dari prakiraan lain dalam jendela (hari sebelumnya; negatif = sesudahnya).

    err, hour: [waktu terbit, 24]. run: nomor prakiraan ECMWF tiap waktu terbit. gap: selisih hari antar-prakiraan. Kosong bila kurang dari 5 prakiraan.
    """
    n, cell, ok = len(gap), run[:, None] * 24 + hour, np.isfinite(err)
    count = np.bincount(cell[ok], minlength=n * 24)
    mean = (np.bincount(cell[ok], err[ok], n * 24) / np.where(count > 0, count, np.nan)).reshape(n, 24)
    near = ((gap >= window[0]) & (gap <= window[1]) & ~np.eye(n, dtype=bool)).astype(float)
    known = near @ np.isfinite(mean)
    return (near @ np.nan_to_num(mean) / np.where(known >= 5, known, np.nan))[run[:, None], hour]


def own_bias_tests(name, port, sources, R, run, days):
    """Diebold–Mariano pada waktu terbit Uji 1 bila tiap sumber dikoreksi dengan biasnya sendiri, pada pasangan yang sama untuk semua koreksi."""
    valid, rows = port.valid(R.issued.ravel()), []
    gap = (R.run.to_numpy()[:, None] - R.run.to_numpy()) / np.timedelta64(1, "D")
    for k, v in enumerate(MEASURED):
        obs, common = port.obs[v].to_numpy()[valid], port.bias(v, days)[valid]
        err = {n: [p[..., k] - obs for p in sources[n]] for n in dict.fromkeys(sum(OWN_PAIRS, ()))}
        fixed = {"bias arsip ECMWF (rancangan)": {n: [e - common for e in es] for n, es in err.items()}}
        fixed |= {f"bias sendiri, {w}": {n: [e - own_bias(e, run, valid % 24, gap, span) for e in es] for n, es in err.items()} for w, span in OWN_WINDOWS.items()}
        ok = np.all([np.isfinite(e) for f in fixed.values() for es in f.values() for e in es], axis=0)
        count = np.bincount(run, ok.sum(axis=1), len(gap))
        seen = count > 0
        for w, f in fixed.items():
            s = {n: np.bincount(run, np.mean([np.where(ok, np.abs(e), 0) for e in es], axis=0).sum(axis=1), len(gap))[seen] / count[seen] for n, es in f.items()}
            rows += [{"sasaran": f"{name}, {TARGETS[k].lower()}", "koreksi": w, "pasangan": f"{x} lawan {y}", "selisih": 100 * (s[x].mean() / s[y].mean() - 1),
                      "p": diebold_mariano(s[x], s[y], h=2)[1]} for x, y in OWN_PAIRS]
    return rows


def rank_codes(p, bins=2000):
    """Kode urutan: nilai yang sama persis dengan batas kuantil mendapat kode sendiri, sehingga jam dengan ramalan 0 mm tetap seri."""
    edges = np.unique(np.quantile(p, np.linspace(0, 1, bins + 1)))
    return np.searchsorted(edges, p, "left") + np.searchsorted(edges, p, "right")


def auc_counts(p, wet, block, n):
    """Banyaknya kasus hujan dan kering per blok x kode urutan."""
    code = rank_codes(p)
    size = code.max() + 1
    return [np.bincount(block[m] * size + code[m], minlength=n * size).reshape(n, size).astype("float64") for m in (wet, ~wet)]


def auc(counts, weight=None):
    """Peluang ramalan pada kasus hujan lebih besar daripada pada kasus kering (seri dihitung setengah); weight [ulangan, blok]."""
    w, d = (h.sum(axis=0) if weight is None else weight @ h for h in counts)
    return (w * (np.cumsum(d, axis=-1) - d / 2)).sum(axis=-1) / (w.sum(axis=-1) * d.sum(axis=-1))


def rain_auc(port, sources, issued, pairs, draws=1000):
    """AUC hujan di bandara per jam dan per 6 jam, dan selisih antarsumber dengan selang 95% dari bootstrap blok 7 hari."""
    valid, issued = port.valid(issued), pd.DatetimeIndex(issued)
    wet, archive = port.wet[valid], port.grid["precipitation"].to_numpy()[valid]
    table = sources | {STATION: [port.wet[valid - 24]], ARCHIVE: [archive]}
    ok = np.isfinite(wet) & np.isfinite(table[STATION][0])
    week = np.unique((issued - issued.min()).days.to_numpy() // 7, return_inverse=True)[1]
    weight = np.random.default_rng(0).multinomial(week.max() + 1, np.full(week.max() + 1, 1 / (week.max() + 1)), size=draws).astype("float64")
    cases = {f"per jam, {g}": (lambda x, s=s: x[:, s].ravel(), ok[:, s].ravel(), np.repeat(week, s.stop - s.start)) for g, s in GROUPS.items()}
    cases |= {f"per 6 jam, jam {6 * i + 1}–{6 * i + 6}": (lambda x, s=slice(6 * i, 6 * i + 6): x[:, s].sum(axis=1), ok[:, 6 * i:6 * i + 6].all(axis=1), week) for i in range(4)}
    rows, diffs = [], []
    for name, (take, keep, block) in cases.items():
        label, n = take(np.nan_to_num(wet))[keep] > 0, week.max() + 1
        got = {k: [auc_counts(take(np.nan_to_num(p))[keep], label, block[keep], n) for p in ps] for k, ps in table.items()}
        rows.append({"kasus": name, "hujan (%)": 100 * label.mean(), "n": int(keep.sum())} | {k: np.mean([auc(c) for c in cs]) for k, cs in got.items()})
        boot = {k: np.mean([auc(c, weight) for c in cs], axis=0) for k, cs in got.items()}
        for a, b in pairs:
            lo, hi = np.nanquantile(boot[a] - boot[b], (0.025, 0.975))
            diffs.append({"kasus": name, "a": a, "b": b, "selisih": rows[-1][a] - rows[-1][b], "lo": lo, "hi": hi})
    return pd.DataFrame(rows), pd.DataFrame(diffs)


def chance_table(a, ports, t):
    """Peluang hujan 6 jam ala aplikasi (GRU, dikalibrasi terhadap arsip ECMWF 2024) dan seberapa sering hujannya terjadi."""
    calib, rows = json.loads((settings.ROOT / "config" / "peluang_hujan_ecmwf.json").read_text(encoding="utf-8")), []
    for name, port in ports.items():
        q = np.flatnonzero(t["idx"][:, 1] == REGIONS.index(port.adm2))
        valid = port.valid(t["issued"][q])
        wet = port.wet[valid].reshape(-1, 4, 6)
        ok, archive = np.isfinite(wet).all(axis=2), window_totals(port.grid["precipitation"].to_numpy()[valid]) >= RAIN_EVENT_MM
        for f in FULL_SOURCES["GRU"]:
            total = window_totals(np.load(a.full / "pred" / f"{f}.npy", mmap_mode="r")[q][..., 3])
            chance = np.stack([np.interp(total[:, w], calib["mm"], calib["peluang"][w]) for w in range(4)], axis=1)
            rows.append(pd.DataFrame({"bandara": name, "disebut (%)": 100 * chance[ok], "arsip ECMWF ≥ 1 mm (%)": 100 * archive[ok], "hujan di bandara (%)": 100 * wet.max(axis=2)[ok]}))
    d, edge = pd.concat(rows, ignore_index=True), (0, 10, 20, 35, 50, 65, 80, 100)
    d["peluang"] = pd.cut(d["disebut (%)"], edge, include_lowest=True, labels=[f"{x}–{y}%" for x, y in zip(edge, edge[1:])])
    g = d.groupby(["bandara", "peluang"], observed=True, sort=False)
    return g.mean().assign(n=(g.size() / 3).round().astype(int).astype(str)).sort_index(level=[0, 1]).reset_index()


def station_bars(table, path):
    """MAE terhadap alat ukur pada waktu terbit Uji 1, sesudah koreksi bias."""
    shown = {STATION: MUTED, ECMWF: YELLOW, XGB: BLUE, MIX: VIOLET}
    fig, axes = plt.subplots(1, 4, figsize=(12, 2.5), constrained_layout=True, sharey=True)
    for ax, ((port, v), g) in zip(axes, table.groupby(["bandara", "variabel"], sort=False)):
        value = g.set_index("sumber")["MAE"][list(shown)]
        ax.barh(range(len(shown)), value, color=list(shown.values()), height=0.62)
        for i, x in enumerate(value):
            ax.text(x, i, f" {x:.2f}", va="center", fontsize=9)
        ax.set_yticks(range(len(shown)), list(shown))
        ax.invert_yaxis()
        ax.set_xlim(0, value.max() * 1.2)
        ax.set_xticks([])
        ax.spines["bottom"].set_visible(False)
        ax.tick_params(axis="y", length=0)
        ax.set_title(f"{port}: {v.lower()} ({UNITS[TARGETS.index(v)]})", loc="left", fontsize=10)
    fig.suptitle("Galat rata-rata (MAE) terhadap alat ukur bandara, sesudah koreksi bias", x=0.01, ha="left", fontsize=11)
    fig.savefig(path)
    plt.close(fig)


def order_table(table):
    """Urutan kelima model yang dilatih bila dinilai dengan alat ukur dan dengan arsip ECMWF, pada baris yang sama."""
    rows, models = [], [n for n in FULL_SOURCES if n not in NAIVE]
    for (port, v), g in table[table["bagian"] == "seluruh masa uji"].groupby(["bandara", "variabel"], sort=False):
        g = g.set_index("sumber").loc[models]
        rows.append({"sasaran": f"{port}, {v.lower()}", "menurut alat ukur": ", ".join(g["MAE"].sort_values().index), "menurut arsip ECMWF": ", ".join(g["MAE terhadap arsip ECMWF"].sort_values().index),
                     "korelasi peringkat": g["MAE"].rank().corr(g["MAE terhadap arsip ECMWF"].rank())})
    return pd.DataFrame(rows)


def part_station(a, figs):
    t, R = np.load(a.full / "truth.npz", allow_pickle=True), Runs(a.work, a.full)
    ports = {n: Airport(a.work, icao, adm2) for n, (icao, adm2) in AIRPORT_REGIONS.items()}
    days, choice = pick_window(a, ports["Semarang"])
    tables, tests, run_tests, own, rain, rain_diff = [], {}, {}, [], [], []
    for name, port in ports.items():
        l = REGIONS.index(port.adm2)
        rows = np.flatnonzero(t["idx"][:, 1] == l)
        assert (t["adm2"][rows] == port.adm2).all()
        issued = pd.DatetimeIndex(t["issued"][rows])
        full = {n: [np.load(a.full / "pred" / f"{f}.npy", mmap_mode="r")[rows].astype("float64") for f in fs] for n, fs in FULL_SOURCES.items()}
        day = (issued.normalize() - issued.min().normalize()).days.to_numpy()
        sampled = {n: [p.reshape(*R.shape, 24, 4)[:, :, l].reshape(-1, 24, 4).astype("float64") for p in R.pred[n]] for n in (ECMWF, XGB, MIX, GRU, MIX_GRU, XGB_FINAL, "Klimatologi")}
        run_block = np.repeat(np.arange(len(R.run)), 6)
        for kind, src, when, block, keep in (("seluruh masa uji", full, issued, day, tests), ("waktu terbit Uji 1", sampled, R.issued.ravel(), run_block, run_tests)):
            table, series = against_station(port, src, when, days, block)
            tables.append(table.assign(bandara=name, bagian=kind))
            for v in dict.fromkeys(k for k, _ in series):
                keep[name, v] = {n: s for (q, n), s in series.items() if q == v}
        own += own_bias_tests(name, port, sampled, R, run_block, days)
        begin = port.times[np.flatnonzero(np.isfinite(port.wet))[0]]
        for kind, src, when, pairs in (("seluruh masa uji", full, issued, RAIN_PAIRS), ("waktu terbit Uji 1", sampled, R.issued.ravel(), RAIN_RUN_PAIRS)):
            keep = pd.DatetimeIndex(when) >= begin + pd.Timedelta(days=1)
            table, diff = rain_auc(port, {n: [p[keep][..., 3] for p in ps] for n, ps in src.items()}, pd.DatetimeIndex(when)[keep], pairs)
            rain.append(table.assign(bandara=name, bagian=kind))
            rain_diff.append(diff.assign(bandara=name, bagian=kind))
    table, rain, rain_diff = (pd.concat(x, ignore_index=True) for x in (tables, rain, rain_diff))
    table.round(5).to_csv(a.out / "uji_lanjutan_stasiun.csv", index=False)
    rain.round(5).to_csv(a.out / "uji_lanjutan_hujan.csv", index=False)
    station_bars(table[table["bagian"] == "waktu terbit Uji 1"], figs / "uji_lanjutan_stasiun.png")
    chance = chance_table(a, ports, t)
    out = ["## Uji 2. Lawan alat ukur bandara", "", "### Memilih jendela koreksi bias (MAE XGBoost pada 2024, Semarang)", "", md(choice, ".3f"), "", f"Terpilih: {days} hari.", "",
           "### Urutan model", "", md(order_table(table), ".2f", False), ""]
    for kind in ("seluruh masa uji", "waktu terbit Uji 1"):
        for (port, v), g in table[table["bagian"] == kind].groupby(["bandara", "variabel"], sort=False):
            out += [f"### {port}, {v.lower()}, {kind}", "", f"{ribuan(g['n'].iloc[0])} pasangan. Semua kolom selain yang pertama dan terakhir memakai koreksi bias.", "",
                    md(g.sort_values("MAE").drop(columns=["bandara", "bagian", "variabel", "n"]), ".3f", False), ""]
    for title, s, pairs in (("Uji beda, seluruh masa uji (ulangan: hari)", tests, STATION_PAIRS), ("Uji beda, waktu terbit Uji 1 (ulangan: prakiraan ECMWF)", run_tests, STATION_RUN_PAIRS)):
        c = station_tests(s, pairs)
        c["isi"] = marked(c)
        c["sasaran"] = c["bandara"] + ", " + c["variabel"].str.lower()
        wide = c.assign(pasangan=c["a"] + " lawan " + c["b"]).pivot(index="pasangan", columns="sasaran", values="isi").rename_axis(None)
        out += [f"### {title}", "", "Selisih MAE dalam persen, sesudah koreksi bias; negatif berarti yang pertama lebih baik. * = nyata (FDR 5%).", "",
                wide.reindex([f"{x} lawan {y}" for x, y in pairs])[list(dict.fromkeys(c["sasaran"]))].to_markdown(disable_numparse=True), ""]
    own = pd.DataFrame(own)
    own["nyata"] = own.groupby("koreksi")["p"].transform(fdr)
    own["isi"] = marked(own)
    wide = own.pivot(index=["pasangan", "koreksi"], columns="sasaran", values="isi").reindex(pd.MultiIndex.from_frame(own[["pasangan", "koreksi"]].drop_duplicates()).sort_values())
    out += ["### Tambahan, tidak ada di rancangan: tiap sumber dikoreksi dengan biasnya sendiri, waktu terbit Uji 1", "",
            "Bias sendiri = rata-rata galat sumber itu pada jam yang sama dari prakiraan lain dalam jendelanya. Selisih MAE dalam persen; * = nyata (FDR 5% per koreksi).", "",
            wide[list(dict.fromkeys(own["sasaran"]))].reset_index().rename_axis(None, axis=1).to_markdown(index=False, disable_numparse=True), ""]
    for (port, kind), g in rain.groupby(["bandara", "bagian"], sort=False):
        d = rain_diff[(rain_diff["bandara"] == port) & (rain_diff["bagian"] == kind)]
        d = d.assign(isi=[f"{r.selisih:+.3f} [{r.lo:+.3f}, {r.hi:+.3f}]" for r in d.itertuples()], pasangan=d["a"] + " − " + d["b"])
        out += [f"### Hujan di {port}, {kind}: AUC", "", md(g.dropna(axis=1, how="all").drop(columns=["bandara", "bagian"]).astype({"n": str}), ".3f", False), "", "Selisih AUC dan selang 95%:", "",
                d.pivot(index="kasus", columns="pasangan", values="isi").loc[list(g["kasus"]), list(dict.fromkeys(d["pasangan"]))].rename_axis(None).to_markdown(disable_numparse=True), ""]
    return out + ["### Tambahan, tidak ada di rancangan: peluang hujan 6 jam di aplikasi", "", "GRU dengan masukan final dan kurva `config/peluang_hujan_ecmwf.json`, yang dipakai aplikasi sampai 28 Desember 2026, seluruh masa uji. Hujan di bandara = ada laporan hujan dalam 6 jam itu, berapa pun jumlahnya.", "",
                  md(chance, ".0f", False), ""]


# ---------- Uji 3: pelatihan ulang XGBoost ----------

def scheduled(folder, cuts, issued):
    """Prediksi ternormalisasi [N, jam, variabel]; tiap waktu terbit memakai model dari pembaruan terakhir sebelum terbit."""
    out = np.full((len(issued), len(HOURS), 4), np.nan, "float32")
    for c in cuts:
        first = np.searchsorted(issued, pd.Timestamp(c))
        for i, h in enumerate(HOURS):
            for k in range(4):
                out[first:, i, k] = np.load(folder / c / f"h{h:02d}_k{k}.npy")
    return out


def lead_mean(err):
    """[N, 7, K] -> [N, 4, K]: jam 1; 3 dan 6; 9 dan 12; 18 dan 24."""
    return np.stack([err[:, s].mean(axis=1, dtype="float64") for s in LEAD_GROUPS.values()], axis=1)


def part_retrain(a, figs):
    folder, t = a.work / "latih_ulang", np.load(a.full / "truth.npz", allow_pickle=True)
    issued, y = pd.DatetimeIndex(t["issued"]), t["y"][:, [h - 1 for h in HOURS]]
    scaler = load_scaler(a.full)
    stored = lambda f: np.load(a.full / "pred" / f"{f}.npy", mmap_mode="r")[:, [h - 1 for h in HOURS]]
    pred = {"R0": stored(BASE), **{n: inverse_targets(scheduled(folder, c, issued), scaler) for n, c in SCHEDULES.items()}, "R0 acakan lain": stored(BASE[:-1] + "1")}
    err = {n: np.abs(p - y) for n, p in pred.items()}
    mae, mse = {n: lead_mean(e) for n, e in err.items()}, {n: lead_mean(e ** 2) for n, e in err.items()}
    naive = np.min([lead_mean(np.abs(stored(f) - y)).mean(axis=0) for f in NAIVE.values()], axis=0)
    first = issued.min().normalize()
    week = ((issued - first).days // 7).to_numpy()
    start, ref, ref_sq = first + pd.to_timedelta(7 * np.arange(week.max() + 1), "D"), mae["R0"].mean(axis=0), mse["R0"].mean(axis=0)
    cells = {n: group_mean(e, week, week.max() + 1) for n, e in mae.items()}
    weekly = pd.DataFrame({n: (c / ref).mean(axis=(1, 2)) for n, c in cells.items()}, index=start)
    weekly_sq = pd.DataFrame({n: (group_mean(e, week, week.max() + 1) / ref_sq).mean(axis=(1, 2)) for n, e in mse.items()}, index=start)
    rows = []
    for n in SCHEDULES | {"R0 acakan lain": None}:
        row = {"jadwal": n, "pembaruan": len(SCHEDULES.get(n) or [0]) - 1, "skor terhadap naif": 100 * ((mae[n].mean(axis=0) / naive).mean() - 1)}
        for b in ("R0", "K0"):
            row |= {f"terhadap {b}": 100 * ((mae[n].mean(axis=0) / ref).mean() / (mae[b].mean(axis=0) / ref).mean() - 1),
                    f"p {b}": np.nan if n == b else diebold_mariano(weekly[n].to_numpy(), weekly[b].to_numpy(), h=2)[1]}
        row |= {"RMSE terhadap R0": 100 * (np.sqrt(mse[n].mean(axis=0) / ref_sq).mean() - 1), "p RMSE": diebold_mariano(weekly_sq[n].to_numpy(), weekly_sq["R0"].to_numpy(), h=2)[1]}
        rows.append(row | {v: 100 * ((mae[n].mean(axis=0) / ref)[:, j].mean() - 1) for j, v in enumerate(TARGETS)})
    table = pd.DataFrame(rows)
    for c in ("p R0", "p K0", "p RMSE"):
        ok = table[c].notna()
        table.loc[ok, c.replace("p ", "nyata ")] = np.where(fdr(table.loc[ok, c]), "ya", "tidak")
    table.round(5).to_csv(a.out / "uji_lanjutan_retrain.csv", index=False)
    pairs = pd.DataFrame([dict(a=x, b=z, selisih=100 * (weekly[x].mean() / weekly[z].mean() - 1), p=diebold_mariano(weekly[x].to_numpy(), weekly[z].to_numpy(), h=2)[1])
                          for x, z in (("T12", "T3"), ("T6", "T3"), ("T12", "T6"))])
    pairs["nyata"] = np.where(fdr(pairs["p"]), "ya", "tidak")
    out = ["## Uji 3. Pelatihan ulang XGBoost", "", f"Jam ke depan yang dinilai: {', '.join(map(str, HOURS))}. Perubahan galat dalam persen; negatif berarti lebih baik. \"R0 acakan lain\" = model R0 dengan "
           "bilangan acak berbeda, sebagai ukuran selisih yang hanya kebetulan (tambahan, tidak ada di rancangan).", "", md(table[["jadwal", "pembaruan", "skor terhadap naif", "terhadap R0", "p R0", "nyata R0", "terhadap K0", "p K0", "nyata K0",
           "RMSE terhadap R0", "p RMSE", "nyata RMSE"]].astype({"pembaruan": str}), ".3f", False), "", "### Per variabel, terhadap R0 (%)", "", md(table.set_index("jadwal")[TARGETS].rename_axis(None), "+.2f"), "",
           "### Antarjadwal", "", md(pairs, ".3f", False), "", "### Per setengah tahun, terhadap R0", "", "* = nyata (Diebold–Mariano mingguan, FDR 5%).", "", by_half(weekly).loc[weekly.columns[1:]].to_markdown(disable_numparse=True), ""]
    after = (issued >= IFS_50R1)
    for title, mask in (("Sebelum", ~after), ("Sesudah", after)):
        base = mae["R0"][mask].mean(axis=0)
        out += [f"### {title} IFS 50r1, terhadap R0 (%)", "", md(pd.DataFrame({n: dict(zip(TARGETS, 100 * ((mae[n][mask].mean(axis=0) / base).mean(axis=0) - 1))) | {"rata-rata": 100 * ((mae[n][mask].mean(axis=0) / base).mean() - 1)}
                                                                              for n in weekly.columns[1:]}).T, "+.2f"), ""]
    out += ["### Per kelompok jam, terhadap R0 (%)", "", md(pd.DataFrame({n: dict(zip(LEAD_GROUPS, 100 * ((mae[n].mean(axis=0) / ref).mean(axis=1) - 1))) for n in weekly.columns[1:]}).T, "+.2f"), "",
            "### MAE dalam satuan asli, rata-rata 7 jam yang dinilai", "", md(pd.DataFrame({n: dict(zip(TARGETS, err[n].mean(axis=(0, 1), dtype="float64"))) for n in pred}).T, ".3f"), ""]
    seen, late = issued >= AFTER_UPDATE, weekly.index >= AFTER_UPDATE        # sejak tanggal ini model T3 dan T6 sudah melihat data 50r1, K0 dan T12 belum
    base, bias = mae["R0"][seen].mean(axis=0), {n: (pred[n][seen] - y[seen]).mean(axis=(0, 1), dtype="float64") for n in pred}
    gap, p = 100 * (weekly["T3"][late].mean() / weekly["T12"][late].mean() - 1), diebold_mariano(weekly["T3"][late].to_numpy(), weekly["T12"][late].to_numpy(), h=2)[1]
    out += ["### Tambahan, tidak ada di rancangan: sesudah model melihat data IFS 50r1 (terbit sejak 1 Juli 2026)", "",
            f"T3 dan T6 sudah dilatih dengan data 50r1, K0 dan T12 belum. T3 terhadap T12: {gap:+.2f}% (p = {p:.4f}, {late.sum()} minggu). Perubahan MAE terhadap R0 dalam persen; bias = rata-rata prediksi dikurangi jawaban.", "",
            md(pd.DataFrame({n: dict(zip(TARGETS, 100 * ((mae[n][seen].mean(axis=0) / base).mean(axis=0) - 1))) | {"bias awan (poin)": bias[n][2], "bias suhu (°C)": bias[n][0]} for n in pred}).T, "+.2f"), "",
            f"Bias awan R0 sebelum 12 Mei 2026: {(pred['R0'][~after] - y[~after])[..., 2].mean(dtype='float64'):+.2f} poin.", ""]
    cost = training_minutes(a)
    if len(cost):
        out += ["### Waktu melatih di laptop", "", cost.to_markdown(index=False, floatfmt=".0f", disable_numparse=[1]), ""]
    smooth = (100 * (weekly.rolling(8, min_periods=4).mean().div(weekly["R0"].rolling(8, min_periods=4).mean(), axis=0) - 1)).iloc[3:]
    ticks = [i for i, d in enumerate(smooth.index) if i == 0 or (d.month - 1) // 3 != (smooth.index[i - 1].month - 1) // 3]
    lines({n: smooth[n].to_numpy() for n in SCHEDULES}, "XGBoost: perubahan galat terhadap model yang dilatih 2017–2023, rata-rata 8 minggu", "% (negatif = lebih baik)", figs / "uji_lanjutan_retrain.png",
          (ticks, [MONTHS[smooth.index[i].month - 1] + (f" {smooth.index[i].year}" if smooth.index[i].month == 1 else "") for i in ticks]))
    return out


def load_scaler(full):
    with open(full / "S4_uji.pkl", "rb") as f:
        return pickle.load(f)[2]["x_scaler"]


def training_minutes(a):
    """Lama melatih 28 model tiap tanggal pembaruan, dan perkiraan untuk 96 model dari perbandingan lama latih di uji penuh."""
    text = "\n".join(f.read_text(encoding="utf-8") for f in sorted((a.work / "log").glob("latih_*.txt")))
    done = pd.DataFrame(re.findall(r"(\d{4}-\d\d-\d\d) jam +(\d+) target (\d) .*?(\d+) detik", text), columns=["pembaruan", "h", "k", "detik"]).astype({"detik": int})
    size = dict(re.findall(r"(\d{4}-\d\d-\d\d): (\d+) contoh", text))
    old = pd.read_json(a.full / "model" / BASE / "ringkasan.jsonl", lines=True).drop_duplicates(["h", "k"], keep="last")
    g = done.drop_duplicates(["pembaruan", "h", "k"], keep="last").groupby("pembaruan")["detik"].agg(["size", "sum"])
    g = g[g["size"] == 28]
    return pd.DataFrame({"pembaruan": g.index, "contoh (juta)": [f"{int(size[c]) / 1e6:.2f}" for c in g.index], "28 model (menit)": (g["sum"] / 60).to_numpy(),
                         "perkiraan 96 model (menit)": (g["sum"] / 60 * old["detik"].sum() / old.loc[old["h"].isin(HOURS), "detik"].sum()).to_numpy()})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", type=Path, default=settings.ROOT / "outputs" / "lanjutan")
    ap.add_argument("--full", type=Path, default=settings.ROOT / "outputs" / "penuh", help="folder uji penuh")
    ap.add_argument("--out", type=Path, default=settings.ROOT / "reports")
    ap.add_argument("--only", nargs="*", choices=["ecmwf", "stasiun", "retrain"], default=["ecmwf", "stasiun", "retrain"])
    ap.add_argument("--threads", type=int, default=4)
    a = ap.parse_args()
    figs = a.out / "figures"
    figs.mkdir(parents=True, exist_ok=True)
    build = {"ecmwf": part_ecmwf, "stasiun": part_station, "retrain": part_retrain}
    for name in a.only:
        (a.work / f"bagian_{name}.md").write_text("\n".join(build[name](a, figs)), encoding="utf-8")
    parts = [f.read_text(encoding="utf-8") for n in build if (f := a.work / f"bagian_{n}.md").exists()]
    head = ["# Tabel uji lanjutan", "", "Dibuat oleh `scripts/follow_up_report.py` menurut [rancangan](uji_lanjutan_rancangan.md).", "", ""]
    (a.out / "uji_lanjutan_tabel.md").write_text("\n".join(head) + "\n".join(parts), encoding="utf-8")
    print(f"laporan: {a.out / 'uji_lanjutan_tabel.md'}")


if __name__ == "__main__":
    main()
