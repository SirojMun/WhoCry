"""Siapkan data nyata untuk menjalankan aplikasi web di laptop (masuk folder data/, tidak ikut ke GitHub).

    git fetch origin data-live data-bmkg
    python scripts/local_app_data.py
    cd app && npm run dev

Model dan arsip prediksi diambil dari branch data-live dan data-bmkg, sedangkan data cuaca dan prakiraan BMKG
terbaru dari internet. Butuh sekitar satu menit.
"""

import io
import os
import subprocess
import sys
import tarfile
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))       # tidak perlu memasang paketnya lebih dulu

from whocry import settings
from whocry.data.bmkg import collect, make_session

LIVE, BMKG = settings.DATA_DIR / "live", settings.DATA_DIR / "bmkg"


def unpack(branch, paths, out):
    tar = subprocess.run(["git", "archive", "--format=tar", branch, *paths], cwd=settings.ROOT, check=True, capture_output=True)
    with tarfile.open(fileobj=io.BytesIO(tar.stdout)) as t:
        t.extractall(out, filter="data")


def start(script, *args):
    return subprocess.Popen([sys.executable, settings.ROOT / "scripts" / script, *map(str, args)],
                            env={**os.environ, "PYTHONPATH": str(settings.ROOT / "src"), "PYTHONIOENCODING": "utf-8"})


def main():
    unpack("origin/data-live", ["models/current", "predictions"], LIVE)
    unpack("origin/data-bmkg", ["bmkg"], BMKG)
    accuracy = start("verify_live.py", "--live", LIVE, "--bmkg", BMKG)

    session = make_session()
    session.headers["User-Agent"] = requests.utils.default_user_agent()
    locations = pd.read_csv(settings.LOCATIONS_CSV, dtype={"adm2": str, "adm4_bmkg": str})
    data, failed = collect(locations, session)
    print(f"BMKG: {len(locations) - len(failed)} wilayah terambil, {len(failed)} gagal")
    latest = BMKG / "bmkg" / "latest_laptop.csv.gz"
    if not data.empty:
        data.insert(0, "fetched_at", f"{pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M:%S}")
        data.to_csv(latest, index=False)
    failed_steps = [p.args[1].name for p in (start("predict_live.py", "--out", LIVE, "--bmkg", latest), accuracy) if p.wait()]
    if failed_steps:
        sys.exit(f"gagal: {', '.join(failed_steps)}")


if __name__ == "__main__":
    main()
