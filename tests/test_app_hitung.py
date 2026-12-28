"""Aplikasi HP menghitung sendiri dalam JavaScript; hasilnya harus sama dengan jalur Python yang dipakai penelitian."""

import json
import shutil
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest
import torch

from whocry import settings
from whocry.data.bmkg import parse_forecast
from whocry.features.build import TARGET_NAMES, Scaler
from whocry.models.nets import build_model
from whocry.realtime import app_data
from whocry.realtime.predict import FETCH_VARS, forecast

sys.path.insert(0, str(settings.ROOT / "scripts"))
from export_app_model import export

LOC = pd.read_csv(settings.LOCATIONS_CSV, dtype={"adm2": str, "adm4_bmkg": str})
DESC = ["Cerah", "Berawan", "Hujan Ringan", "Hujan Sedang", "Hujan Lebat", "Hujan Petir", "Udara Kabur"]


def weather(rng, issued):
    """Cuaca acak yang masuk akal untuk 40 lokasi, berbentuk balasan Open-Meteo."""
    unix = [int(t.timestamp()) for t in pd.date_range(end=issued, periods=24, freq="h", tz="UTC")]
    span = dict(temperature_2m=(14, 36), dew_point_2m=(10, 27), pressure_msl=(1004, 1014), surface_pressure=(880, 1013), wind_speed_10m=(0, 40),
                wind_direction_10m=(0, 360), wind_gusts_10m=(0, 60), shortwave_radiation=(0, 900))
    out = []
    for _ in range(len(LOC)):
        h = {v: np.round(rng.uniform(*span.get(v, (0, 100)), 24), 1).tolist() for v in FETCH_VARS if v != "precipitation"}
        h["precipitation"] = np.round(rng.exponential(1.5, 24) * (rng.random(24) < 0.3), 1).tolist()
        out.append(dict(hourly=dict(time=unix, **h)))
    out[3]["hourly"]["cloud_cover"][5:8] = [None] * 3          # celah pendek harus diisi dengan cara yang sama
    return out


def bmkg_reply(rng, issued):
    slots = [dict(utc_datetime=f"{issued.floor('3h') + pd.Timedelta(hours=3 * k):%Y-%m-%d %H:%M:%S}", analysis_date=f"{issued:%Y-%m-%dT%H:%M:%S}", t=int(rng.integers(15, 36)),
                  hu=int(rng.integers(40, 100)), tcc=int(rng.integers(0, 101)), weather_desc=str(rng.choice(DESC))) for k in range(16)]
    return dict(data=[dict(cuaca=[slots[:5], slots[5:13], slots[13:]])])


def compare(a, b, path=""):
    if isinstance(a, dict):
        assert a.keys() == b.keys(), path
        for k in a:
            compare(a[k], b[k], f"{path}/{k}")
    elif isinstance(a, list):
        assert len(a) == len(b), path
        for i, (x, y) in enumerate(zip(a, b)):
            compare(x, y, f"{path}/{i}")
    else:
        assert a == b, f"{path}: Python {a!r}, aplikasi {b!r}"


@pytest.mark.skipif(not shutil.which("node"), reason="Node.js tidak terpasang")
@pytest.mark.parametrize("seed,issued", [(0, "2026-12-25 06:00"), (1, "2027-01-01 17:00"), (2, "2026-07-14 22:00")])
def test_app_matches_python(tmp_path, seed, issued):
    rng, issued = np.random.default_rng(seed), pd.Timestamp(issued)
    torch.manual_seed(seed)
    n, f = len(LOC), 39
    artifact = dict(model=build_model("gru", 24, f, 24, 4, hidden=16).eval(), variant="S4", name="gru_S4",
                    x_scaler=Scaler(np.r_[26, 80, 60, 0.3, 22, 40, 40, 40, 1009, 960, 8, 20, 200, 0, 0].astype("float32"), np.r_[4, 15, 30, 0.5, 3, 30, 30, 30, 2, 40, 5, 10, 250, 6, 6].astype("float32")),
                    s_scaler=Scaler(np.r_[-7.3, 110.2, 150, 40, 40].astype("float32"), np.r_[0.4, 0.8, 200, 25, 25].astype("float32")))
    reply, calib = weather(rng, issued), app_data.load_calibration()
    hourly = pd.concat([pd.DataFrame(r["hourly"]).assign(adm2=a, time=lambda d: pd.to_datetime(d["time"], unit="s")) for a, r in zip(LOC["adm2"], reply)], ignore_index=True)
    hourly[FETCH_VARS] = hourly[FETCH_VARS].astype("float64")
    pred = forecast(hourly, LOC, artifact)
    # prediksi model kecil yang acak hampir seragam; kalimatnya diuji dengan cuaca yang lebih beragam
    varied = pred.copy()
    level = rng.uniform(16, 33, n).repeat(24)
    varied["temperature_2m"] = np.round(level + rng.uniform(-3, 3, len(pred)), 2)
    varied["relative_humidity_2m"], varied["cloud_cover"] = np.round(rng.uniform(45, 100, len(pred)), 2), np.round(rng.uniform(0, 100, len(pred)), 2)
    varied["precipitation"] = np.round(rng.exponential(rng.choice([0.02, 0.2, 1], n).repeat(24)), 2)
    codes = [a for i, a in enumerate(LOC["adm2"]) if i % 5]               # sebagian wilayah tanpa prakiraan BMKG
    replies = {a: bmkg_reply(rng, issued) for a in codes}
    slots = pd.concat([parse_forecast(r).assign(adm2=a, fetched_at=issued) for a, r in replies.items()], ignore_index=True)
    # prakiraan ECMWF 24 jam ke depan; aplikasi merata-ratakannya sendiri dengan prediksi yang sama
    hours = pd.date_range(issued + pd.Timedelta(hours=1), periods=24, freq="h")
    ahead = [dict(hourly=dict(time=[int(t.timestamp()) for t in hours.tz_localize("UTC")], temperature_2m=np.round(rng.uniform(15, 35, 24), 1).tolist(),
                              relative_humidity_2m=rng.integers(40, 101, 24).tolist(), cloud_cover=rng.integers(0, 101, 24).tolist(),
                              precipitation=np.round(rng.exponential(1, 24) * (rng.random(24) < 0.4), 1).tolist())) for _ in range(n)]
    ecmwf = pd.concat([pd.DataFrame(r["hourly"]).assign(adm2=a, time=hours) for a, r in zip(LOC["adm2"], ahead)], ignore_index=True)
    files = app_data.build(app_data.blend(varied, ecmwf), hourly, LOC, calib, bmkg=slots)

    info, weights = export(artifact, LOC, calib)
    grid = lambda df: df[TARGET_NAMES].to_numpy().reshape(n, 24, 4)
    for name, obj in (("model.json", info), ("masukan.json", reply), ("python.json", dict(prediksi=grid(varied).tolist(), bmkg=replies, depan=ahead))):
        (tmp_path / name).write_text(json.dumps(obj), encoding="utf-8")
    (tmp_path / "bobot.bin").write_bytes(weights)
    subprocess.run(["node", settings.ROOT / "tests" / "hitung.mjs", tmp_path], check=True, timeout=60)
    got = json.loads((tmp_path / "hasil.json").read_text(encoding="utf-8"))

    assert np.abs(np.array(got["prediksi"]) - grid(pred)).max() < 0.0101    # paling jauh satu angka terakhir, karena float32
    for a in LOC["adm2"]:
        compare(json.loads(json.dumps(files[f"wilayah/{a}.json"])), got["wilayah"][a], a)
    compare(files["peta.json"], got["peta"], "peta")
