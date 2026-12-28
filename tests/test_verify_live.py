"""Uji perhitungan akurasi live untuk halaman Akurasi (tanpa jaringan)."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import verify_live as V  # noqa: E402

NOW = pd.Timestamp("2026-12-24 12:00")
CALIB = dict(mm=[0, 1, 10], peluang=[[0.1, 0.5, 0.9]] * 4)


def make_truth(codes=("33.01", "33.74"), days=12):
    """Suhu naik 1 °C tiap hari, sehingga tebakan 'sama seperti kemarin' selalu meleset tepat 1 °C."""
    t = pd.date_range(end=NOW, periods=24 * days, freq="h")
    day = (np.arange(len(t)) // 24).astype(float)
    return pd.concat([pd.DataFrame(dict(adm2=a, time=t, temperature_2m=20 + day, relative_humidity_2m=80.0, cloud_cover=50.0,
                                        precipitation=0.5)) for a in codes], ignore_index=True)


def make_pred(truth, issued, bias=0.25, model="gru_S4"):
    idx = truth.set_index(["adm2", "time"])
    rows = [dict(issued_at=i, adm2=a, horizon=h, valid_time=i + h * V.HOUR, model=model,
                 **(idx.loc[(a, i + h * V.HOUR)] + [bias, 0, 0, 0]).to_dict())
            for i in issued for a in truth["adm2"].unique() for h in range(1, 25) if (a, i + h * V.HOUR) in idx.index]
    return pd.DataFrame(rows)


@pytest.fixture(scope="module")
def result():
    truth = make_truth()
    issued = [NOW - pd.Timedelta(hours=h) for h in (10, 48, 72)]          # yang 10 jam lalu belum bisa dinilai
    pred = pd.concat([make_pred(truth, issued), make_pred(truth, issued, bias=9, model="persistence")])
    return V.build(pred, truth, CALIB, NOW)


def test_errors_against_truth_and_yesterday(result):
    x = result["akurasi.json"]
    assert x["semua"]["7"]["t"] == [0.25, 1.0] and x["semua"]["7"]["rh"] == [0, 0]       # persistence tidak ikut
    assert set(x["wilayah"]) == {"33.01", "33.74"} and x["terbit"]["7"] == 3


def test_unsettled_hours_are_not_scored():
    truth = make_truth()
    truth.loc[truth["time"] > NOW - V.SETTLED, "temperature_2m"] = 99                      # nilai sementara yang masih berubah
    x = V.build(make_pred(make_truth(), [NOW - pd.Timedelta(hours=30)]), truth, CALIB, NOW)["akurasi.json"]
    assert x["semua"]["7"]["t"] == [0.25, 1.0]


def test_yesterday_uses_latest_complete_forecast(result):
    y = result["akurasi/33.74.json"]
    assert y["terbit"] == "2026-12-22T12:00Z"                                              # 48 jam lalu: 24 jamnya sudah lewat
    assert len(y["t"]["prediksi"]) == len(y["t"]["nyata"]) == 24
    assert y["hujan_nyata"] == [True] * 4                                                  # 6 x 0,5 mm = 3 mm


def test_scores_the_average_shown_in_the_app():
    truth = make_truth()
    issued = [NOW - pd.Timedelta(hours=h) for h in (30, 60)]
    pred = make_pred(truth, issued, bias=1.0)
    runs = V.newest_run(pred["issued_at"]).unique()
    assert [str(r) for r in sorted(runs)] == ["2026-12-21 12:00:00", "2026-12-22 18:00:00"]      # terbit 00.00 dan 06.00; hitungan 7 jam sebelumnya ke atas
    shown = V.as_shown(pred, {runs[0]: truth})                                               # prakiraan yang tepat: galatnya tinggal separuh
    assert shown["issued_at"].nunique() == 1 and set(shown["model"]) == {"gru_S4+ecmwf"}
    x = V.build(shown, truth, CALIB | {"uji_bandara": [dict(disebut=40, terjadi=41, n=9)]}, NOW)["akurasi.json"]
    assert x["semua"]["7"]["t"] == [0.5, 1.0] and x["hujan"] == [dict(disebut=40, terjadi=41, n=9)]
    with pytest.raises(ValueError):
        V.blend(pred, truth[truth["adm2"] == "33.74"])                                      # prakiraan yang bolong tidak boleh diam-diam dipakai


def test_run_budget_goes_to_the_last_week_first():
    runs = list(pd.date_range(end=NOW - pd.Timedelta(hours=24), periods=100, freq="6h"))
    got = V.choose_runs(runs, NOW, 40)
    week = [r for r in runs if r >= NOW - pd.Timedelta(days=7)]
    assert set(week) <= set(got) and 30 <= len(got) <= 40 and min(got) < NOW - pd.Timedelta(days=20)
    assert V.choose_runs(runs, NOW, 5) == runs[:-6:-1] and V.choose_runs([], NOW, 5) == []


def test_station_errors_compare_same_hours():
    issued = NOW - pd.Timedelta(days=2)
    pred = pd.DataFrame(dict(issued_at=issued, adm2="33.74", horizon=[3, 6], valid_time=[issued + 3 * V.HOUR, issued + 6 * V.HOUR],
                             model="gru_S4", temperature_2m=[30.0, 31.0], relative_humidity_2m=[70.0, 70.0]))
    bmkg = pd.DataFrame(dict(adm2="33.74", fetched_at=issued - V.HOUR, utc_datetime=[issued + 3 * V.HOUR, issued + 6 * V.HOUR],
                             t=[32, 32], hu=[80, 80]))
    obs = {"WAHS": pd.DataFrame(dict(temperature_2m=[29.0], relative_humidity_2m=[75.0]), index=[issued + 3 * V.HOUR])}
    (s,) = V.station_errors(pred, bmkg, obs)
    assert (s["t"], s["rh"], s["n"]) == ([1.0, 3.0], [5.0, 5.0], 1)                         # jam tanpa pengamatan dilewati
    assert V.station_errors(pred, pd.DataFrame(), obs) == []


def test_read_days_ignores_missing_folders(tmp_path):
    assert V.read_days(tmp_path, NOW - pd.Timedelta(days=2), NOW).empty
