"""Uji lanjutan: masukan seperti live, koreksi bias alat ukur, AUC, dan jadwal pelatihan ulang (data buatan, tanpa jaringan)."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import compare_ecmwf as ce  # noqa: E402
import follow_up_report as fr  # noqa: E402
import retrain_xgboost as rx  # noqa: E402
from test_features import make_hourly, make_locations  # noqa: E402
from whocry.features.build import WIND_IDX, prepare  # noqa: E402


@pytest.fixture(scope="module")
def built():
    loc = make_locations()
    data, index, meta = prepare(make_hourly(loc), loc, "S4", train_end="2020-01-20 23:00", val_end="2020-01-30 23:00")
    return data.precompute(), index, meta


def raw_block(data, meta, start, hours=48):
    """Data asli (log hujan) mulai jam ke-`start`, dalam bentuk keluaran read_run."""
    f = meta["x_scaler"].inverse(data.X[start:start + hours])
    f[..., WIND_IDX] = data.wind[start:start + hours]
    return f


def test_runs_rotate_over_all_start_hours_and_spread_covers_them():
    assert sorted(set(ce.RUNS.hour)) == [0, 6, 12, 18] and len(ce.RUNS) == 261
    assert sorted(ce.spread(list(ce.RUNS))) == list(ce.RUNS)
    assert np.ptp([r.year for r in ce.spread(list(ce.RUNS))[:4]]) == 1


def test_as_issued_equals_archive_when_forecast_is_perfect(built):
    data, _, meta = built
    start, L = 600, data.n_locations
    view, rows = ce.as_issued(data, meta["times"], meta["times"][start], raw_block(data, meta, start), meta["x_scaler"])
    same = np.array([(start + lag, l) for lag in ce.LAGS for l in range(L)])
    np.testing.assert_allclose(view.batch_inputs(rows), data.batch_inputs(same), atol=2e-3)


def test_as_issued_uses_forecast_from_hour_six_and_nothing_after_issue(built):
    data, _, meta = built
    start, L, first = 600, data.n_locations, raw_block(data, meta, 600)
    inputs = lambda f: (lambda v: v[0].batch_inputs(v[1]))(ce.as_issued(data, meta["times"], meta["times"][start], f, meta["x_scaler"]))
    base = inputs(first)
    early, late, at_six = first.copy(), first.copy(), first.copy()
    early[:6] += 5                                                    # jam R..R+5 diambil dari arsip, bukan dari prakiraan
    late[8:] += 5                                                     # sesudah terbit R+7 belum boleh terpakai pada terbit R+7
    at_six[6] += 5
    np.testing.assert_array_equal(inputs(early), base)
    np.testing.assert_array_equal(inputs(late)[:L], base[:L])
    assert (inputs(late)[L:] != base[L:]).any() and (inputs(at_six)[:L, -2] != base[:L, -2]).any()


def test_past_bias_only_uses_values_a_day_or_older():
    diff = np.arange(24 * 10, dtype=float)
    b = fr.past_bias(diff, 3)
    assert b[24 * 5 + 7] == np.mean([24 * d + 7 for d in (2, 3, 4)])
    changed = diff.copy()
    changed[24 * 5 + 7 - 23:] = 1e6                                   # nilai yang umurnya kurang dari 24 jam sebelum jam sasaran
    assert fr.past_bias(changed, 3)[24 * 5 + 7] == b[24 * 5 + 7]
    diff[24 * 2:24 * 4] = np.nan
    assert np.isnan(fr.past_bias(diff, 3)[24 * 5 + 7])                # tinggal 1 dari 3 hari


def test_own_bias_removes_hourly_offset_without_using_the_run_itself():
    run, hour = np.repeat(np.arange(12), 6), (np.arange(72)[:, None] + np.arange(1, 25)) % 24
    gap = (np.arange(12)[:, None] - np.arange(12)) * 2.75
    err = np.sin(hour) + 3
    np.testing.assert_allclose(err - fr.own_bias(err, run, hour, gap, (-30, 30)), 0, atol=1e-9)
    past = fr.own_bias(err, run, hour, gap, (0, 60))
    assert np.isnan(past[run < 5]).all() and np.isfinite(past[run >= 5]).all()       # baru dihitung setelah ada 5 prakiraan sebelumnya
    changed = np.where(run[:, None] == 8, 1e6, err)                                  # prakiraan itu sendiri dan yang sesudahnya tidak ikut
    np.testing.assert_array_equal(fr.own_bias(changed, run, hour, gap, (0, 60))[run <= 8], past[run <= 8])


def test_auc_matches_pairwise_definition_and_block_weights():
    rng = np.random.default_rng(0)
    p, wet, block = np.round(rng.gamma(0.3, 1, 600), 1), rng.random(600) < 0.2, np.repeat(np.arange(6), 100)
    exact = lambda q, w: np.mean((q[w][:, None] > q[~w]) + 0.5 * (q[w][:, None] == q[~w]))
    counts = fr.auc_counts(p, wet, block, 6)
    assert fr.auc(counts) == pytest.approx(exact(p, wet))
    weight = np.array([[2, 0, 1, 0, 0, 1.0]])
    pick = np.concatenate([np.flatnonzero(block == b) for b in (0, 0, 2, 5)])
    assert fr.auc(counts, weight)[0] == pytest.approx(exact(p[pick], wet[pick]))


def test_retraining_never_sees_the_day_before_the_cut():
    times = pd.date_range("2024-12-01", periods=24 * 60, freq="h")
    assert times[rx.last_target(times, "2025-01-01")] == pd.Timestamp("2024-12-30 23:00")
    assert rx.CUTS[0] == "2025-01-01" and rx.CUTS[-1] == "2026-10-01" and len(rx.CUTS) == 8
