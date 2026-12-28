"""Akurasi prediksi live 7 dan 30 hari terakhir, untuk halaman Akurasi di aplikasi web.

    python scripts/verify_live.py --live <folder data-live> --bmkg <folder data-bmkg>

- Yang dinilai sama dengan yang ditampilkan aplikasi: rata-rata prediksi model dan prakiraan ECMWF terbaru yang
  sudah ada saat prediksi terbit. Prakiraan lama diunduh sekali, lalu disimpan di <live>/ecmwf.
- Semua wilayah: dibandingkan dengan data ECMWF akhir (Open-Meteo) dan dengan tebakan "sama seperti kemarin".
  Data ECMWF adalah keluaran model, bukan alat ukur.
- Kecocokan peluang hujan diambil dari pemeriksaan di dua bandara (scripts/fit_rain_chance_station.py).
- WhoCry lawan BMKG: hanya terhadap METAR di dua bandara. Menilai BMKG dengan data ECMWF tidak adil, karena
  WhoCry memang dilatih meniru data itu.

Keluaran di <live>/app: akurasi.json dan akurasi/<kode>.json (prediksi sehari lalu dan kenyataannya).
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from validate_stations import align_bmkg
from whocry import settings
from whocry.data.openmeteo import SINGLE_RUNS_URL, _get, fetch_archive, make_session
from whocry.data.stations import STATIONS, fetch_iem
from whocry.realtime.app_data import (HOUR, RAIN_EVENT_MM, _iso, _num, blend, load_calibration, rain_chance,
                                      window_totals, write)

PERIODS = (7, 30)                                   # hari
SETTLED = 18 * HOUR                                 # nilai ECMWF jam-jam terakhir masih bisa berubah
DELAY_H, EVERY_H = 7, 6                             # prakiraan ECMWF tersedia sekitar 6,5 jam setelah dimulai, dan dimulai tiap 6 jam
SHORT = {"temperature_2m": "t", "relative_humidity_2m": "rh", "cloud_cover": "cc"}
AIRPORTS = {"WAHS": "Bandara Ahmad Yani, Semarang", "WAHI": "Bandara YIA, Kulon Progo"}


def read_days(folder, start, end):
    """Berkas arsip <folder>/YYYY/MM/DD/*.csv.gz untuk rentang tanggal; tabel kosong bila tidak ada."""
    files = [f for day in pd.date_range(start.normalize(), end.normalize()) for f in sorted((folder / f"{day:%Y/%m/%d}").glob("*.csv.gz"))]
    return pd.concat([pd.read_csv(f, dtype={"adm2": str}) for f in files], ignore_index=True) if files else pd.DataFrame()


def fetch_truth(locations, start, end):
    def one(loc):
        return fetch_archive(make_session(), loc.lat, loc.lon, f"{start:%Y-%m-%d}", f"{end:%Y-%m-%d}", settings.TARGETS,
                             settings.OPENMETEO_MODEL).assign(adm2=loc.adm2)
    with ThreadPoolExecutor(4) as ex:
        return pd.concat(ex.map(one, locations.itertuples()), ignore_index=True)


def newest_run(issued):
    """Jam mulai prakiraan ECMWF terbaru yang sudah tersedia saat prediksi terbit."""
    return (issued - DELAY_H * HOUR).dt.floor(f"{EVERY_H}h")


def choose_runs(missing, now, limit):
    """Prakiraan yang diunduh bila kuotanya terbatas: seminggu terakhir dulu, sisanya diambil merata."""
    missing = sorted(missing, reverse=True)
    recent = [r for r in missing if r >= now - pd.Timedelta(days=min(PERIODS))][:limit]
    older, room = missing[len(recent):], limit - len(recent)
    return recent + (older[::-(-len(older) // room)] if room and older else [])


def fetch_runs(locations, runs, folder, now, limit):
    """{jam mulai: tabel adm2, time, variabel sasaran}, dari simpanan ditambah paling banyak `limit` unduhan baru."""
    folder.mkdir(parents=True, exist_ok=True)
    path, session = (lambda r: folder / f"{r:%Y%m%d%H}.csv.gz"), make_session()
    for r in choose_runs([r for r in runs if not path(r).exists()], now, limit):
        payload = _get(session, SINGLE_RUNS_URL, dict(
            latitude=",".join(map(str, locations["lat"])), longitude=",".join(map(str, locations["lon"])), hourly=",".join(settings.TARGETS),
            models=settings.OPENMETEO_MODEL, run=f"{r:%Y-%m-%dT%H:%M}", forecast_hours=DELAY_H + EVERY_H + 24))      # cukup sampai 24 jam sesudah terbit yang paling akhir
        pd.concat([pd.DataFrame(d["hourly"]).assign(adm2=a) for a, d in zip(locations["adm2"], payload)]).to_csv(path(r), index=False)
    return {r: pd.read_csv(path(r), dtype={"adm2": str}, parse_dates=["time"]) for r in runs if path(r).exists()}


def as_shown(pred, runs):
    """Prediksi model -> prediksi yang ditampilkan aplikasi; yang prakiraan ECMWF-nya tidak ada dibuang."""
    parts = [blend(g, runs[r]) for r, g in pred.groupby(newest_run(pred["issued_at"])) if r in runs]
    return pd.concat(parts, ignore_index=True) if parts else pred.iloc[:0]


def add_truth(pred, truth):
    """Tambahkan nilai nyata dan nilai pada jam yang sama sehari sebelumnya ke tiap baris prediksi."""
    out = pred
    for suffix, shift in (("_nyata", 0), ("_kemarin", 24)):
        t = truth.assign(valid_time=truth["time"] + shift * HOUR).drop(columns="time")
        out = out.merge(t.rename(columns={v: v + suffix for v in settings.TARGETS}), on=["adm2", "valid_time"], how="left")
    return out


def errors(df):
    """Galat rata-rata [WhoCry, sama seperti kemarin] tiap variabel, pada baris yang lengkap."""
    d = df.dropna(subset=[v + s for v in SHORT for s in ("_nyata", "_kemarin")])
    if d.empty:
        return None
    return {k: [_num((d[c] - d[v + "_nyata"]).abs().mean(), 2) for c in (v, v + "_kemarin")] for v, k in SHORT.items()}


def rain_table(df, calib):
    """Prediksi hujan -> (kunci terbit, peluang [n, 4], hujan nyata [n, 4]) untuk jendela yang lengkap."""
    p = df.pivot(index=["adm2", "issued_at"], columns="horizon", values="precipitation")
    y = df.pivot(index=["adm2", "issued_at"], columns="horizon", values="precipitation_nyata")
    ok = (p.notna().all(axis=1) & y.notna().all(axis=1)).to_numpy()
    return p.index[ok], rain_chance(p.to_numpy()[ok], calib), window_totals(y.to_numpy()[ok]) >= RAIN_EVENT_MM


def yesterday(df, calib):
    """Per wilayah: prediksi terakhir yang seluruh 24 jamnya sudah lewat, bersama kenyataannya."""
    keys, chance, event = rain_table(df, calib)
    out = {}
    for code, g in pd.DataFrame(dict(issued=keys.get_level_values(1), i=range(len(keys)))).groupby(keys.get_level_values(0)):
        row = g.sort_values("issued").iloc[-1]
        d = df[(df["adm2"] == code) & (df["issued_at"] == row["issued"])].sort_values("horizon")
        out[code] = dict(versi=1, terbit=_iso(row["issued"]), hujan=chance[row["i"]].tolist(), hujan_nyata=event[row["i"]].tolist(),
                         **{k: dict(prediksi=[_num(x, 1) for x in d[v]], nyata=[_num(x, 1) for x in d[v + "_nyata"]])
                            for v, k in SHORT.items() if k != "cc"})
    return out


def station_errors(pred, bmkg, obs):
    """Galat rata-rata [WhoCry, BMKG] terhadap alat ukur bandara, pada jam yang sama."""
    out = []
    st = STATIONS[STATIONS["icao"].isin(obs)]
    if bmkg.empty or pred.empty:
        return out
    pairs = align_bmkg(pred[pred["adm2"].isin(st["adm2"])], bmkg[bmkg["adm2"].isin(st["adm2"])])
    for s in st.itertuples():
        d, row = pairs[pairs["adm2"] == s.adm2], {}
        for v in ("temperature_2m", "relative_humidity_2m"):
            y = d["valid_time"].map(obs[s.icao][v])
            e = pd.DataFrame({"w": d[v] - y, "b": d[f"bmkg_{v}"] - y}).abs().dropna()
            if len(e):
                row |= {SHORT[v]: [_num(e["w"].mean(), 2), _num(e["b"].mean(), 2)], "n": len(e),
                        "dari": _iso(d["valid_time"].min()), "sampai": _iso(d["valid_time"].max())}
        if row:
            out.append(dict(nama=AIRPORTS[s.icao], kode=s.adm2, **row))
    return out


def build(pred, truth, calib, now, stations=()):
    pred = pred[pred["model"] != "persistence"].astype({c: "datetime64[ns]" for c in ("issued_at", "valid_time")})
    df = add_truth(pred, truth[truth["time"] <= now - SETTLED])
    recent = {d: df[df["issued_at"] >= now - pd.Timedelta(days=d)] for d in PERIODS}
    files = {f"akurasi/{code}.json": x for code, x in yesterday(recent[max(PERIODS)], calib).items()}
    files["akurasi.json"] = dict(
        versi=1, dihitung=_iso(now), terbit={str(d): int(r["issued_at"].nunique()) for d, r in recent.items()},
        semua={str(d): errors(r) for d, r in recent.items()},
        wilayah={code: {str(d): errors(r[r["adm2"] == code]) for d, r in recent.items()} for code in sorted(df["adm2"].unique())},
        hujan=calib.get("uji_bandara", []), stasiun=list(stations))
    return files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", type=Path, required=True)
    ap.add_argument("--bmkg", type=Path, default=None, help="folder branch data-bmkg; tanpa ini bagian bandara dikosongkan")
    ap.add_argument("--max-runs", type=int, default=40, help="prakiraan ECMWF baru per kali jalan; satu prakiraan memakai 40 dari 10.000 permintaan gratis per hari")
    ap.add_argument("--now", type=pd.Timestamp, default=None, help="waktu acuan UTC (bawaan: sekarang)")
    a = ap.parse_args()
    now = a.now or pd.Timestamp.now(tz="UTC").tz_localize(None).floor("h")
    start = now - pd.Timedelta(days=max(PERIODS))
    locations = pd.read_csv(settings.LOCATIONS_CSV, dtype={"adm2": str})
    pred = read_days(a.live / "predictions", start, now)
    if pred.empty:
        raise SystemExit("arsip prediksi kosong")
    pred = pred[pred["model"] != "persistence"].astype({c: "datetime64[ns]" for c in ("issued_at", "valid_time")})
    pred = pred[pred["issued_at"] < now - SETTLED]                     # yang lebih baru belum punya satu jam pun untuk dinilai
    runs = fetch_runs(locations, sorted(newest_run(pred["issued_at"]).unique()), a.live / "ecmwf", now, a.max_runs)
    issues, pred = pred["issued_at"].nunique(), as_shown(pred, runs)
    print(f"{pred['issued_at'].nunique()} dari {issues} waktu terbit bisa dinilai, dengan {len(runs)} prakiraan ECMWF")
    truth = fetch_truth(locations, start - pd.Timedelta(days=1), now)
    stations = []
    bmkg = read_days(a.bmkg / "bmkg", start, now) if a.bmkg else pd.DataFrame()
    if not bmkg.empty:
        obs = {icao: fetch_iem(make_session(), icao, f"{start:%Y-%m-%d}", f"{now:%Y-%m-%d}") for icao in AIRPORTS}   # berurutan: IEM membatasi laju
        stations = station_errors(pred, bmkg, obs)
    files = build(pred, truth, load_calibration(), now, stations)
    write(a.live / "app", files)
    x = files["akurasi.json"]
    print(f"{x['terbit']} waktu terbit | {x['semua']} | hujan {x['hujan']} | bandara {x['stasiun']}")


if __name__ == "__main__":
    main()
