"""Olah hasil screen_models.py dan screen_retrain.py menjadi tabel dan grafik.

    python scripts/screen_report.py --work <folder>

Keluaran: reports/seleksi_tabel.md, reports/seleksi_model.csv, reports/seleksi_retrain.csv, reports/figures/seleksi_*.png.
"""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm  # noqa: E402

from whocry import settings  # noqa: E402
from whocry.evaluate import diebold_mariano  # noqa: E402
from whocry.features.build import TARGET_NAMES  # noqa: E402
from whocry.features.spatial import coast_distances  # noqa: E402

NAIVE = ["persistence_S0", "seasonal_naive_S0", "climatology_S0"]
LABELS = {"persistence": "Nilai terakhir (persistence)", "seasonal_naive": "Nilai 24 jam lalu", "climatology": "Klimatologi",
          "linear": "Regresi linier", "lstm": "LSTM", "gru": "GRU", "gru_res": "GRU + bobot nilai terakhir",
          "dlinear": "DLinear", "nlinear": "NLinear", "xgboost": "XGBoost", "tcn": "TCN", "cnn_gru": "CNN-GRU",
          "cnn_lstm": "CNN-LSTM", "seq2seq": "LSTM seq2seq", "transformer": "Transformer", "gnn": "GNN arah angin",
          "sarima": "SARIMA"}
TARGETS = ["Suhu", "Kelembapan", "Awan", "Hujan"]
GROUPS = {"1 jam": slice(0, 1), "2–6 jam": slice(1, 6), "7–12 jam": slice(6, 12), "13–24 jam": slice(12, 24)}
SEASONS = {"Hujan (Des–Feb)": (12, 1, 2), "Peralihan (Mar–Mei)": (3, 4, 5),
           "Kemarau (Jun–Agu)": (6, 7, 8), "Peralihan (Sep–Nov)": (9, 10, 11)}
INK, MUTED, GRID, BLUE, ORANGE, AQUA, YELLOW = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230", "#00b894", "#f2a600"
DIVERGING = LinearSegmentedColormap.from_list("bk", ["#ec4647", "#efefef", "#257de0"])
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": INK, "axes.edgecolor": GRID, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.dpi": 150, "savefig.bbox": "tight"})


def label(key):
    model, variant = key.rsplit("_", 1)
    return LABELS[model] + (" (tanpa fitur spasial)" if variant == "S0" and model in ("linear", "lstm", "gru", "gnn", "xgboost") else "")


def md(df, fmt=".2f", index=True):
    return df.to_markdown(index=index, floatfmt=fmt)


def fdr(p, q=0.05):
    """Benjamini–Hochberg: True bila lolos pada FDR q."""
    p = np.asarray(p, dtype=float)
    order = np.argsort(p)
    passed = p[order] <= q * np.arange(1, len(p) + 1) / len(p)
    out = np.zeros(len(p), bool)
    if passed.any():
        out[order[: np.max(np.flatnonzero(passed)) + 1]] = True
    return out


# ---------- Model ----------

def pick_configs(work):
    """Per (model, varian): konfigurasi dengan loss validasi 2023 terendah pada seed 0, beserta semua seed-nya."""
    runs = pd.DataFrame([json.loads(p.read_text()) | {"file": p.stem} for p in (work / "pred").glob("*.json")])
    runs["reg"] = runs["reg"].eq(True) if "reg" in runs else False
    runs["val_loss"] = runs["val_loss"].astype(float).fillna(0.0)
    best = runs[runs["seed"] == 0].reset_index(drop=True)
    best = best.loc[best.groupby(["model", "variant"])["val_loss"].idxmin()]
    return runs.merge(best[["model", "variant", "hidden", "reg"]], on=["model", "variant", "hidden", "reg"])


def grouped(err):
    """Rerata per kelompok jam: [N, G, K]. float64, karena menjumlahkan ratusan ribu baris float32 membuang galat yang kecil."""
    return np.stack([err[:, s].mean(axis=1, dtype="float64") for s in GROUPS.values()], axis=1)


