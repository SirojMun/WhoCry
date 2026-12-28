"""Uji data untuk aplikasi web (tanpa jaringan)."""

import gzip
import json

import numpy as np
import pandas as pd
import pytest

from whocry import settings
from whocry.realtime import app_data as A

ISSUED = pd.Timestamp("2026-12-24 07:00")            # 14.00 WIB
START = ISSUED + A.WIB
CALIB = dict(mm=[0, 1, 10], peluang=[[0.0, 0.5, 1.0]] * 4)


@pytest.fixture(scope="module")
def locations():
    return pd.read_csv(settings.LOCATIONS_CSV, dtype={"adm2": str})


def make_pred(codes, rain=0.0):
    """Suhu menyimpan jejak wilayah dan jam (20 + wilayah/10 + jam/100), barisnya sengaja diacak."""
    rows = [dict(issued_at=ISSUED, adm2=a, horizon=h, valid_time=ISSUED + h * A.HOUR, model="gru_S4",
                 temperature_2m=20 + j / 10 + h / 100, relative_humidity_2m=70.0, cloud_cover=50.0, precipitation=rain)
            for j, a in enumerate(codes) for h in range(1, 25)]
    return pd.DataFrame(rows).sample(frac=1, random_state=0)


def make_hourly(codes):
    times = pd.date_range(end=ISSUED, periods=48, freq="h")
    return pd.concat([pd.DataFrame(dict(adm2=a, time=times, temperature_2m=25 + np.arange(48) / 10, relative_humidity_2m=80.0,
                                        cloud_cover=60.0, precipitation=0.0, wind_speed_10m=8.0, wind_direction_10m=270.0))
                      for a in codes], ignore_index=True)


@pytest.mark.parametrize("f,rh,expected_f", [(80, 40, 80), (90, 60, 100), (90, 70, 105), (100, 50, 118), (65, 50, 64)])
def test_feels_like_matches_nws_chart(f, rh, expected_f):
    assert A.feels_like((f - 32) * 5 / 9, rh) * 9 / 5 + 32 == pytest.approx(expected_f, abs=1.2)


def test_rain_chance_per_window_and_bounds():
    mm = np.zeros((1, 24))
    mm[0, 6:12] = 1 / 6            # 1 mm di jendela kedua
    mm[0, 18:] = 50                # jauh di atas titik terakhir
    assert A.rain_chance(mm, CALIB).tolist() == [[5, 50, 5, 95]]       # tidak pernah menjanjikan 0% atau 100%


def test_saved_calibration_is_increasing_and_beats_the_alternatives():
    c = A.load_calibration()
    curves = np.array(c["peluang"])
    assert curves.shape == (4, len(c["mm"])) and (np.diff(curves, axis=1) >= 0).all()
    assert curves.min() >= 0 and curves.max() <= 1
    # dicocokkan dengan laporan hujan di bandara pada 2025-2026, data yang tidak dipakai saat menyusun kurvanya
    assert set(c["uji_2025_2026"]) == {"Semarang", "YIA"}
    for r in c["uji_2025_2026"].values():
        assert r["brier_baru"] < min(r["brier_lama"], r["brier_frekuensi_2024"])
    said, seen = ([r[k] for r in c["uji_bandara"]] for k in ("disebut", "terjadi"))
    assert said == sorted(said) and seen == sorted(seen)
    assert max(abs(a - b) for a, b in zip(said, seen)) <= 10


MILD = np.full(24, 30.0)


@pytest.mark.parametrize("chance,text", [
    ([10, 20, 30, 5], "Kemungkinan kecil hujan sampai {2026-12-25} pukul 14.00."),
    ([80, 70, 10, 5], "Kemungkinan besar hujan {2026-12-24} antara pukul 14.00 dan 02.00."),
    ([10, 10, 65, 90], "Kemungkinan besar hujan {2026-12-25} antara pukul 02.00 dan 14.00."),
    ([40, 10, 50, 10], "Bisa jadi hujan {2026-12-24} antara pukul 14.00 dan 20.00, lalu {2026-12-25} antara pukul 02.00 dan 08.00."),
    ([70, 80, 60, 95], "Kemungkinan besar hujan beberapa kali dalam 24 jam ke depan."),
    ([40, 35, 50, 45], "Bisa jadi hujan sewaktu-waktu dalam 24 jam ke depan."),
])
def test_summary_rain_wording(chance, text):
    assert A.summary(START, chance, MILD) == text


def test_summary_writes_midnight_as_end_of_day():
    evening, midnight = pd.Timestamp("2026-12-24 18:00"), pd.Timestamp("2026-12-24 00:00")
    assert A.summary(evening, [70, 5, 5, 5], MILD) == "Kemungkinan besar hujan {2026-12-24} antara pukul 18.00 dan 24.00."
    assert A.summary(midnight, [5] * 4, MILD) == "Kemungkinan kecil hujan sampai {2026-12-24} pukul 24.00."


