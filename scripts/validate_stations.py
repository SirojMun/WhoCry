"""Validasi terhadap pengamatan stasiun cuaca.

Bagian 1 — mutu data: IFS (data latih WhoCry) dan ERA5 dibandingkan dengan stasiun NOAA ISD.
Bagian 2 — mutu prediksi: arsip prediksi realtime WhoCry dan prakiraan BMKG dibandingkan dengan
METAR bandara, pada jam yang persis sama. Arsipnya ada di branch data-live dan data-bmkg:

    git archive origin/data-live predictions | tar -x -C <arsip>
    git archive origin/data-bmkg bmkg | tar -x -C <arsip>
    python scripts/validate_stations.py --archive <arsip>

Tanpa --archive hanya bagian 1 yang dijalankan. Keluaran: reports/validasi_stasiun.md dan
reports/validasi_{data,prediksi}.csv.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from whocry import settings
from whocry.data.openmeteo import fetch_archive, make_session
from whocry.data.stations import STATIONS, fetch_iem, fetch_isd
from whocry.evaluate import diebold_mariano

VARS = {"temperature_2m": "Suhu (°C)", "relative_humidity_2m": "Kelembapan (poin)", "cloud_cover": "Tutupan awan (poin)"}
HEAVY_RAIN_MM = 50          # hujan lebat harian menurut kategori BMKG
MODELS = {"ecmwf_ifs": "IFS", "era5": "ERA5"}
HORIZON_BINS = {"1–6 jam": (1, 6), "7–12 jam": (7, 12), "13–24 jam": (13, 24)}
MAX_BMKG_AGE = pd.Timedelta(hours=12)


def fetch_grid(st, start, end, model, variables=(*VARS, "precipitation")):
    return fetch_archive(make_session(), st.lat, st.lon, start, end, list(variables), model).set_index("time")


# ---------- Bagian 1: mutu data ----------

def score_data(grid, obs):
    """Bias dan MAE tiap variabel, serta deteksi hari hujan lebat, untuk satu stasiun."""
    out = {}
    for v in VARS:
        e = (grid[v] - obs[v]).dropna()
        out |= {f"n_{v}": len(e), f"bias_{v}": e.mean(), f"mae_{v}": e.abs().mean()}
    rain = pd.to_numeric(obs["rain_24h"]).dropna()          # akumulasi 24 jam sampai jam laporan
    heavy = rain[rain >= HEAVY_RAIN_MM]
    est = grid["precipitation"].rolling(24).sum().reindex(heavy.index)
    out |= dict(hujan_lebat=len(heavy), hujan_lebat_terdeteksi=int((est >= HEAVY_RAIN_MM).sum()))
    return out


def validate_data(stations, years):
    start, end = f"{years[0]}-01-01", f"{years[-1]}-12-31"
    jobs = [st for st in stations.itertuples() if st.isd]
    with ThreadPoolExecutor(4) as ex:
        obs = dict(zip([s.nama for s in jobs], ex.map(lambda s: fetch_isd(make_session(), s.isd, years), jobs)))
        keys = [(s, m) for s in jobs for m in MODELS]
        grid = dict(zip([(s.nama, m) for s, m in keys], ex.map(lambda k: fetch_grid(k[0], start, end, k[1]), keys)))
    rows = [dict(stasiun=s.nama, sumber=MODELS[m], **score_data(grid[(s.nama, m)], obs[s.nama])) for s, m in keys]
    return pd.DataFrame(rows), obs, grid


def hourly_bias(grid, obs, v):
    """Bias rata-rata menurut jam (UTC), untuk koreksi sederhana."""
    e = (grid[v] - obs[v]).dropna()
    return e.groupby(e.index.hour).mean()


# ---------- Bagian 2: mutu prediksi ----------

def read_archive(folder, pattern, adm2):
    frames = [pd.read_csv(f, dtype={"adm2": str}) for f in sorted(Path(folder).glob(pattern))
              if not f.name.startswith("latest")]
    df = pd.concat(frames, ignore_index=True)
    return df[df["adm2"].isin(adm2)].copy()


def align_bmkg(pred, bmkg):
    """Pasangkan tiap prediksi dengan prakiraan BMKG terakhir yang sudah terbit saat prediksi dibuat."""
    pred = pred.astype({c: "datetime64[ns]" for c in ("issued_at", "valid_time")})
    bmkg = bmkg.astype({c: "datetime64[ns]" for c in ("fetched_at", "utc_datetime")})
    snaps = bmkg[["adm2", "fetched_at"]].drop_duplicates().sort_values("fetched_at")
    issues = pred[["adm2", "issued_at"]].drop_duplicates().sort_values("issued_at")
    m = pd.merge_asof(issues, snaps, left_on="issued_at", right_on="fetched_at", by="adm2", tolerance=MAX_BMKG_AGE)
    b = bmkg.rename(columns={"utc_datetime": "valid_time", "t": "bmkg_temperature_2m", "hu": "bmkg_relative_humidity_2m"})
    b = b.drop_duplicates(["adm2", "fetched_at", "valid_time"])
    return (pred.merge(m.dropna(), on=["adm2", "issued_at"])
            .merge(b[["adm2", "fetched_at", "valid_time", "bmkg_temperature_2m", "bmkg_relative_humidity_2m"]],
                   on=["adm2", "fetched_at", "valid_time"]))


def daily_dm(a, b, issued):
    """Uji DM pada rerata galat absolut per hari terbit (galat antarjam dalam sehari saling berkorelasi)."""
    d = pd.DataFrame({"a": a.abs(), "b": b.abs()}).groupby(issued.dt.date).mean()
    stat, p = diebold_mariano(d["a"].to_numpy(), d["b"].to_numpy(), h=2)
    return stat, p, len(d)


def validate_forecast(archive, stations, obs_hist, grid_hist):
    st = stations[stations["icao"].notna()]
    pred = read_archive(archive, "predictions/**/*.csv.gz", st["adm2"])
    pred = pred[pred["model"] != "persistence"]
    bmkg = read_archive(archive, "bmkg/**/*.csv.gz", st["adm2"])
    pairs = align_bmkg(pred, bmkg)
    start = (pairs["valid_time"].min() - pd.Timedelta(days=1)).date().isoformat()
    end = pairs["valid_time"].max().date().isoformat()
    locations = pd.read_csv(settings.LOCATIONS_CSV, dtype={"adm2": str})

    rows, tests = [], []
    for s in st.itertuples():
        obs = fetch_iem(make_session(), s.icao, start, end)
        loc = locations[locations["adm2"] == s.adm2].iloc[0]
        ifs = fetch_grid(loc, start, end, settings.OPENMETEO_MODEL, ("temperature_2m", "relative_humidity_2m"))
        d = pairs[pairs["adm2"] == s.adm2]
        for v in obs.columns:
            y = d["valid_time"].map(obs[v])
            cand = {"WhoCry": d[v], "BMKG": d[f"bmkg_{v}"],
                    "Nilai stasiun 24 jam sebelumnya": (d["valid_time"] - pd.Timedelta(days=1)).map(obs[v]),
                    "IFS (target latih WhoCry)": d["valid_time"].map(ifs[v])}
            if s.nama in obs_hist:   # koreksi hanya memakai data sebelum periode prediksi
                bias = hourly_bias(grid_hist[(s.nama, settings.OPENMETEO_MODEL)], obs_hist[s.nama], v)
                cand["WhoCry + koreksi bias"] = d[v] - d["valid_time"].dt.hour.map(bias)
            err = pd.DataFrame({k: c - y for k, c in cand.items()}).dropna()   # semua sumber dinilai pada jam yang sama
            hz, issued = d.loc[err.index, "horizon"], d.loc[err.index, "issued_at"]
            for k in err:
                row = dict(stasiun=s.nama, variabel=v, sumber=k, n=len(err), terbit=issued.nunique(),
                           bias=err[k].mean(), mae=err[k].abs().mean())
                row |= {f"mae {b}": err.loc[hz.between(*r), k].abs().mean() for b, r in HORIZON_BINS.items()}
                rows.append(row)
                if k.startswith("WhoCry"):
                    stat, p, n = daily_dm(err[k], err["BMKG"], issued)
                    tests.append(dict(stasiun=s.nama, variabel=v, A=k, B="BMKG", hari=n, dm_stat=stat, p_value=p))
    return pd.DataFrame(rows), pd.DataFrame(tests), (start, end)


# ---------- Laporan ----------

def md(df, digits=2):
    return df.to_markdown(index=False, floatfmt=f".{digits}f")


def write_report(path, data, years, forecast=None):
    t = ["# Validasi terhadap stasiun cuaca", "",
         "Dibuat oleh `scripts/validate_stations.py`. Bias = sumber − stasiun.", "",
         f"## 1. Mutu data ({years[0]}–{years[-1]})", "",
         "IFS adalah data latih WhoCry. Nilai grid diambil pada koordinat stasiun."]
    for v, label in VARS.items():
        cols = {f"n_{v}": "n", f"bias_{v}": "bias", f"mae_{v}": "MAE"}
        t += ["", f"### {label}", "", md(data[["stasiun", "sumber", *cols]].rename(columns=cols))]
    t += ["", f"### Hari hujan lebat (≥ {HEAVY_RAIN_MM} mm / 24 jam)", "",
          md(data[["stasiun", "sumber", "hujan_lebat", "hujan_lebat_terdeteksi"]]
             .rename(columns={"hujan_lebat": "tercatat stasiun", "hujan_lebat_terdeteksi": "tertangkap sumber"}))]
    if forecast:
        res, tests, (start, end) = forecast
        t += ["", f"## 2. Mutu prediksi ({start} s.d. {end})", "",
              "Prediksi realtime WhoCry dan prakiraan BMKG terakhir yang sudah terbit, dinilai pada jam yang sama."]
        for (s, v), g in res.groupby(["stasiun", "variabel"], sort=False):
            t += ["", f"### {s} — {VARS[v]}", "",
                  f"{g['n'].iloc[0]} pasangan dari {g['terbit'].iloc[0]} waktu terbit.", "",
                  md(g.drop(columns=["stasiun", "variabel", "n", "terbit"]).rename(columns={"mae": "MAE"}))]
        t += ["", "### Uji Diebold–Mariano terhadap BMKG", "",
              "Statistik negatif berarti A lebih akurat. Galat dirata-ratakan per hari terbit.", "", md(tests, 3)]
    t += ["", "## Batasan", "",
          "- Stasiun adalah satu titik, sedangkan grid IFS mewakili luasan sekitar 9 km. Sebagian selisih berasal dari sini.",
          "- Semua stasiun berada di dataran rendah dekat pantai. Hasil ini tidak mewakili wilayah pegunungan.",
          "- ERA5 ikut mengasimilasi laporan stasiun, sehingga perbandingannya tidak sepenuhnya independen.",
          "- Suhu METAR dibulatkan ke 1 °C.",
          "- Masukan suhu WhoCry sampai 15 Desember 2026 belum dikoreksi Open-Meteo ke ketinggian wilayah, sedangkan IFS di sini sudah. Di Kota Semarang",
          "  bedanya 0,2 °C (WhoCry lebih dingin), di Kulon Progo tidak ada.",
          "- Tutupan awan stasiun adalah taksiran pengamat dalam okta (kelipatan 12,5 poin).", "",
          "Sumber: NOAA ISD, Iowa Environmental Mesonet, Open-Meteo (CC-BY 4.0), BMKG.", ""]
    path.write_text("\n".join(t), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", type=int, nargs="+", default=[2023, 2024], help="tahun untuk bagian 1 (berurutan)")
    ap.add_argument("--archive", type=Path, default=None, help="folder berisi predictions/ dan bmkg/")
    ap.add_argument("--out", type=Path, default=settings.ROOT / "reports")
    a = ap.parse_args()
    data, obs, grid = validate_data(STATIONS, a.years)
    data.round(3).to_csv(a.out / "validasi_data.csv", index=False)
    forecast = None
    if a.archive:
        forecast = validate_forecast(a.archive, STATIONS, obs, grid)
        forecast[0].round(3).to_csv(a.out / "validasi_prediksi.csv", index=False)
    write_report(a.out / "validasi_stasiun.md", data, a.years, forecast)
    print(f"laporan: {a.out / 'validasi_stasiun.md'}")


if __name__ == "__main__":
    main()