def ratio(err, ref):
    """Rerata rasio MAE terhadap acuan atas semua target x kelompok horizon."""
    return float(np.mean(err / ref))


class Models:
    def __init__(self, work, chosen=None):
        """chosen: tabel run yang dinilai (bawaan: konfigurasi terbaik hasil seleksi)."""
        t = np.load(work / "truth.npz", allow_pickle=True)
        self.y, self.issued, self.adm2 = t["y"], pd.DatetimeIndex(t["issued"]), t["adm2"]
        loc = pd.read_csv(settings.LOCATIONS_CSV, dtype={"adm2": str})
        coast = coast_distances(loc["lat"].to_numpy(), loc["lon"].to_numpy())
        zone = np.select([loc["elevasi"] >= 500, coast[:, 0] < 20, coast[:, 1] < 20],
                         ["Pegunungan (≥ 500 m)", "Pantai utara (< 20 km)", "Pantai selatan (< 20 km)"], "Pedalaman rendah")
        self.zone = pd.Series(zone, index=loc["adm2"]).loc[t["adm2"]].to_numpy()
        self.valid_hour = (self.issued.hour.to_numpy()[:, None] + np.arange(1, 25) + 7) % 24           # WIB
        self.info, self.per_seed, fields = {}, {}, ("err", "sq", "lead", "lead_sq", "rain", "wet", "hour")
        for name in fields:
            setattr(self, name, {})
        chosen = pick_configs(work) if chosen is None else chosen
        for (m, v), g in chosen.groupby(["model", "variant"]):
            key = f"{m}_{v}"
            with ThreadPoolExecutor(3) as ex:
                parts = list(ex.map(self.summary, [work / "pred" / f"{f}.npy" for f in g["file"]]))
            for name in fields:
                getattr(self, name)[key] = np.mean([q[name] for q in parts], axis=0)
            self.per_seed[key] = np.stack([q["err"].mean(axis=0) for q in parts])                       # [seed, G, K]
            self.info[key] = dict(file=g.sort_values("seed")["file"].iloc[0], hidden=int(g["hidden"].iloc[0]), reg=bool(g["reg"].iloc[0]), seeds=len(g),
                                  val_loss=g["val_loss"].mean(), detik=g["seconds"].mean(), parameter=g["n_params"].mean())
        self.keys = [k for k in self.err if not k.startswith("sarima")]
        self.season = np.empty(len(self.issued), dtype=object)
        for name, months in SEASONS.items():
            self.season[self.issued.month.isin(months)] = name

    def summary(self, path):
        """Galat satu run: per kelompok jam (tiap sampel), per jam ke depan, per jam sasaran, dan hitungan hujan >= 1 mm/jam."""
        p, wet = np.load(path), self.y[..., 3] >= 1.0
        e, fc = np.abs(p - self.y), p[..., 3] >= 1.0
        sq = e ** 2
        return dict(err=grouped(e), sq=grouped(sq), lead=e.mean(axis=0, dtype="float64"), lead_sq=sq.mean(axis=0, dtype="float64"),
                    rain=np.stack([(wet & fc).sum(1), (wet & ~fc).sum(1), (~wet & fc).sum(1)], 1),
                    wet=np.stack([[np.nanmean(e[..., k][mask]) for k in range(4)] for mask in (wet, ~wet)]),
                    hour=np.stack([np.nanmean(e[self.valid_hour == h], axis=0, dtype="float64") for h in range(24)]))

    def naive(self, mask, table=None):
        table = table or self.err
        return np.min([table[k][mask].mean(axis=0) for k in NAIVE], axis=0)

    def score(self, key, mask, table=None):
        """Galat rata-rata relatif terhadap pembanding naif terbaik (persen; negatif = lebih baik).

        Tiap variabel x horizon diskalakan dengan galat naif setahun, lalu dibandingkan jumlahnya. Rata-rata rasio
        per irisan tidak dipakai karena meledak saat pembagi hampir nol (misalnya hujan pada bulan kering).
        """
        table = table or self.err
        year = self.naive(np.ones(len(self.issued), bool), table)
        return 100 * (np.mean(table[key][mask].mean(axis=0) / year) / np.mean(self.naive(mask, table) / year) - 1)

    def daily(self, key, mask, ref):
        d = (self.err[key][mask] / ref).mean(axis=(1, 2))
        return pd.Series(d).groupby(self.issued[mask].date).mean().to_numpy()

    def dm(self, a, b, mask):
        ref = self.naive(np.ones(len(self.issued), bool))
        return diebold_mariano(self.daily(a, mask, ref), self.daily(b, mask, ref), h=2)


