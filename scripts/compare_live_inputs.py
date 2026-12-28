"""Dampak masukan realtime yang belum final terhadap prediksi WhoCry.

Saat prediksi dibuat, nilai jam-jam terakhir dari Open-Meteo masih berasal dari run ECMWF lama; beberapa jam
kemudian ditimpa run yang lebih baru. Data latih dan data uji hanya memuat nilai final. Skrip ini menjalankan
ulang model yang aktif saat itu dengan masukan final, lalu membandingkannya dengan prediksi yang terarsip:

    git archive origin/data-live predictions observations models | tar -x -C <arsip>
    python scripts/compare_live_inputs.py --archive <arsip>

Sejak 16 Desember 2026 Open-Meteo mengoreksi suhu dan titik embun ECMWF IFS ke ketinggian lokasi, sampai 0,6 °C; besarnya tetap
per wilayah (config/koreksi_suhu.csv). Untuk prediksi sebelum tanggal itu koreksinya dibatalkan dari data final, supaya selisihnya
murni dari masukan.

Keluaran: reports/masukan_realtime.md dan reports/masukan_realtime.csv.
"""

import argparse
from pathlib import Path

import pandas as pd

from whocry import settings
from whocry.data.openmeteo import ARCHIVE_URL, _get, make_session
from whocry.evaluate import diebold_mariano
from whocry.realtime.predict import FETCH_VARS, forecast, load_artifact

TARGETS = {"temperature_2m": "Suhu (°C)", "relative_humidity_2m": "Kelembapan (poin)",
           "cloud_cover": "Tutupan awan (poin)", "precipitation": "Curah hujan (mm/jam)"}
HORIZON_BINS = {"1 jam": (1, 1), "2–6 jam": (2, 6), "7–12 jam": (7, 12), "13–24 jam": (13, 24)}
DAY = pd.Timedelta(days=1)
ELEVATION_FROM = pd.Timestamp("2026-12-16")


def read_archive(folder, name, times):
    files = sorted(f for f in (Path(folder) / name).glob("**/*.csv.gz") if not f.name.startswith("latest"))
    df = pd.concat([pd.read_csv(f, dtype={"adm2": str}) for f in files], ignore_index=True)
    for c in times:
        df[c] = pd.to_datetime(df[c], format="ISO8601")
    return df


def fetch_final(locations, start, end):
    """Data final (arsip) semua lokasi dalam satu request."""
    payload = _get(make_session(), ARCHIVE_URL, dict(
        latitude=",".join(map(str, locations["lat"])), longitude=",".join(map(str, locations["lon"])),
        hourly=",".join(FETCH_VARS), models=settings.OPENMETEO_MODEL, timezone="GMT",
        start_date=start, end_date=end))
    frames = []
    for adm2, d in zip(locations["adm2"], payload):
        h = pd.DataFrame(d["hourly"])
        h["time"] = pd.to_datetime(h["time"])
        h.insert(0, "adm2", adm2)
        frames.append(h)
    return pd.concat(frames, ignore_index=True).dropna()


def uncorrected(final):
    """Data final tanpa koreksi ketinggian, seperti yang diterima sebelum ELEVATION_FROM."""
    shift = final["adm2"].map(pd.read_csv(settings.ROOT / "config" / "koreksi_suhu.csv", dtype={"adm2": str}).set_index("adm2")["koreksi_c"])
    return final.assign(**{v: final[v] - shift for v in ("temperature_2m", "dew_point_2m")})


def model_periods(models):
    """(folder model, mulai, selesai). archive/<tanggal> = model yang dipakai sampai diganti pada tanggal itu.

    Hari pergantian dilewati karena memuat prediksi dari dua model.
    """
    days = sorted(p.name for p in (models / "archive").iterdir() if p.is_dir())
    folders = [models / "archive" / d for d in days] + [models / "current"]
    swaps = [pd.Timestamp(d) for d in days]
    return list(zip(folders, [pd.Timestamp.min, *[s + DAY for s in swaps]], [*swaps, pd.Timestamp.max]))


def rerun(pred, final, models, locations):
    """Prediksi ulang dengan masukan final untuk setiap waktu terbit yang terarsip."""
    by_time = dict(tuple(final.groupby("time")))
    out = []
    for folder, start, stop in model_periods(models):
        issued = pred.loc[(pred["issued_at"] >= start) & (pred["issued_at"] < stop), "issued_at"].unique()
        artifact = load_artifact(folder, locations) if len(issued) else None
        for t in sorted(map(pd.Timestamp, issued)):
            hours = pd.date_range(end=t, periods=settings.INPUT_HOURS, freq="h")
            if all(h in by_time for h in hours):
                out.append(forecast(pd.concat([by_time[h] for h in hours]), locations, artifact))
    return pd.concat(out, ignore_index=True)