def test_summary_of_old_data_covers_only_remaining_hours():
    late = START + 12 * A.HOUR
    assert A.summary(late, [70, 90], MILD[12:]) == "Kemungkinan besar hujan beberapa kali dalam 12 jam ke depan."
    assert A.summary(late, [5, 5], MILD[12:]) == f"Kemungkinan kecil hujan sampai {A._day(START + 23 * A.HOUR)} pukul {A._clock(START + 24 * A.HOUR)}."
    hot = MILD.copy()
    hot[3] = 39.0                                    # panasnya sudah lewat
    assert "erah" in A.summary(START, [5] * 4, hot) and "erah" not in A.summary(late, [5, 5], hot[12:])


def test_summary_mentions_heat_only_when_unusual():
    hot, cold = MILD.copy(), MILD.copy()
    hot[22], cold[14] = 38.4, 16.0
    assert "gerah" not in A.summary(START, [5] * 4, np.full(24, 37.0)).lower()      # hari biasa di pantura
    assert A.summary(START, [5] * 4, hot).endswith("Gerah {2026-12-25} sekitar pukul 13.00, terasa 38°.")
    assert A.summary(START, [5] * 4, cold).endswith("Dingin {2026-12-25} sekitar pukul 05.00, terasa 16°.")


def test_best_times_avoid_rain_and_odd_hours():
    t, rh = np.full(24, 29.0), np.full(24, 75.0)
    rh[18:21] = 60                                   # 08.00-11.00 besok paling kering
    out = {x["id"]: x for x in A.best_times(START, [90, 90, 20, 10], t, rh, A.feels_like(t, rh))}
    assert (out["jemur"]["mulai"], out["jemur"]["baik"]) == (pd.Timestamp("2026-12-25 08:00"), True)
    assert out["olahraga"]["mulai"].hour in range(5, 8) and out["olahraga"]["baik"]
    assert out["motor"]["alasan"] == "peluang hujan 10%"
    assert all(x["mulai"] >= START and x["selesai"] <= START + 24 * A.HOUR for x in out.values())


def test_best_times_admit_when_nothing_is_good():
    t, rh = np.full(24, 27.0), np.full(24, 92.0)
    out = A.best_times(START, [70, 80, 60, 90], t, rh, A.feels_like(t, rh))
    assert len(out) == 3 and not any(x["baik"] for x in out)


def test_build_keeps_regions_and_hours_together(locations):
    codes = locations["adm2"].tolist()[::-1]                      # urutan lokasi berbeda dari urutan prediksi
    loc = locations.set_index("adm2").loc[codes].reset_index()
    files = A.build(make_pred(sorted(codes)), make_hourly(codes), loc, CALIB)
    assert len([f for f in files if f.startswith("wilayah/")]) == 40
    for code in codes:
        j = sorted(codes).index(code)
        got = files[f"wilayah/{code}.json"]["seri"]["model"]["t"]
        assert got == [round(20 + j / 10 + h / 100, 1) for h in range(1, 25)]
    peta = files["peta.json"]
    assert peta["kode"] == codes and all(len(row) == 25 for row in peta["t"])


def test_build_content_and_size(locations):
    codes = locations["adm2"].tolist()
    bmkg = pd.DataFrame(dict(adm2=codes[0], fetched_at=ISSUED - A.HOUR, t=29, hu=80, tcc=90,
                             utc_datetime=[ISSUED - A.HOUR, ISSUED + 2 * A.HOUR, ISSUED + 5 * A.HOUR, ISSUED + 23 * A.HOUR],
                             weather_desc=["Petir", "Hujan Ringan", "Hujan Sedang", "Berawan"]))
    x = A.build(make_pred(codes), make_hourly(codes), locations, CALIB, bmkg)
    first, other = x[f"wilayah/{codes[0]}.json"], x[f"wilayah/{codes[1]}.json"]
    assert first["terbit"] == "2026-12-24T07:00Z" and first["kini"]["dari"] == "barat"
    assert len(first["ringkasan"]) == 4 and "24 jam" not in "".join(first["ringkasan"][1:])      # satu kalimat per jendela yang sudah lewat
    assert first["seri"]["kemarin"]["t"][-1] == first["kini"]["t"]        # "kemarin" untuk jam ke-24 = nilai sekarang
    assert first["seri"]["model"]["p"] == [0.0] * 24 and set(first["seri"]["kemarin"]) == {"t", "rh", "cc"}
    assert first["bmkg"]["hujan"] == ["Hujan Sedang", "", "", ""]         # slot sebelum terbit tidak dipakai
    assert [s[0] for s in first["bmkg"]["slot"]] == [2, 5, 23] and other["bmkg"] is None
    size = len(gzip.compress(json.dumps(first, separators=(",", ":")).encode()))
    assert size <= 2048
    json.dumps(x, allow_nan=False)                                        # NaN bukan JSON yang sah


def test_missing_current_hour_becomes_null(locations):
    codes = locations["adm2"].tolist()
    hourly = make_hourly(codes)
    hourly.loc[hourly["time"] == ISSUED, ["temperature_2m", "wind_direction_10m"]] = np.nan
    x = A.build(make_pred(codes), hourly, locations, CALIB)[f"wilayah/{codes[0]}.json"]
    assert x["kini"]["t"] is None and x["kini"]["dari"] is None and x["kini"]["terasa"] is None


def test_read_bmkg_failure_does_not_stop_forecast(tmp_path):
    assert A.read_bmkg(None) is None and A.read_bmkg(tmp_path / "tidak_ada.csv.gz") is None