def model_tables(M):
    everything = np.ones(len(M.issued), bool)
    rows = []
    for k in M.keys:
        e, s = M.err[k].mean(axis=0), M.sq[k].mean(axis=0)
        rows.append(dict(kunci=k, model=label(k), galat_vs_naif=M.score(k, everything),
                         rmse_vs_naif=100 * (np.mean(np.sqrt(s / np.min([M.sq[n].mean(axis=0) for n in NAIVE], axis=0))) - 1),
                         **{f"{t} {g}": e[i, j] for j, t in enumerate(TARGETS) for i, g in enumerate(GROUPS)}, **M.info[k]))
    table = pd.DataFrame(rows).sort_values("galat_vs_naif").reset_index(drop=True)
    pv = {b: [M.dm(k, b, everything) if k != b else (np.nan, 1.0) for k in table["kunci"]] for b in ("linear_S4", "gru_S4")}
    for b, r in pv.items():
        sig = fdr([p for _, p in r])
        table[f"dm_{b}"] = [("lebih baik" if s < 0 else "lebih buruk") if ok else ("-" if k == b else "setara")
                            for (s, _), ok, k in zip(r, sig, table["kunci"])]
    best = table[[f"{t} {g}" for t in TARGETS for g in GROUPS]].min()
    top = table["galat_vs_naif"].min()
    gap = 100 * ((1 + table["galat_vs_naif"] / 100) / (1 + top / 100) - 1)
    wins = {c: table.loc[table[c].idxmin(), "kunci"] for c in best.index
            if table[c].nsmallest(2).iloc[1] / best[c] - 1 >= 0.01}
    table["selisih_dari_terbaik"] = gap
    table["juara_di"] = [", ".join(c for c, w in wins.items() if w == k) for k in table["kunci"]]
    table["lolos"] = (gap <= 2) | (table["juara_di"] != "")
    return table


def tuned_rain(M, work, keys):
    """CSI hujan >= 1 mm/jam bila ambang prediksinya disetel (dipilih di hari ganjil, dinilai di hari genap)."""
    obs, day = M.y[..., 3] >= 1.0, M.issued.dayofyear.to_numpy() % 2 == 1
    masks = {"setahun": ~day} | {s: ~day & (M.season == s) for s in SEASONS}

    def csi(fc, o):
        hit = (fc & o).sum()
        return hit / max((fc | o).sum(), 1), hit / max(o.sum(), 1), 1 - hit / max(fc.sum(), 1)

    rows = []
    for k in keys:
        p = np.load(work / "pred" / f"{M.info[k]['file']}.npy")[..., 3]
        grid = np.arange(0.1, 1.05, 0.05)
        best = grid[np.argmax([csi(p[day] >= q, obs[day])[0] for q in grid])]
        rows.append({"model": label(k), "ambang (mm)": best, "CSI ambang 1 mm": csi(p[~day] >= 1.0, obs[~day])[0],
                     **dict(zip(("CSI disetel", "POD", "FAR"), csi(p[~day] >= best, obs[~day]))),
                     **{f"CSI {s}": csi(p[m] >= best, obs[m])[0] for s, m in masks.items() if s != "setahun"}})
    return pd.DataFrame(rows)


