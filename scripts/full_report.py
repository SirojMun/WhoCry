"""Olah hasil scripts/full_experiment.py menjadi tabel dan grafik, menurut reports/uji_penuh_rancangan.md.

    python scripts/full_report.py --work <folder>

Keluaran: reports/uji_penuh_tabel.md, reports/uji_penuh_{model,pasangan,wilayah,retrain}.csv, reports/figures/uji_penuh_*.png.
"""

import argparse
import json
import re
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import PatchCollection
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Polygon

from screen_report import (AQUA, BLUE, GRID, GROUPS, MUTED, NAIVE, ORANGE, SEASONS, TARGETS, Models, cost_scatter, fdr, heatmap, label,
                           lines, md, rain_table, retrain_tables)
from whocry import settings
from whocry.evaluate import diebold_mariano
from whocry.features.build import TARGET_NAMES

NAME = re.compile(r"(.+)_(S0|S4)_(?:d\d+_)?s(\d+)$")
UNITS = ("°C", "poin %", "poin %", "mm/jam")
LEADS = (1, 3, 6, 12, 24)
SHOWN = ("xgboost_S4", "gru_S4", "linear_S4")         # model yang digambar di grafik
KAGGLE_LAST = pd.Timestamp("2026-10-06 23:00")        # jam terbit terakhir pada hasil Kaggle (dm_tests.csv)
IFS_50R1 = pd.Timestamp("2026-05-12 06:00")           # ECMWF memperbarui IFS, sumber datanya, ke siklus 50r1 (Tech. Memo. 938)
MONTHS = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def ribuan(n):
    return f"{n:,.0f}".replace(",", ".")


def run_table(work):
    """Semua prediksi di <work>/pred beserta catatan pelatihannya."""
    rows = []
    for f in sorted((work / "pred").glob("*.npy")):
        model, variant, seed = NAME.match(f.stem).groups()
        info, trees, extra = work / "model" / f"{f.stem}.json", work / "model" / f.stem / "ringkasan.jsonl", {}
        if info.exists():
            extra = {k: json.loads(info.read_text())[k] for k in ("val_loss", "seconds", "n_params")}
        elif trees.exists():
            r = pd.read_json(trees, lines=True).drop_duplicates(["h", "k"], keep="last")
            extra = dict(val_loss=r["val"].mean(), seconds=r["detik"].sum(), n_params=r["pohon"].sum())
        rows.append(dict(model=model, variant=variant, seed=int(seed), file=f.stem, hidden=0, reg=False) | extra)
    return pd.DataFrame(rows)


def group_mean(err, code, n):
    """Rerata [N, G, K] per kelompok baris: [n, G, K]."""
    total = np.stack([[np.bincount(code, err[:, g, k], n) for k in range(err.shape[2])] for g in range(err.shape[1])])
    return total.transpose(2, 0, 1) / np.bincount(code, minlength=n)[:, None, None]


def scores(M, keys, column, names):
    """Skor tiap irisan; rumusnya sama dengan Models.score. Keluaran: tabel [model x irisan] dan galatnya per sel."""
    names = list(names)
    code = pd.Index(names).get_indexer(column)
    cells = {k: group_mean(M.err[k], code, len(names)) for k in dict.fromkeys([*keys, *NAIVE])}
    year, naive = M.naive(slice(None)), np.min([cells[k] for k in NAIVE], axis=0)
    base = (naive / year).mean(axis=(1, 2))
    table = pd.DataFrame({label(k): 100 * ((cells[k] / year).mean(axis=(1, 2)) / base - 1) for k in keys}, index=names).T
    return table, cells, naive


