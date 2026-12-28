"""Uji pembacaan data stasiun dan penyelarasan validasi (tanpa jaringan)."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from whocry.data.stations import parse_iem, parse_iem_rain, parse_isd, relative_humidity

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate_stations import align_bmkg, score_data  # noqa: E402


def isd(**kw):
    base = dict(DATE="2024-01-01T00:00:00", TMP="+0280,1", DEW="+0250,1", GF1="06,99,1,02,1,07,1,99999,9,99,9,99,9",
                AA1="24,0555,9,1")
    return base | kw


def test_parse_isd_values():
    df = parse_isd(pd.DataFrame([isd()]))
    r = df.loc["2024-01-01 00:00"]
    assert r.temperature_2m == 28.0 and r.cloud_cover == 75.0 and r.rain_24h == 55.5
    assert r.relative_humidity_2m == pytest.approx(84, abs=1)


def test_parse_isd_drops_missing_bad_and_trace_codes():
    df = parse_isd(pd.DataFrame([
        isd(TMP="+9999,9", GF1="09,99,1", AA1="24,9907,9,1"),                      # kosong, langit tertutup, 990 = sangat sedikit
        isd(DATE="2024-01-01T01:00:00", TMP="+0280,3", AA1="03,0555,9,1"),         # mutu salah, periode 3 jam
        isd(DATE="2024-01-01T01:30:00")]))                                         # bukan tepat pada jam
    assert len(df) == 2
    assert df[["temperature_2m", "relative_humidity_2m", "rain_24h"]].isna().all().all()
    assert np.isnan(df["cloud_cover"].iloc[0])


def test_parse_isd_merges_reports_of_same_hour():
    df = parse_isd(pd.DataFrame([isd(GF1=None, AA1=None), isd(TMP="+9999,9")]))
    assert len(df) == 1 and df.iloc[0][["temperature_2m", "cloud_cover", "rain_24h"]].tolist() == [28.0, 75.0, 55.5]


def test_relative_humidity_saturated():
    assert relative_humidity(pd.Series([25.0]), pd.Series([25.0])).iloc[0] == 100


def test_parse_iem_takes_nearest_within_ten_minutes():
    df = parse_iem("station,valid,tmpc,relh\nWAHS,2026-10-01 00:05,26.0,80\nWAHS,2026-10-01 00:00,27.0,78\n"
                   "WAHS,2026-10-01 01:30,28.0,70\n")
    assert df.index.tolist() == [pd.Timestamp("2026-10-01 00:00")] and df["temperature_2m"].iloc[0] == 27.0


def test_parse_iem_rain_covers_the_hour_before():
    wet = parse_iem_rain("station,valid,tmpc,relh,wxcodes\n" + "".join(f"WAHS,2026-10-01 {t},27,80,{c}\n" for t, c in (
        ("00:30", "-TSRA"), ("01:00", ""), ("01:30", "VCTS"), ("02:00", "HZ"), ("02:30", "RERA"), ("03:00", "VCSH"),
        ("03:30", "VCTS RA"), ("04:00", "BR"), ("05:00", "RA"))))
    assert wet.to_dict() == {pd.Timestamp(f"2026-10-01 0{h}:00"): v for h, v in ((1, True), (2, False), (3, False), (4, True))}   # jam 5: hanya satu laporan


def test_score_data_bias_and_heavy_rain():
    t = pd.date_range("2024-01-01", periods=48, freq="h")
    grid = pd.DataFrame(dict(temperature_2m=27.0, relative_humidity_2m=80.0, cloud_cover=50.0, precipitation=2.5), index=t)
    obs = pd.DataFrame(dict(temperature_2m=28.0, relative_humidity_2m=80.0, cloud_cover=np.nan, rain_24h=np.nan), index=t)
    obs.loc[t[24], "rain_24h"], obs.loc[t[47], "rain_24h"] = 80.0, 10.0
    s = score_data(grid, obs)
    assert s["bias_temperature_2m"] == -1 and s["mae_temperature_2m"] == 1
    assert (s["hujan_lebat"], s["hujan_lebat_terdeteksi"]) == (1, 1)   # 24 × 2,5 = 60 mm


def test_align_bmkg_uses_only_published_snapshots():
    ts = pd.Timestamp
    pred = pd.DataFrame(dict(adm2="33.74", issued_at=ts("2026-10-06 06:00"), valid_time=ts("2026-10-06 09:00"),
                             horizon=3, temperature_2m=30.0), index=[0])
    bmkg = pd.DataFrame(dict(adm2="33.74", utc_datetime=ts("2026-10-06 09:00"), hu=70, t=[28, 29, 99],
                             fetched_at=[ts("2026-10-06 00:00"), ts("2026-10-06 05:00"), ts("2026-10-06 07:00")]))
    assert align_bmkg(pred, bmkg)["bmkg_temperature_2m"].tolist() == [29]     # 07:00 terbit setelah prediksi
    assert align_bmkg(pred, bmkg[bmkg.t == 99]).empty