def learning_curve(M, work):
    """Galat vs naif bila hanya sebagian data latih yang dipakai (seed 0, konfigurasi sama)."""
    naive, rows = M.naive(slice(None)), {}
    for f in sorted((work / "pred_frac").glob("*.json")):
        i = json.loads(f.read_text())
        name = f.stem.rsplit("_f", 1)[0]
        full = work / "pred" / f"{name}.npy"
        if not full.exists():
            continue
        row = rows.setdefault(label(f"{i['model']}_{i['variant']}"), {})
        for frac, path in ((i["frac"], f.with_suffix(".npy")), (1.0, full)):
            row[f"{100 * frac:.0f}%"] = 100 * (ratio(grouped(np.abs(np.load(path) - M.y)).mean(axis=0), naive) - 1)
    return pd.DataFrame(rows).T.sort_index(axis=1, key=lambda c: c.str.rstrip("%").astype(int)) if rows else None


def by_group(M, order, column, names):
    return pd.DataFrame({n: {label(k): M.score(k, column == n) for k in order} for n in names})


def rain_table(M, order):
    rows = []
    for name in [*SEASONS, "Setahun"]:
        mask = np.ones(len(M.issued), bool) if name == "Setahun" else M.season == name
        for k in order:
            hit, miss, false = M.rain[k][mask].sum(axis=0)
            rows.append(dict(musim=name, model=label(k), POD=hit / (hit + miss), FAR=false / max(hit + false, 1),
                             CSI=hit / (hit + miss + false)))
    return pd.DataFrame(rows)


# ---------- Pelatihan ulang ----------

def training_cost(run, updates):
    """Juta sampel yang dilewati saat pelatihan; dipakai sebagai ukuran biaya karena waktu bergantung beban komputer."""
    from screen_retrain import RUNS, SAMPLED

    cfg = RUNS[run]
    recent = SAMPLED["recent_max_samples"]
    per_update = {"R0": 0, "R1": SAMPLED["full_max_samples"] * SAMPLED["full_epochs"], "ONLINE": 960, "ENS": 960}
    attempts = 52 // cfg.get("every", 1) if cfg["strategy"] == "R4" else updates     # R4 tetap melatih meski ditolak
    return attempts * per_update.get(cfg["strategy"], 2 * recent) / 1e6


def retrain_tables(work):
    """Ringkasan tiap strategi, dan galat ternormalisasi per minggu (baris = minggu, kolom = strategi)."""
    files = sorted((work / "retrain").glob("*.csv"))
    if not files:
        return None
    d = pd.concat([pd.read_csv(f, parse_dates=["start"]) for f in files], ignore_index=True)
    weeks = d.loc[(d["run"] == "R0") & (d["seed"] == d["seed"].min()), "start"].sort_values().to_numpy()
    d["minggu"] = np.searchsorted(weeks, d["start"].to_numpy(), side="right") - 1
    cols = ["norm_mae", *[f"mae_{t}" for t in TARGET_NAMES]]
    w = d.groupby(["run", "seed", "minggu"]).apply(
        lambda g: pd.Series({c: np.average(g[c], weights=g["n"]) for c in cols}
                            | {"updated": g["updated"].sum(), "trained": g["trained"].sum() if "trained" in g else np.nan}), include_groups=False)
    n_seed = d.groupby("run")["seed"].nunique()
    w = w.groupby(["run", "minggu"]).mean()
    start = pd.DatetimeIndex(weeks)
    base, rows, weekly = w.loc["R0"], [], {}
    for run in w.index.levels[0]:
        g = w.loc[run]
        rel = {c: 100 * (g[c].mean() / base[c].mean() - 1) for c in cols}
        row = dict(strategi=run, seed=n_seed[run], perubahan=rel["norm_mae"],
                   **{t: rel[f"mae_{v}"] for t, v in zip(TARGETS, TARGET_NAMES)}, pembaruan=g["updated"].sum(),
                   biaya=training_cost(run, g["updated"].sum()) if g["trained"].isna().all() else g["trained"].sum() / 1e6)
        for s, months in SEASONS.items():
            m = start.month.isin(months)
            row[s] = 100 * (g["norm_mae"].to_numpy()[m].mean() / base["norm_mae"].to_numpy()[m].mean() - 1)
        row["dm_stat"], row["p"] = (np.nan, 1.0) if run == "R0" else diebold_mariano(
            g["norm_mae"].to_numpy(), base["norm_mae"].to_numpy(), h=2)
        row["minggu_lebih_baik"] = 100 * (g["norm_mae"].to_numpy() < base["norm_mae"].to_numpy()).mean()
        weekly[run] = g["norm_mae"].to_numpy()
        rows.append(row)
    t = pd.DataFrame(rows).sort_values("perubahan").reset_index(drop=True)
    t["signifikan"] = fdr(t["p"])
    t["lolos"] = [bool(r.signifikan and r.perubahan < 0 and not ((t["perubahan"] < r.perubahan) & (t["biaya"] < r.biaya)).any())
                  for r in t.itertuples()]
    return t, pd.DataFrame(weekly, index=start)