def daily_cells(M, days=1):
    """Galat tiap model per hari (atau blok beberapa hari) terbit: {kunci: [D, G, K]}."""
    code = ((M.issued.normalize() - M.issued.min().normalize()).days // days).to_numpy()
    return {k: group_mean(M.err[k], code, code.max() + 1) for k in M.keys}


def pair_table(M, keys, ref):
    """Semua pasangan model: selisih skor dan uji Diebold–Mariano dari galat harian dan blok mingguan."""
    series = [{k: (e / ref).mean(axis=(1, 2)) for k, e in daily_cells(M, d).items()} for d in (1, 7)]
    mean = {k: (M.err[k].mean(axis=0) / ref).mean() for k in keys}
    rows = [dict(a=a, b=b, model_a=label(a), model_b=label(b), selisih=100 * (mean[a] / mean[b] - 1),
                 **{f"p_{n}": diebold_mariano(s[a], s[b], h=2)[1] for n, s in zip(("harian", "mingguan"), series)})
            for i, a in enumerate(keys) for b in keys[i + 1:]]
    t = pd.DataFrame(rows)
    for n in ("harian", "mingguan"):
        t[f"nyata_{n}"] = fdr(t[f"p_{n}"])
    return t


def cell_tests(day, pairs):
    """Uji per variabel x kelompok jam untuk beberapa pasangan; koreksi FDR atas semua sel di tabel."""
    rows = []
    for a, b in pairs:
        for j, name in enumerate(TARGETS):
            for i, g in enumerate(GROUPS):
                x, y = day[a][:, i, j], day[b][:, i, j]
                rows.append(dict(a=a, b=b, variabel=name, jam=g, selisih=100 * (x.mean() / y.mean() - 1), p=diebold_mariano(x, y, h=2)[1]))
    t = pd.DataFrame(rows)
    t["nyata"] = fdr(t["p"])
    return t


def marked(t, value="selisih", sig="nyata"):
    return [f"{v:+.1f}{'*' if s else ''}" for v, s in zip(t[value], t[sig])]


def winners(M, keys, day):
    """Model dengan galat terendah di tiap sel, dibandingkan dengan peringkat kedua dan naif terbaik."""
    err = {k: M.err[k].mean(axis=0) for k in keys}
    pairs, rows = [], []
    for j, name in enumerate(TARGETS):
        for i, g in enumerate(GROUPS):
            first, second = sorted(keys, key=lambda k: err[k][i, j])[:2]
            naive = min(NAIVE, key=lambda k: M.err[k].mean(axis=0)[i, j])
            pairs.append((day[first][:, i, j], day[second][:, i, j]))
            rows.append({"variabel": name, "jam ke depan": g, "terbaik": label(first), "MAE": err[first][i, j], "kedua": label(second),
                         "selisih (%)": 100 * (err[first][i, j] / err[second][i, j] - 1), "naif terbaik": label(naive),
                         "MAE naif": M.err[naive].mean(axis=0)[i, j]})
    t = pd.DataFrame(rows)
    t["nyata"] = np.where(fdr([diebold_mariano(x, y, h=2)[1] for x, y in pairs]), "ya", "tidak")
    t["lebih baik dari naif (%)"] = 100 * (1 - t["MAE"] / t["MAE naif"])
    return t


def csi(hit, miss, false):
    return dict(CSI=hit / max(hit + miss + false, 1), POD=hit / max(hit + miss, 1), FAR=false / max(hit + false, 1))


def tuned_rain(M, work, keys, runs):
    """Deteksi hujan >= 1 mm/jam dengan ambang yang memberi CSI tertinggi pada 2024; rata-rata antar-seed."""
    seen, obs = np.load(work / "truth_val.npz")["y"] >= 1.0, M.y[..., 3] >= 1.0
    grid, count = np.arange(0.1, 1.05, 0.05), lambda fc, o: ((fc & o).sum(), (~fc & o).sum(), (fc & ~o).sum())
    rows = []
    for k in keys:
        parts = []
        for f in runs.loc[runs["model"] + "_" + runs["variant"] == k, "file"]:
            v, p = np.load(work / "val_rain" / f"{f}.npy"), np.load(work / "pred" / f"{f}.npy", mmap_mode="r")[..., 3]
            best = grid[np.argmax([csi(*count(v >= q, seen))["CSI"] for q in grid])]
            fc = p >= best
            parts.append({"ambang (mm)": best, **csi(*count(fc, obs)),
                          **{f"CSI {g}": csi(*count(fc[:, s], obs[:, s]))["CSI"] for g, s in GROUPS.items()},
                          **{f"CSI {n}": csi(*count(fc[M.season == n], obs[M.season == n]))["CSI"] for n in SEASONS}})
        rows.append(pd.DataFrame(parts).mean().rename(label(k)))
    return pd.DataFrame(rows)


def heavy_rain(M, work, keys):
    """Hujan lebih deras: berapa yang tercatat dan berapa yang ditebak sederas itu (seed pertama)."""
    y, rows = M.y[..., 3], []
    for k in keys:
        p = np.load(work / "pred" / f"{M.info[k]['file']}.npy", mmap_mode="r")[..., 3]
        rows.append({"model": label(k), "tebakan tertinggi (mm/jam)": p.max()}
                    | {f"POD ≥ {q} mm": ((p >= q) & (y >= q)).sum() / max((y >= q).sum(), 1) for q in (1, 5, 10)})
    return pd.DataFrame(rows)


def weekly_strategies(work, weeks):
    """MAE mingguan tiap strategi dalam satuan asli, rata-rata antar-seed: {strategi: [minggu, variabel]}."""
    d = pd.concat([pd.read_csv(f, parse_dates=["start"]) for f in sorted((work / "retrain").glob("*.csv"))], ignore_index=True)
    by = [d["run"], d["seed"], np.searchsorted(weeks, d["start"].to_numpy(), side="right") - 1]
    mae = d[[f"mae_{t}" for t in TARGET_NAMES]].mul(d["n"], axis=0).groupby(by).sum().div(d["n"].groupby(by).sum(), axis=0)
    return {r: g.groupby(level=2).mean().to_numpy() for r, g in mae.groupby(level=0)}


def fixed_vs_retrained(M, work, weeks, key):
    """Model yang tidak pernah dilatih ulang dibanding tiap strategi: MAE semua jam, dirata-rata atas 4 variabel terhadap R0."""
    hours = np.array([s.stop - s.start for s in GROUPS.values()]) / 24
    code = np.searchsorted(weeks, M.issued.to_numpy(), side="right") - 1
    fixed, runs = np.einsum("g,ngk->nk", hours, group_mean(M.err[key], code, len(weeks))), weekly_strategies(work, weeks)
    base = runs["R0"].mean(axis=0)
    a, rows = (fixed / base).mean(axis=1), []
    for n, mae in runs.items():
        b = (mae / base).mean(axis=1)
        rows.append({"strategi": n, "selisih": 100 * (a.mean() / b.mean() - 1), "p": diebold_mariano(a, b, h=2)[1]}
                    | {t: 100 * (fixed[:, j].mean() / mae[:, j].mean() - 1) for j, t in enumerate(TARGETS)})
    t = pd.DataFrame(rows).sort_values("selisih", ascending=False)
    t.insert(3, "nyata", np.where(fdr(t["p"]), "ya", "tidak"))
    return t


def by_half(weekly):
    """Perubahan terhadap R0 per setengah tahun; * = nyata (Diebold–Mariano mingguan, FDR atas seluruh tabel)."""
    half = weekly.index.year.astype(str) + np.where(weekly.index.month <= 6, "-I", "-II")
    rows = [dict(strategi=n, paruh=h, selisih=100 * (g[n].mean() / g["R0"].mean() - 1), p=diebold_mariano(g[n].to_numpy(), g["R0"].to_numpy(), h=2)[1])
            for h, g in weekly.groupby(half) for n in weekly if n != "R0"]
    t = pd.DataFrame(rows)
    t["isi"] = marked(t.assign(nyata=fdr(t["p"])))
    return t.pivot(index="strategi", columns="paruh", values="isi").rename_axis(None)


def dry_seasons():
    """Rerata Juni–September tiap tahun dari data mentah, untuk melihat seberapa berbeda 2026 dari tahun-tahun latih."""
    names = {"temperature_2m": "suhu (°C)", "relative_humidity_2m": "kelembapan (%)", "precipitation": "hujan (mm/hari)", "shortwave_radiation": "radiasi (W/m²)",
             "cloud_cover": "awan (%)", "cloud_cover_high": "awan tinggi (%)"}
    d = pd.read_parquet(settings.DATA_DIR / "processed" / "hourly.parquet", columns=["time", *names])
    t = pd.to_datetime(d["time"])
    m = t.dt.month.isin((6, 7, 8, 9))
    g = d.loc[m, list(names)].astype("float64").groupby(t[m].dt.year).mean()
    return g.assign(precipitation=24 * g["precipitation"]).rename(columns=names).rename_axis(None)


def same_months(M, keys, weekly):
    """Skor model dan manfaat pelatihan ulang sesudah IFS_50R1, dibanding tanggal yang sama setahun sebelumnya."""
    year, last = pd.DateOffset(years=1), M.issued.max()
    names = [f"{a:%d-%m-%Y} – {b:%d-%m-%Y}" for a, b in ((IFS_50R1 - year, last - year), (IFS_50R1, last))]
    part = lambda t: np.select([(t >= IFS_50R1 - year) & (t <= last - year), t >= IFS_50R1], names, "lain")
    rows = [dict(strategi=k, masa=n, selisih=100 * (g[k].mean() / g["R0"].mean() - 1), p=diebold_mariano(g[k].to_numpy(), g["R0"].to_numpy(), h=2)[1])
            for n in names for g in [weekly[part(weekly.index) == n]] for k in weekly if k != "R0"]
    t = pd.DataFrame(rows)
    t["isi"] = marked(t.assign(nyata=fdr(t["p"])))
    return scores(M, keys, part(M.issued), [*names, "lain"])[0][names], t.pivot(index="strategi", columns="masa", values="isi")[names].rename_axis(None)


def kaggle_check(M, work, runs):
    """MAE di sini (rata-rata seed) dibanding hasil pelatihan di Kaggle pada rentang uji yang sama."""
    old = pd.read_csv(settings.ROOT / "reports" / "dm_tests.csv")
    old = pd.concat([old[[s, "target", "horizon", f"mae_{s}"]].set_axis(["model", "target", "jam", "kaggle"], axis=1) for s in "AB"]).drop_duplicates()
    rows, keep = [], M.issued <= KAGGLE_LAST
    for k, g in runs.groupby(runs["model"] + "_" + runs["variant"]):
        if k not in set(old["model"]):
            continue
        hours = sorted(old["jam"].unique())
        mae = np.mean([np.abs(np.load(work / "pred" / f"{f}.npy", mmap_mode="r")[:, [h - 1 for h in hours]] - M.y[:, [h - 1 for h in hours]])[keep].mean(axis=0, dtype="float64")
                       for f in g["file"]], axis=0)
        rows += [dict(model=k, target=t, jam=h, di_sini=mae[i, j]) for i, h in enumerate(hours) for j, t in enumerate(TARGET_NAMES)]
    t = old.merge(pd.DataFrame(rows, columns=["model", "target", "jam", "di_sini"]), on=["model", "target", "jam"])
    t["selisih (%)"] = 100 * (t["di_sini"] / t["kaggle"] - 1)
    return t


def dry_guess(M, keys, ref):
    """Tebakan "selalu 0 mm" untuk hujan: galatnya dibanding model, dan skor model bila tebakan itu ikut menjadi pembanding naif."""
    y, k = M.y[..., 3], TARGETS.index("Hujan")
    mae, mse = (np.stack([v[:, s].mean(axis=1, dtype="float64") for s in GROUPS.values()], axis=1) for v in (np.abs(y), y ** 2))
    code = (M.issued.normalize() - M.issued.min().normalize()).days.to_numpy()
    zero, rows = group_mean(mae[..., None], code, code.max() + 1)[..., 0], []
    for m in keys:
        daily = group_mean(M.err[m][..., k:], code, code.max() + 1)[..., 0]
        rows += [dict(model=label(m), jam=g, selisih=100 * (daily[:, i].mean() / zero[:, i].mean() - 1), p=diebold_mariano(daily[:, i], zero[:, i], h=2)[1])
                 for i, g in enumerate(GROUPS)]
    test = pd.DataFrame(rows)
    test["isi"] = marked(test.assign(nyata=fdr(test["p"])))
    rain = {"Selalu 0 mm": (mae.mean(axis=0), mse.mean(axis=0))} | {label(m): (M.err[m].mean(axis=0)[:, k], M.sq[m].mean(axis=0)[:, k]) for m in [*keys, "climatology_S0"]}
    rain = pd.DataFrame({n: {f"MAE {g}": a[i] for i, g in enumerate(GROUPS)} | {f"RMSE {g}": np.sqrt(b[i]) for i, g in enumerate(GROUPS)} for n, (a, b) in rain.items()}).T
    wide = ref.copy()
    wide[:, k] = np.minimum(ref[:, k], mae.mean(axis=0))
    cells = {m: M.err[m].mean(axis=0) for m in keys}
    score = pd.DataFrame({label(m): {"skor": 100 * ((e / ref).mean() - 1), "dengan selalu 0 mm": 100 * ((e / wide).mean() - 1), "tanpa hujan": 100 * ((e / ref)[:, :k].mean() - 1)}
                          for m, e in cells.items()}).T
    return 100 * (y == 0).mean(), rain, test.pivot(index="model", columns="jam", values="isi").loc[[label(m) for m in keys], list(GROUPS)].rename_axis(None), score, pair_table(M, keys, wide)


# ---------- Grafik ----------

def lead_curves(M, path):
    """MAE menurut jam ke depan, satu panel per variabel."""
    fig, axes = plt.subplots(2, 2, figsize=(9, 6), constrained_layout=True)
    naive = np.min([M.lead[k] for k in NAIVE], axis=0)
    series = [(label(k), M.lead[k], c, "-") for k, c in zip(SHOWN, (BLUE, ORANGE, AQUA)) if k in M.lead] + [("Naif terbaik", naive, MUTED, "--")]
    for j, ax in enumerate(axes.flat):
        for name, y, color, style in series:
            ax.plot(range(1, 25), y[:, j], color=color, linewidth=2, linestyle=style, label=name)
        ax.set_title(f"{TARGETS[j]} ({UNITS[j]})", loc="left", fontsize=10.5)
        ax.set_xticks([1, 6, 12, 18, 24])
        ax.set_ylim(0)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
    for ax in axes[1]:
        ax.set_xlabel("Jam ke depan")
    fig.legend(*axes[0, 0].get_legend_handles_labels(), frameon=False, ncol=4, loc="outside lower center", fontsize=9)
    fig.suptitle("Galat rata-rata (MAE) menurut jam ke depan, masa uji 2025–2026", x=0.01, ha="left", fontsize=11)
    fig.savefig(path)
    plt.close(fig)


def region_map(score, title, path):
    """Peta skor per wilayah (makin gelap = makin jauh lebih baik dari naif)."""
    shapes, values = [], []
    for f in json.loads((settings.ROOT / "config" / "wilayah.geojson").read_text(encoding="utf-8"))["features"]:
        g = f["geometry"]
        if f["properties"]["adm2"] in score:
            for part in [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]:
                shapes.append(Polygon(np.asarray(part[0])[:, :2]))
                values.append(-score[f["properties"]["adm2"]])
    fig, ax = plt.subplots(figsize=(8.5, 5))
    c = PatchCollection(shapes, cmap=LinearSegmentedColormap.from_list("biru", ["#e8f1fb", "#257de0", "#0c3a72"]), edgecolor="white", linewidth=0.8)
    c.set_array(np.array(values))
    ax.add_collection(c)
    ax.autoscale()
    ax.set_aspect(1 / np.cos(np.radians(7.3)))
    ax.axis("off")
    bar = fig.colorbar(c, ax=ax, orientation="horizontal", fraction=0.045, pad=0.02, aspect=40)
    bar.set_label("Galat lebih rendah dari naif terbaik (%)")
    bar.outline.set_visible(False)
    ax.set_title(title, loc="left", fontsize=11)
    fig.savefig(path)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=settings.ROOT / "reports")
    a = ap.parse_args()
    figs = a.out / "figures"
    figs.mkdir(parents=True, exist_ok=True)
    runs = run_table(a.work).reindex(columns=["model", "variant", "seed", "file", "hidden", "reg", "val_loss", "seconds", "n_params"])
    M = Models(a.work, runs)
    ref, day, everything = M.naive(slice(None)), daily_cells(M), np.ones(len(M.issued), bool)
    score = lambda err: 100 * ((err / ref).mean(axis=(-2, -1)) - 1)
    keys = sorted(M.keys, key=lambda k: score(M.err[k].mean(axis=0)))
    learned = [k for k in keys if k not in NAIVE]
    span = f"{M.issued.min():%d-%m-%Y %H.00} sampai {M.issued.max():%d-%m-%Y %H.00} UTC"
    t = ["# Tabel uji penuh", "", f"Dibuat oleh `scripts/full_report.py` menurut [rancangan](uji_penuh_rancangan.md). Masa uji: waktu terbit {span}, "
         f"{ribuan(len(M.issued))} prakiraan.", "",
         "**Skor** = rata-rata rasio MAE terhadap pembanding naif terbaik atas 4 variabel × 4 kelompok jam, dikurangi 1, dalam persen. Negatif berarti "
         "lebih baik. Tanda * berarti selisihnya nyata (Diebold–Mariano harian, FDR 5%).", ""]

    # 1–2. Peringkat dan uji beda
    sq = {k: M.sq[k].mean(axis=0) for k in M.keys}
    best_sq = np.min([sq[k] for k in NAIVE], axis=0)
    table = pd.DataFrame([dict(kunci=k, model=label(k), skor=score(M.err[k].mean(axis=0)), tiap_seed="; ".join(f"{v:+.1f}" for v in score(M.per_seed[k])), sebaran_seed=score(M.per_seed[k]).std(ddof=1) if len(M.per_seed[k]) > 1 else np.nan,
                               skor_rmse=100 * (np.sqrt(sq[k] / best_sq).mean() - 1), seed=M.info[k]["seeds"], loss_validasi=M.info[k]["val_loss"],
                               menit_latih=M.info[k]["detik"] / 60, parameter_atau_pohon=M.info[k]["parameter"],
                               **{f"{v} {g}": M.err[k].mean(axis=0)[i, j] for j, v in enumerate(TARGETS) for i, g in enumerate(GROUPS)}) for k in keys])
    table.round(5).to_csv(a.out / "uji_penuh_model.csv", index=False)
    show = table.iloc[:, 1:10].copy()
    for c, f in (("skor", "{:+.2f}"), ("sebaran_seed", "{:.2f}"), ("skor_rmse", "{:+.2f}"), ("loss_validasi", "{:.4f}"), ("menit_latih", "{:.0f}")):
        show[c] = [f.format(v) if np.isfinite(v) else "–" for v in show[c]]
    show["parameter_atau_pohon"] = [ribuan(v) if np.isfinite(v) else "–" for v in show["parameter_atau_pohon"]]
    t += ["## 1. Peringkat model", "", show.to_markdown(index=False, disable_numparse=True), "",
          "`sebaran_seed` = simpangan baku skor antar-seed. `parameter_atau_pohon`: jumlah bobot, atau jumlah pohon untuk XGBoost.", ""]
    pairs = pair_table(M, keys, ref)
    pairs.round(5).to_csv(a.out / "uji_penuh_pasangan.csv", index=False)
    grid = pd.DataFrame("", index=[label(k) for k in keys], columns=[label(k) for k in keys])
    for r in pairs.itertuples():
        grid.loc[r.model_a, r.model_b] = f"{r.selisih:+.1f}{'*' * (int(r.nyata_harian) + int(r.nyata_harian and r.nyata_mingguan))}"
    t += ["## 2. Beda antarmodel", "", "Selisih galat baris terhadap kolom, dalam persen. * = nyata pada uji harian; ** = nyata juga pada blok mingguan.", "",
          md(grid.iloc[:-1, 1:]), ""]

    # 3–5. Per variabel dan jam ke depan
    t += ["## 3. MAE per variabel dan kelompok jam", ""]
    for name, unit in zip(TARGETS, UNITS):
        t += [f"### {name} ({unit})", "", md(table.set_index("model")[[f"{name} {g}" for g in GROUPS]], ".3f"), ""]
    t += ["### Terbaik di tiap sel", "", md(winners(M, keys, day), ".3f", False), ""]
    t += ["## 4. MAE, RMSE, dan R² pada jam tertentu", ""]
    var = M.y.var(axis=0, dtype="float64")
    for j, (name, unit) in enumerate(zip(TARGETS, UNITS)):
        cols = {}
        for h in LEADS:
            cols |= {f"MAE {h}": {label(k): M.lead[k][h - 1, j] for k in keys}, f"RMSE {h}": {label(k): np.sqrt(M.lead_sq[k][h - 1, j]) for k in keys},
                     f"R² {h}": {label(k): 1 - M.lead_sq[k][h - 1, j] / var[h - 1, j] for k in keys}}
        t += [f"### {name} ({unit})", "", md(pd.DataFrame(cols)[sorted(cols, key=lambda c: c.split()[0])], ".3f"), ""]
    spatial = [(f"{m}_S4", f"{m}_S0") for m in ("linear", "gru", "xgboost") if f"{m}_S4" in M.err and f"{m}_S0" in M.err]
    if spatial:
        c = cell_tests(day, spatial)
        c["isi"] = marked(c)
        t += ["## 5. Dengan tetangga arah angin (S4) dibanding tanpa (S0)", "", "Perubahan MAE dalam persen; negatif berarti tetangga membantu.", ""]
        for x, y in spatial:
            s = pairs[((pairs["a"] == x) & (pairs["b"] == y)) | ((pairs["a"] == y) & (pairs["b"] == x))].iloc[0]
            total = 100 * ((M.err[x].mean(axis=0) / ref).mean() / (M.err[y].mean(axis=0) / ref).mean() - 1)
            t += [f"### {label(x)}: keseluruhan {total:+.2f}%{' (nyata)' if s.nyata_harian else ' (tidak nyata)'}, p harian {s.p_harian:.4f}, p mingguan {s.p_mingguan:.4f}", "",
                  md(c[c["a"] == x].pivot(index="variabel", columns="jam", values="isi").loc[TARGETS, list(GROUPS)]), ""]

    # 6–9. Irisan
    season, cells, naive = scores(M, keys, M.season, SEASONS)
    t += ["## 6. Skor per musim", "", md(season, "+.1f"), ""]
    for j, name in enumerate(TARGETS):
        t += [f"### {name}", "", md(pd.DataFrame({s: {label(k): 100 * ((cells[k][i, :, j] / naive[i, :, j]).mean() - 1) for k in learned}
                                                  for i, s in enumerate(SEASONS)}), "+.1f"), ""]
    weather = {s: {"suhu rata-rata (°C)": M.y[m][..., 0].mean(), "awan rata-rata (%)": M.y[m][..., 2].mean(), "hujan (mm/hari)": 24 * M.y[m][..., 3].mean(),
                   "jam dengan hujan ≥ 1 mm (%)": 100 * (M.y[m][..., 3] >= 1).mean()} for s, m in ((s, M.season == s) for s in SEASONS)}
    t += ["### Keadaan cuaca masa uji", "", md(pd.DataFrame(weather), ".2f"), ""]
    ym = M.issued.strftime("%Y-%m")
    month = scores(M, keys, ym, sorted(set(ym)))[0]
    t += ["## 7. Skor per bulan dan tahun", "", md(month, "+.1f"), "", md(scores(M, keys, M.issued.year, sorted(set(M.issued.year)))[0], "+.1f"), "",
          "## 8. Skor per wilayah", "", md(scores(M, keys, M.zone, sorted(set(M.zone)))[0], "+.1f"), ""]
    loc = pd.read_csv(settings.LOCATIONS_CSV, dtype={"adm2": str}).set_index("adm2")["nama"]
    region = scores(M, learned, M.adm2, sorted(set(M.adm2)))[0].T
    region.insert(0, "wilayah", loc.reindex(region.index))
    region.round(3).to_csv(a.out / "uji_penuh_wilayah.csv", index_label="adm2")
    t += [md(region.sort_values(label(learned[0])).set_index("wilayah").rename_axis(None), "+.1f"), "", "## 9. Menurut jam", "", "### Skor menurut jam terbit (WIB)", ""]
    issue = (M.issued.hour.to_numpy() + 7) % 24
    t += [md(scores(M, keys, issue, range(24))[0], "+.1f"), "", f"### MAE {label(learned[0])} menurut jam sasaran (WIB)", "",
          md(pd.DataFrame({f"{h:02d}": dict(zip(TARGETS, M.hour[learned[0]][h])) for h in range(0, 24, 2)}), ".2f"), ""]

    # 10. Hujan
    wet = [k for k in keys if k not in ("persistence_S0", "climatology_S0")]
    rain = rain_table(M, wet)
    t += ["## 10. Deteksi hujan ≥ 1 mm/jam", "", "### Ambang tebakan 1 mm", ""]
    t += [md(rain[rain["musim"] == "Setahun"].set_index("model")[["CSI", "POD", "FAR"]].rename_axis(None), ".3f"), ""]
    if (a.work / "truth_val.npz").exists():
        t += ["### Ambang dipilih pada 2024", "", md(tuned_rain(M, a.work, wet, runs), ".3f"), ""]
    heavy = heavy_rain(M, a.work, [k for k in SHOWN if k in M.err])
    unique = np.unique(np.stack([M.issued.asi8 // 3_600_000_000_000, pd.factorize(M.adm2)[0]], 1), axis=0)
    t += ["### Hujan yang lebih deras (seed pertama)", "", f"Hujan tertinggi di data: {M.y[..., 3].max():.1f} mm/jam. Bagian prakiraan dengan hujan ≥ 5 mm: "
          f"{100 * (M.y[..., 3] >= 5).mean():.2f}%, ≥ 10 mm: {100 * (M.y[..., 3] >= 10).mean():.3f}%.", "", md(heavy, ".3f", False), ""]
    assert len(unique) == len(M.issued)       # tiap (waktu terbit, wilayah) dinilai tepat sekali

    # 11. SARIMA
    if "sarima_S0" in M.err:
        mask = np.isfinite(M.err["sarima_S0"]).all(axis=(1, 2))
        sub = pd.DataFrame({label(k): dict(zip(TARGETS, M.err[k][mask].mean(axis=(0, 1)))) | {"skor": M.score(k, mask), "p vs SARIMA": np.nan if k == "sarima_S0" else
                            M.dm(k, "sarima_S0", mask)[1]} for k in [*keys, "sarima_S0"]}).T.sort_values("skor")
        t += ["## 11. SARIMA", "", f"{mask.sum()} prakiraan di {len(set(M.adm2[mask]))} wilayah; semua model dinilai pada baris yang sama.", "", md(sub, ".3f"), ""]

    # 12. Pelatihan ulang
    r = retrain_tables(a.work)
    if r:
        res, weekly = r
        res["minggu_terburuk"] = res["strategi"].map((100 * (weekly.div(weekly["R0"], axis=0) - 1)).max())
        res.round(5).to_csv(a.out / "uji_penuh_retrain.csv", index=False)
        t += ["## 12. Pelatihan ulang (GRU S4)", "", "Perubahan galat ternormalisasi terhadap R0 (tidak pernah dilatih ulang), dalam persen. Biaya = juta contoh yang "
              "dilatih selama masa uji, termasuk percobaan yang ditolak. `minggu_lebih_baik` = bagian minggu yang galatnya di bawah R0 (%), `minggu_terburuk` = "
              "kenaikan galat terbesar dalam satu minggu (%).", "",
              md(res[["strategi", "perubahan", *TARGETS, "minggu_lebih_baik", "minggu_terburuk", "p", "signifikan", "pembaruan", "biaya", "seed"]], ".3f", False), "",
              "### Per musim", "", md(res.set_index("strategi")[[*SEASONS]], "+.2f"), "", "### Per setengah tahun", "",
              "* = nyata terhadap R0 (Diebold–Mariano mingguan, FDR 5%).", "", by_half(weekly).to_markdown(disable_numparse=True), ""]
        names = [n for n in res["strategi"] if n != "R0"]
        pr = pd.DataFrame([dict(a=a_, b=b_, selisih=100 * (weekly[a_].mean() / weekly[b_].mean() - 1), p=diebold_mariano(weekly[a_].to_numpy(), weekly[b_].to_numpy(), h=2)[1])
                           for i, a_ in enumerate(names) for b_ in names[i + 1:]])
        pr["isi"] = marked(pr.assign(nyata=fdr(pr["p"])))
        t += ["### Antar-strategi", "", "Selisih galat baris terhadap kolom, dalam persen. * = nyata.", "",
              pr.pivot(index="a", columns="b", values="isi").reindex(index=names[:-1], columns=names[1:]).fillna("").rename_axis(None).to_markdown(disable_numparse=True), ""]
        if "KONTROL-1" in weekly:
            c = pd.DataFrame([dict(strategi=n, selisih=100 * (weekly[n].mean() / weekly["KONTROL-1"].mean() - 1),
                                   p=diebold_mariano(weekly[n].to_numpy(), weekly["KONTROL-1"].to_numpy(), h=2)[1]) for n in weekly if n not in ("R0", "KONTROL-1")])
            c["nyata"] = np.where(fdr(c["p"]), "ya", "tidak")
            t += ["### Dibanding KONTROL-1 (latihan sama banyak, tanpa data baru)", "", md(c, ".3f", False), ""]
        t += [f"### {label(learned[0])} tanpa pelatihan ulang dibanding GRU yang dilatih ulang", "", "Tambahan, tidak ada di rancangan. MAE semua jam ke depan dalam satuan asli, "
              "dirata-rata atas 4 variabel; negatif berarti model tanpa pelatihan ulang lebih akurat.", "",
              md(fixed_vs_retrained(M, a.work, weekly.index.to_numpy(), learned[0]), ".3f", False), ""]
        cost_scatter(res[res["strategi"] != "R0"], figs / "uji_penuh_retrain_biaya.png", "Ketepatan dan biaya tiap strategi (makin ke bawah makin baik)",
                     "Biaya: juta contoh yang dilatih selama masa uji (skala log)", (0.4, 40), (0.5, 1, 2, 5, 10, 20))
        smooth = (100 * (weekly.rolling(8, min_periods=4).mean().div(weekly["R0"].rolling(8, min_periods=4).mean(), axis=0) - 1)).iloc[3:]
        ticks = [i for i, d in enumerate(smooth.index) if i == 0 or (d.month - 1) // 3 != (smooth.index[i - 1].month - 1) // 3]
        lines({n: smooth[n].to_numpy() for n in ("R2R-1", "R4-1", "ONLINE", "KONTROL-1") if n in smooth}, "Perubahan galat terhadap R0, rata-rata 8 minggu",
              "% (negatif = lebih baik)", figs / "uji_penuh_retrain_waktu.png", (ticks, [f"{MONTHS[smooth.index[i].month - 1]} {smooth.index[i].year}" for i in ticks]))

    # 13. Pemeriksaan terhadap hasil Kaggle
    k = kaggle_check(M, a.work, runs)
    if len(k):
        t += ["## 13. Dibanding pelatihan di Kaggle", "", f"MAE rata-rata seed di sini terhadap `dm_tests.csv`, waktu terbit sampai {KAGGLE_LAST:%d-%m-%Y}.", "",
              md(k.pivot(index=["model", "target"], columns="jam", values="selisih (%)").reset_index(), "+.1f", False), ""]

    # 14. Sumber data berubah di tengah masa uji
    if r and M.issued.max() > IFS_50R1:
        by_model, by_strategy = same_months(M, learned, weekly)
        t += ["## 14. Sebelum dan sesudah IFS 50r1", "", f"Tambahan, tidak ada di rancangan. Sejak {IFS_50R1:%d-%m-%Y %H.00} UTC data IFS berasal dari siklus 50r1.", "",
              "### Juni–September tiap tahun, rata-rata 40 wilayah", "", md(dry_seasons(), ".1f"), "", "### Skor pada tanggal yang sama", "", md(by_model, "+.1f"), "",
              "### Pelatihan ulang GRU terhadap R0 pada tanggal yang sama", "", "Dalam persen; * = nyata (FDR 5%).", "",
              by_strategy.to_markdown(disable_numparse=True), ""]

    # 15. Pembanding "selalu tidak hujan"
    dry, rain0, versus, score0, pairs0 = dry_guess(M, learned, ref)
    t += ["## 15. Pembanding \"selalu tidak hujan\"", "", f"Tambahan, tidak ada di rancangan. {dry:.1f}% jam di masa uji tanpa hujan sama sekali (0 mm).", "",
          "### Galat hujan (mm/jam)", "", md(rain0, ".3f"), "", "### MAE model terhadap \"selalu 0 mm\"", "",
          "Dalam persen; positif berarti model kalah. * = nyata (Diebold–Mariano harian, FDR 5%).", "", versus.to_markdown(disable_numparse=True), "",
          "### Skor bila \"selalu 0 mm\" ikut menjadi pembanding naif", "", md(score0, "+.1f"), "",
          f"Selisih {label(learned[0])} dengan model lain, dengan pembanding baru:", "",
          md(pairs0.loc[pairs0["a"] == learned[0], ["model_b", "selisih", "p_harian", "p_mingguan"]], ".4f", False), ""]

    top = [k for k in SHOWN if k in keys]
    heatmap(season.loc[[label(k) for k in learned]], "Galat dibanding pembanding naif terbaik, per musim 2025–2026 (biru = lebih baik)", figs / "uji_penuh_musim.png")
    lead_curves(M, figs / "uji_penuh_jam_ke_depan.png")
    names = list(month.columns)
    ticks = range(0, len(names), 3)
    lines({label(k): month.loc[label(k)].to_numpy() for k in top}, "Galat dibanding naif terbaik per bulan", "% (negatif = lebih baik)", figs / "uji_penuh_bulan.png",
          (ticks, [f"{MONTHS[int(names[i][5:]) - 1]} {names[i][:4]}" for i in ticks]))
    region_map(region[label(learned[0])], f"{label(learned[0])}: seberapa jauh lebih baik dari naif, per wilayah", figs / "uji_penuh_wilayah.png")
    (a.out / "uji_penuh_tabel.md").write_text("\n".join(t), encoding="utf-8")
    print(f"laporan: {a.out / 'uji_penuh_tabel.md'}")


if __name__ == "__main__":
    main()
