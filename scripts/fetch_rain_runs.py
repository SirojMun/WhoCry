"""Prakiraan hujan ECMWF 2024 untuk Kota Semarang, bahan kalibrasi peluang hujan di aplikasi (scripts/fit_rain_chance_station.py).

    python scripts/fetch_rain_runs.py

Satu prakiraan tiap 36 jam, bergantian pukul 00 dan 12 UTC. Butuh sekitar 200 dari 10.000 permintaan gratis per hari. Arsip Open-Meteo baru
dimulai pertengahan Maret 2024, dan yang sebelum November 2024 adalah hitungan ulang dengan IFS versi 49r1, bukan prakiraan aslinya.
"""

import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from compare_ecmwf import SINGLE_RUNS_URL
from whocry import settings
from whocry.data.openmeteo import _get, make_session

RUNS = pd.date_range("2024-03-14", "2024-12-29", freq="36h")
OUT = settings.ROOT / "outputs" / "lanjutan" / "hujan_2024_semarang.npz"


def main():
    place = pd.read_csv(settings.LOCATIONS_CSV, dtype={"adm2": str}).set_index("adm2").loc["33.74"]

    def one(run):
        t0 = time.time()
        d = _get(make_session(), SINGLE_RUNS_URL, dict(latitude=place["lat"], longitude=place["lon"], hourly="precipitation", models=settings.OPENMETEO_MODEL,
                                                       run=f"{run:%Y-%m-%dT%H:%M}", forecast_days=2))["hourly"]
        assert d["time"][0] == f"{run:%Y-%m-%dT%H:%M}" and len(d["time"]) == 48
        time.sleep(max(0, 0.8 - (time.time() - t0)))              # paling banyak 5 permintaan per detik, di bawah batas 600 per menit
        return d["precipitation"]

    with ThreadPoolExecutor(4) as ex:
        mm = np.array(list(ex.map(one, RUNS)), "float32")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT, run=RUNS.to_numpy(), mm=mm)
    print(len(RUNS), "prakiraan; kosong:", int(np.isnan(mm[:, 1:]).sum()), "->", OUT)


if __name__ == "__main__":
    main()