# ---------- Grafik ----------

def heatmap(df, title, path, unit="%"):
    fig, ax = plt.subplots(figsize=(1.7 + 1.35 * df.shape[1] + 1.4, 0.36 * len(df) + 1.1))
    lim = np.nanmax(np.abs(df.to_numpy()))
    ax.imshow(-df.to_numpy(), cmap=DIVERGING, norm=TwoSlopeNorm(0, -lim, lim), aspect="auto")
    for i in range(df.shape[0]):
        for j in range(df.shape[1]):
            v = df.iat[i, j]
            ax.text(j, i, f"{v:+.1f}{unit}", ha="center", va="center", fontsize=9,
                    color="white" if abs(v) > 0.8 * lim else INK)
    ax.set_xticks(range(df.shape[1]), df.columns, fontsize=9)
    ax.set_yticks(range(len(df)), df.index)
    ax.xaxis.tick_top()
    ax.set_xticks(np.arange(-0.5, df.shape[1]), minor=True)
    ax.set_yticks(np.arange(-0.5, len(df)), minor=True)
    ax.grid(which="minor", color="white", linewidth=2)
    ax.tick_params(which="both", length=0)
    ax.spines[:].set_visible(False)
    ax.set_title(title, loc="left", fontsize=11, pad=14)
    fig.savefig(path)
    plt.close(fig)


def lines(series, title, ylabel, path, xticks):
    fig, ax = plt.subplots(figsize=(8, 3.8))
    ends = []
    for (name, y), color in zip(series.items(), (BLUE, ORANGE, AQUA, YELLOW)):
        ax.plot(range(len(y)), y, color=color, linewidth=2, label=name)
        ends.append([float(y[-1]), name])
    ax.axhline(0, color=MUTED, linewidth=1)
    ax.set_xticks(*xticks)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_ylabel(ylabel)
    ax.legend(frameon=False, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.1), fontsize=9)
    ax.set_title(title, loc="left", fontsize=11, pad=10)
    fig.savefig(path)
    plt.close(fig)