def pair(pred, again, final):
    """Prediksi live, prediksi ulang, dan kenyataan pada baris yang sama."""
    keys = ["issued_at", "adm2", "horizon", "valid_time"]
    truth = final.rename(columns={"time": "valid_time"})[["adm2", "valid_time", *TARGETS]]
    return (pred[keys + list(TARGETS)].merge(again[keys + list(TARGETS)], on=keys, suffixes=("_live", "_final"))
            .merge(truth, on=["adm2", "valid_time"]))


def score(m):
    rows = []
    for v in TARGETS:
        live, fin = ((m[f"{v}_{k}"] - m[v]).abs() for k in ("live", "final"))
        for b, r in HORIZON_BINS.items():
            s = m["horizon"].between(*r)
            daily = pd.DataFrame({"l": live[s], "f": fin[s]}).groupby(m.loc[s, "issued_at"].dt.date).mean()
            rows.append(dict(variabel=v, horizon=b, mae_live=live[s].mean(), mae_final=fin[s].mean(),
                             selisih_pct=100 * (live[s].mean() / fin[s].mean() - 1), hari=len(daily),
                             p_value=diebold_mariano(daily["l"].to_numpy(), daily["f"].to_numpy(), h=2)[1]))
    return pd.DataFrame(rows), m["issued_at"].nunique()


def input_gap(m):
    """Nilai jam terbit yang dipakai saat prediksi dibuat, dikurangi nilai finalnya."""
    e = pd.DataFrame({v: m[v] - m[f"{v}_final"] for v in TARGETS})
    return pd.DataFrame({"variabel": TARGETS.values(), "n": len(e), "bias": e.mean().values, "MAE": e.abs().mean().values})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", type=Path, required=True, help="folder berisi predictions/, observations/, models/")
    ap.add_argument("--out", type=Path, default=settings.ROOT / "reports")
    a = ap.parse_args()
    locations = pd.read_csv(settings.LOCATIONS_CSV, dtype={"adm2": str, "adm4_bmkg": str})
    pred = read_archive(a.archive, "predictions", ["issued_at", "valid_time"])
    pred = pred[pred["model"] != "persistence"].drop_duplicates(["issued_at", "adm2", "horizon"])
    # Dua hari terakhir dilewati karena arsipnya sendiri belum tentu final.
    stop = min(pred["valid_time"].max(), pd.Timestamp.now(tz="UTC").tz_localize(None) - 2 * DAY).normalize()
    everything = fetch_final(locations, str((pred["issued_at"].min() - 2 * DAY).date()), str((stop - DAY).date()))
    pred = pred[pred["valid_time"] < stop]
    obs = read_archive(a.archive, "observations", ["time"]).drop_duplicates(["adm2", "time"])
    pairs, gaps = [], []
    for corrected, p in pred.groupby(pred["issued_at"] >= ELEVATION_FROM):
        final = everything if corrected else uncorrected(everything)
        pairs.append(pair(p, rerun(p, final, a.archive / "models", locations), final))
        gaps.append(obs[(obs["time"] >= ELEVATION_FROM) == corrected].merge(final, on=["adm2", "time"], suffixes=("", "_final")))
    res, n = score(pd.concat(pairs, ignore_index=True))
    gap = input_gap(pd.concat(gaps, ignore_index=True))
    res.round(4).to_csv(a.out / "masukan_realtime.csv", index=False)

    t = ["# Dampak masukan realtime yang belum final", "",
         f"Dibuat oleh `scripts/compare_live_inputs.py` dari {n} waktu terbit "
         f"({pred['issued_at'].min():%Y-%m-%d} s.d. {pred['issued_at'].max():%Y-%m-%d}), {len(locations)} lokasi.", "",
         "Model, waktu, dan targetnya sama; yang berbeda hanya masukannya. *Live* = prediksi yang terarsip, "
         "*final* = dijalankan ulang dengan data yang sudah final.", "",
         "Sejak 16 Desember 2026 Open-Meteo mengoreksi suhu ke ketinggian lokasi (`config/koreksi_suhu.csv`). Untuk prediksi sebelum "
         "tanggal itu koreksinya dibatalkan dari data final, sehingga tidak ikut terhitung sebagai selisih masukan.", "",
         "## Selisih masukan pada jam terbit (live − final)", "", gap.to_markdown(index=False, floatfmt=".2f"), "",
         "## MAE prediksi terhadap IFS final", ""]
    for v, g in res.groupby("variabel", sort=False):
        t += [f"### {TARGETS[v]}", "", g.drop(columns="variabel").to_markdown(
            index=False, floatfmt=("", ".3f", ".3f", "+.1f", ".0f", ".3f")), ""]
    t += ["p_value dari uji Diebold–Mariano pada rerata galat per hari terbit.", "",
          "Masukan final baru tersedia beberapa jam setelah prediksi dibuat, jadi kolom *final* bukan target yang bisa "
          "dicapai saat operasi. Kolom itu setara dengan cara model dinilai pada data uji.", "",
          "Sumber: Open-Meteo (CC-BY 4.0).", ""]
    (a.out / "masukan_realtime.md").write_text("\n".join(t), encoding="utf-8")
    print(f"laporan: {a.out / 'masukan_realtime.md'}")


if __name__ == "__main__":
    main()
