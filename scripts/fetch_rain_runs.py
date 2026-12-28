"""Prakiraan hujan ECMWF 2024 untuk Kota Semarang, bahan kalibrasi peluang hujan di aplikasi (scripts/fit_rain_chance_station.py).

    python scripts/fetch_rain_runs.py

Satu prakiraan tiap 36 jam, bergantian pukul 00 dan 12 UTC. Butuh sekitar 200 dari 10.000 permintaan gratis per hari. Arsip Open-Meteo baru
dimulai pertengahan Maret 2024, dan yang sebelum November 2024 adalah hitungan ulang dengan IFS versi 49r1, bukan prakiraan aslinya.
"""

import json
import time

import numpy as np
import pandas as pd
import requests

from whocry import settings
from whocry.data.openmeteo import SINGLE_RUNS_URL, _get, make_session

RUNS = pd.date_range("2024-03-14", "2024-12-29", freq="36h")
OUT = settings.ROOT / "outputs" / "lanjutan" / "hujan_2024_semarang.json"


def main():
    place, session = pd.read_csv(settings.LOCATIONS_CSV, dtype={"adm2": str}).set_index("adm2").loc["33.74"], make_session()
    got = json.loads(OUT.read_text()) if OUT.exists() else {}      # prakiraan yang sudah ada dilewati; null = tidak ada di arsip
    for i, run in enumerate(f"{r:%Y-%m-%dT%H:%M}" for r in RUNS):
        if run in got:
            continue
        try:
            d = _get(session, SINGLE_RUNS_URL, dict(latitude=place["lat"], longitude=place["lon"], hourly="precipitation", models=settings.OPENMETEO_MODEL, run=run, forecast_days=2))["hourly"]
            assert d["time"][0] == run and len(d["time"]) == 48
            got[run] = d["precipitation"]
        except requests.HTTPError as e:
            if e.response.status_code != 400:
                raise
            got[run] = None
        OUT.write_text(json.dumps(got))
        time.sleep(0.3)
        if i % 20 == 0:
            print(time.strftime("%H.%M.%S"), i, "dari", len(RUNS), flush=True)
    print(len(got), "prakiraan; tidak tersedia:", [r for r, v in got.items() if v is None], flush=True)


if __name__ == "__main__":
    main()