def cost_scatter(t, path, title="Ketepatan dan biaya tiap strategi (biru = lolos seleksi; makin ke bawah makin baik)",
                 xlabel="Biaya: juta sampel yang dilatih selama setahun (skala log)", xlim=(0.13, 13), xticks=(0.2, 0.5, 1, 2, 5, 10)):
    fig, ax = plt.subplots(figsize=(8, 4.6))
    x = t["biaya"]
    ax.scatter(x, t["perubahan"], s=60, color=[BLUE if ok else "#b9b9b9" for ok in t["lolos"]], edgecolor="white", linewidth=1.5, zorder=3)
    left = list(t.itertuples())
    while left:   # titik yang berimpit diberi satu label gabungan
        r = left.pop(0)
        near = [q for q in left if abs(np.log(q.biaya / r.biaya)) < 0.05 and abs(q.perubahan - r.perubahan) < 0.15]
        left = [q for q in left if q not in near]
        ax.annotate(", ".join(q.strategi for q in [r, *near]), (r.biaya, r.perubahan), textcoords="offset points",
                    xytext=(7, -3), fontsize=8.5, color=INK if any(q.lolos for q in [r, *near]) else MUTED)
    ax.axhline(0, color=MUTED, linewidth=1)
    ax.set_xscale("log")
    ax.set_xlim(*xlim)
    ax.set_xticks(xticks, [f"{v:g}".replace(".", ",") for v in xticks])
    ax.minorticks_off()
    ax.grid(color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Perubahan galat terhadap R0 (%)")
    ax.set_title(title, loc="left", fontsize=11, pad=10)
    fig.savefig(path)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=settings.ROOT / "reports")
    a = ap.parse_args()
    figs = a.out / "figures"
    figs.mkdir(parents=True, exist_ok=True)
    M = Models(a.work)
    table = model_tables(M)
    table.round(4).to_csv(a.out / "seleksi_model.csv", index=False)
    order = table["kunci"].tolist()
    learned = [k for k in order if k not in NAIVE]
    season = by_group(M, order, M.season, SEASONS)
    month = by_group(M, order, M.issued.month.to_numpy(), range(1, 13))
    zone = by_group(M, order, M.zone, sorted(set(M.zone)))

    t = ["# Tabel seleksi metode (data sampel)", "", "Dibuat oleh `scripts/screen_report.py`. Penilaian memakai tahun 2024. "
         "Persentase = galat (MAE) dibanding pembanding naif terbaik pada irisan yang sama, dirata-ratakan atas 4 variabel × "
         "4 kelompok horizon (diskalakan dengan galat naif setahun); negatif berarti lebih baik.", "", "## 1. Peringkat model", "",
         md(table[["model", "galat_vs_naif", "rmse_vs_naif", "selisih_dari_terbaik", "dm_linear_S4", "dm_gru_S4", "juara_di",
                   "lolos", "seeds", "val_loss", "detik"]], ".2f", False), "",
         "Kolom dm: uji Diebold–Mariano harian terhadap regresi linier S4 dan GRU S4, FDR 5%.", "", "## 2. MAE per variabel dan horizon", ""]
    for name in TARGETS:
        t += [f"### {name}", "", md(table.set_index("model")[[f"{name} {g}" for g in GROUPS]], ".3f"), ""]
    t += ["## 3. Per musim", "", md(season, "+.1f"), ""]
    for j, name in enumerate(TARGETS):
        cells = {s: {label(k): 100 * (np.mean(M.err[k][M.season == s].mean(0)[:, j] / M.naive(M.season == s)[:, j]) - 1)
                     for k in learned} for s in SEASONS}
        t += [f"### {name}", "", md(pd.DataFrame(cells), "+.1f"), ""]
    for k in [c for c in ("xgboost_S4", "linear_S4", "gru_S4") if c in order]:
        absolute = {s: dict(zip(TARGETS, M.err[k][M.season == s].mean(axis=(0, 1)))) for s in SEASONS}
        t += [f"### MAE {label(k)} dalam satuan asli", "", md(pd.DataFrame(absolute), ".3f"), ""]
    climate = {s: {"suhu rata-rata (°C)": M.y[M.season == s][..., 0].mean(), "awan rata-rata (%)": M.y[M.season == s][..., 2].mean(),
                   "hujan (mm/hari)": 24 * M.y[M.season == s][..., 3].mean(),
                   "jam dengan hujan ≥ 1 mm (%)": 100 * (M.y[M.season == s][..., 3] >= 1).mean()} for s in SEASONS}
    t += ["### Keadaan cuaca 2024 menurut data", "", md(pd.DataFrame(climate), ".2f"), "",
          "## 4. Per bulan", "", md(month, "+.1f"), "", "## 5. Per wilayah", "", md(zone, "+.1f"), "",
          "## 6. Saat hujan (≥ 1 mm/jam) dan tidak", ""]
    wet = pd.DataFrame({f"{n} — {c}": {label(k): M.wet[k][i, j] for k in order} for j, n in enumerate(TARGETS)
                        for i, c in enumerate(("hujan", "tidak"))})
    t += [md(wet, ".2f"), "", "## 7. Deteksi hujan ≥ 1 mm/jam per musim", ""]
    rain = rain_table(M, [k for k in order if k not in ("persistence_S0", "climatology_S0")])
    for metric in ("CSI", "POD", "FAR"):
        t += [f"### {metric}", "", md(rain.pivot(index="model", columns="musim", values=metric)[[*SEASONS, "Setahun"]], ".3f"), ""]
    t += ["### Bila ambang prediksi disetel", "", "Ambang dipilih di hari ganjil dan dinilai di hari genap (seed 0).", "",
          md(tuned_rain(M, a.work, [k for k in order if k not in ("persistence_S0", "climatology_S0")]), ".3f", False), ""]
    hour = pd.DataFrame({f"{h:02d}": {n: M.hour["linear_S4"][h][j] for j, n in enumerate(TARGETS)} for h in range(0, 24, 3)})
    t += ["## 8. MAE regresi linier S4 menurut jam sasaran (WIB)", "", md(hour, ".2f"), ""]

    if any(k.startswith("sarima") for k in M.err):
        mask = np.isfinite(M.err["sarima_S0"]).all(axis=(1, 2))
        sub = pd.DataFrame({label(k): dict(zip(TARGETS, M.err[k][mask].mean(axis=(0, 1)))) | {"rata-rata vs naif (%)": M.score(k, mask)}
                            for k in [*order, "sarima_S0"]}).T.sort_values("rata-rata vs naif (%)")
        t += ["## 9. SARIMA (4 lokasi, waktu terbit tiap 21 jam)", "", f"{mask.sum()} prakiraan; semua model dinilai pada baris yang sama.",
              "", md(sub, ".2f"), ""]
    curve = learning_curve(M, a.work)
    if curve is not None:
        t += ["## 10. Kurva belajar: galat vs naif menurut bagian data latih", "", md(curve, "+.1f"), ""]
    heatmap(season.loc[[label(k) for k in learned]], "Galat dibanding pembanding naif terbaik, per musim 2024 (biru = lebih baik)", figs / "seleksi_musim.png")
    top = [k for k in ("linear_S4", "gru_S4", "xgboost_S4") if k in order]
    lines({label(k): month.loc[label(k)].to_numpy() for k in top}, "Galat dibanding naif terbaik per bulan, 2024",
          "% (negatif = lebih baik)", figs / "seleksi_bulan.png",
          (range(12), ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]))

    r = retrain_tables(a.work)
    if r:
        res, _ = r
        res.round(4).to_csv(a.out / "seleksi_retrain.csv", index=False)
        t += ["## 11. Strategi pelatihan ulang (GRU S4, mingguan sepanjang 2024)", "",
              "Perubahan galat ternormalisasi terhadap R0 (model tidak pernah dilatih ulang), persen; negatif berarti lebih baik. "
              "Biaya = juta sampel yang dilatih selama setahun.", "",
              md(res[["strategi", "perubahan", *TARGETS, "minggu_lebih_baik", "signifikan", "pembaruan", "biaya", "lolos", "seed"]], ".2f", False),
              "", "### Per musim", "", md(res.set_index("strategi")[[*SEASONS]], "+.2f"), ""]
        files = {m: a.work / "pred_retrain" / f"{m}.npy" for m in ("statis", "semua", "jendela")}
        if all(f.exists() for f in files.values()):
            for m, f in files.items():
                M.err[f"xgb_{m}"] = grouped(np.abs(np.load(f) - M.y))
            masks = {"Setahun": np.ones(len(M.issued), bool)} | {s: M.season == s for s in SEASONS}
            xgb = pd.DataFrame({n: {m: M.score(f"xgb_{m}", k) for m in files} for n, k in masks.items()})
            xgb["p vs statis"] = [np.nan if m == "statis" else M.dm(f"xgb_{m}", "xgb_statis", masks["Setahun"])[1] for m in files]
            t += ["## 12. XGBoost dilatih ulang tiap triwulan (galat vs naif, %)", "", md(xgb, ".3f"), ""]
        heatmap(res.set_index("strategi")[[*SEASONS]], "Perubahan galat terhadap R0 per musim (biru = lebih baik)",
                figs / "seleksi_retrain_musim.png")
        cost_scatter(res[res["strategi"] != "R0"], figs / "seleksi_retrain_biaya.png")
    (a.out / "seleksi_tabel.md").write_text("\n".join(t), encoding="utf-8")
    print(f"laporan: {a.out / 'seleksi_tabel.md'}")


if __name__ == "__main__":
    main()
