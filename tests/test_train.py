"""Uji asap (smoke test): semua model bisa dilatih, memprediksi, dan dievaluasi."""

import numpy as np
import pytest

from test_features import make_hourly, make_locations
from whocry.evaluate import diebold_mariano, rain_detection, regression_metrics, skill_score
from whocry.features.build import prepare
from whocry.train import TrainConfig, fit, make_model, predict

KW = dict(train_end="2020-01-20 23:00", val_end="2020-01-30 23:00")


@pytest.fixture(scope="module")
def prepared():
    loc = make_locations(4)
    return prepare(make_hourly(loc), loc, "S2", **KW)


@pytest.mark.parametrize("name", ["persistence", "seasonal_naive", "linear", "lstm", "gru"])
def test_model_end_to_end(prepared, name):
    data, index, meta = prepared
    cfg = TrainConfig(model=name, hidden=8, max_epochs=2, batch_size=64)
    model, history = fit(cfg, data, index, log=lambda *_: None)
    y, p = predict(model, data, index["test"], meta["x_scaler"])
    assert y.shape == p.shape == (len(index["test"]), 24, 4)
    m = regression_metrics(y, p)
    assert len(m) == 24 * 4 and np.isfinite(m["mae"]).all()
    assert len(rain_detection(y, p)) == 24 * 2
    if name in ("linear", "lstm", "gru"):
        assert len(history) >= 1


def test_persistence_repeats_last_value(prepared):
    data, index, meta = prepared
    model, _ = fit(TrainConfig(model="persistence"), data, index)
    y, p = predict(model, data, index["val"][:5], meta["x_scaler"])
    assert np.allclose(p[:, 0], p[:, -1])


@pytest.mark.parametrize("name", ["lstm", "gru"])
def test_residual_adds_weighted_last_value(prepared, name):
    import torch

    data, index, meta = prepared
    cfg = TrainConfig(model=name, hidden=8, residual=True, max_epochs=2, batch_size=64)
    model = make_model(cfg, data)
    torch.nn.init.zeros_(model.head.weight)
    torch.nn.init.zeros_(model.head.bias)
    assert model.last_weight[0].tolist() == [1.0] * 4 and (model.last_weight.diff(dim=0) < 0).all()
    torch.nn.init.ones_(model.last_weight)   # bobot 1 dan keluaran nol = persistence
    idx = index["val"][:50]
    _, p = predict(model, data, idx, meta["x_scaler"])
    _, naive = predict(make_model(TrainConfig(model="persistence"), data), data, idx, meta["x_scaler"])
    assert np.allclose(p, naive)
    _, history = fit(cfg, data, index, model=model, log=lambda *_: None)   # tetap bisa dilatih
    assert history[-1]["train_loss"] < history[0]["train_loss"]


@pytest.mark.parametrize("name", ["dlinear", "nlinear", "tcn", "cnn_lstm", "cnn_gru", "seq2seq", "transformer", "gnn"])
def test_candidate_models_train(name):
    loc = make_locations(4)
    data, index, meta = prepare(make_hourly(loc), loc, "S4", **KW)
    if name == "gnn":
        data.group = data.n_locations
    cfg = TrainConfig(model=name, hidden=8, max_epochs=3, batch_size=64, lr=3e-3, max_train_samples=400)
    model, history = fit(cfg, data, index, log=lambda *_: None)
    assert history[-1]["train_loss"] < history[0]["train_loss"]
    y, p = predict(model, data, index["test"][:40], meta["x_scaler"])
    assert p.shape == y.shape == (40, 24, 4) and np.isfinite(p).all()


def test_nlinear_starts_from_last_value_and_gnn_uses_wind():
    import torch
    from whocry.features.spatial import upwind_weights

    loc = make_locations(4)
    data, index, _ = prepare(make_hourly(loc), loc, "S0", **KW)
    x = torch.from_numpy(data.batch(index["val"][:8])[0])
    m = make_model(TrainConfig(model="nlinear"), data)
    torch.nn.init.zeros_(m.season)
    assert torch.allclose(m(x), x[:, -1:, :4].expand(-1, 24, -1))
    g = make_model(TrainConfig(model="gnn", hidden=8), data)
    t = index["val"][:8, 0]
    w = g.edges(x.view(2, 4, 24, -1)).numpy().reshape(8, 4)      # bobot graf = bobot upwind S4 pada jam terakhir
    uv, l = data.wind[t, index["val"][:8, 1]], index["val"][:8, 1]
    ex, ey, inv_d = data.geo
    ref = upwind_weights(uv[:, None, 0], uv[:, None, 1], ex[l], ey[l], inv_d[l], data.W[l])[:, 0]
    assert np.allclose(w, ref, atol=1e-3)


def test_skill_score_and_dm():
    rng = np.random.default_rng(0)
    y = rng.normal(size=(200, 24, 4))
    good, bad = y + rng.normal(0, 0.1, y.shape), y + rng.normal(0, 1.0, y.shape)
    s = skill_score(regression_metrics(y, good), regression_metrics(y, bad))
    assert (s["skill_mae"] > 0.5).all()
    stat, p = diebold_mariano((good - y)[:, 0, 0], (bad - y)[:, 0, 0])
    assert stat < 0 and p < 0.01


@pytest.mark.parametrize("strategy", ["R0", "R1", "R2", "R3", "R2R", "R4"])
def test_retrain_simulation(prepared, strategy):
    from whocry.retrain import RetrainConfig, simulate
    from whocry.train import make_model

    data, index, meta = prepared
    cfg = TrainConfig(model="gru", hidden=8, max_epochs=1, batch_size=64)
    model, _ = fit(cfg, data, index, log=lambda *_: None)
    rcfg = RetrainConfig(strategy=strategy, finetune_epochs=1, full_epochs=1, batch_size=64,
                         trigger_ratio=0.0)  # R3 selalu terpicu agar jalurnya teruji
    weeks = simulate(model, lambda: make_model(cfg, data), data, meta, rcfg, log=lambda *_: None)
    assert len(weeks) >= 1
    assert {"mae_temperature_2m", "updated", "update_seconds"} <= set(weeks.columns)
    assert (weeks["trained"] > 0).all() == (strategy != "R0")      # biaya: jumlah sampel yang dilatih
    if strategy == "R4":   # gerbang: boleh menolak challenger, tapi kolomnya harus boolean
        assert weeks["updated"].dtype == bool
    else:
        assert weeks["updated"].all() == (strategy != "R0")


@pytest.mark.parametrize("extra", [dict(strategy="EWC"), dict(strategy="DRIFT", ph_threshold=-1.0),
                                   dict(strategy="COST", cost_budget=-1.0), dict(strategy="ONLINE"),
                                   dict(strategy="ENS"), dict(strategy="R1", window_weeks=1, full_epochs=1),
                                   dict(strategy="R2R", recent_max_samples=50),
                                   dict(strategy="R2R", old_data_only=True)], ids=lambda e: "-".join(map(str, e.values())))
def test_reference_strategies(prepared, extra):
    from whocry.retrain import RetrainConfig, simulate

    data, index, meta = prepared
    cfg = TrainConfig(model="gru", hidden=8, max_epochs=1, batch_size=64)
    model, _ = fit(cfg, data, index, log=lambda *_: None)
    before = [p.detach().clone() for p in model.parameters()]
    run = lambda **k: simulate(model, lambda: make_model(cfg, data), data, meta,
                               RetrainConfig(batch_size=64, **(extra | k)), log=lambda *_: None)
    weeks = run()
    assert weeks["updated"].all() and np.isfinite(weeks["norm_mae"]).all()
    assert not run(every=1000)["updated"].any() or extra["strategy"] in ("DRIFT", "COST")
    assert all((a == b).all() for a, b in zip(before, model.parameters()))   # model awal tidak ikut berubah


def test_ewc_penalty_limits_drift(prepared):
    """Lambda besar harus menahan bobot tetap dekat model lama."""
    from whocry import retrain

    data, index, _ = prepared
    model, _ = fit(TrainConfig(model="gru", hidden=8, max_epochs=1, batch_size=64), data, index, log=lambda *_: None)
    fisher = retrain._fisher(model, data, index["train"][:200], 64, np.random.default_rng(0))
    assert all((f >= 0).all() for f in fisher) and sum(float(f.sum()) for f in fisher) > 0
    anchor = [p.detach().clone() for p in model.parameters()]
    moved = []
    for lam in (0.0, 1e4):
        m = retrain._train_epochs(retrain.copy.deepcopy(model), data, index["val"][:300], 3, 1e-3, 64,
                                  np.random.default_rng(0), penalty=(lam, fisher, anchor))
        moved.append(sum(float((f * (p.detach() - a) ** 2).sum()) for f, p, a in zip(fisher, m.parameters(), anchor)))
    assert moved[1] < 0.5 * moved[0]


def test_gate_rejects_worse_challenger(prepared, monkeypatch):
    """R4 tidak boleh memakai challenger yang lebih buruk; R2R (tanpa gerbang) selalu memakainya."""
    import torch
    from whocry import retrain
    from whocry.retrain import RetrainConfig, simulate

    data, index, meta = prepared
    champion, _ = fit(TrainConfig(model="gru", hidden=8, max_epochs=1, batch_size=64), data, index,
                      log=lambda *_: None)

    class Broken(torch.nn.Module):          # challenger buruk: prediksi konstan 10 sd dari rerata
        def forward(self, x):
            return torch.full((len(x), data.n_out, data.n_targets), 10.0)

    monkeypatch.setattr(retrain, "_train_epochs", lambda *a, **k: Broken())
    gated = simulate(champion, None, data, meta, RetrainConfig(strategy="R4", batch_size=64), log=lambda *_: None)
    ungated = simulate(champion, None, data, meta, RetrainConfig(strategy="R2R", batch_size=64), log=lambda *_: None)
    assert not gated["updated"].any()
    assert (gated["trained"] > 0).all()     # challenger yang ditolak tetap dihitung sebagai biaya
    assert ungated["updated"].all()


def test_retrain_trigger_ignores_unseen_targets(prepared):
    """R3 memutuskan di akhir minggu, jadi nilai sesudahnya (yang belum teramati) tidak boleh memengaruhi keputusan."""
    import copy
    from whocry.retrain import RetrainConfig, simulate

    data, index, meta = prepared
    cfg = TrainConfig(model="gru", hidden=8, max_epochs=1, batch_size=64)
    model, _ = fit(cfg, data, index, log=lambda *_: None)
    week_end = meta["bounds"]["test"][0] + data.n_in - 1 + 7 * 24
    odd = copy.copy(data)
    odd.X = data.X.copy()
    odd.X[week_end:] += 100.0        # melonjak tepat sesudah minggu pertama
    weeks = simulate(model, None, odd, meta, RetrainConfig(strategy="R3", trigger_ratio=3.0, batch_size=64),
                     log=lambda *_: None)
    assert weeks["norm_mae"][0] > 3 and not weeks["updated"][0]


def test_tcn_matches_plain_convolution():
    """TCN hanya menghitung jam yang perlu; hasilnya harus sama dengan konvolusi kausal di semua jam."""
    import torch
    from torch.nn import functional as F
    from whocry.models.candidates import TCN

    torch.manual_seed(0)
    m, x = TCN(7, 24, 4, hidden=16), torch.randn(5, 24, 7)
    h = x.transpose(1, 2)
    for i, (d, pair) in enumerate(zip(m.dilations, m.convs)):
        out = h
        for conv in pair:
            out = F.relu(conv(F.pad(out, ((m.kernel - 1) * d, 0))))
        h = F.relu(out + (m.skip(h) if i == 0 else h))
    assert torch.allclose(m(x), m.head(h[..., -1]), atol=1e-6)


def test_fit_resumes_from_checkpoint(prepared, tmp_path):
    """Pelatihan yang terhenti lalu dilanjutkan harus memberi model yang sama dengan pelatihan tanpa jeda."""
    data, index, _ = prepared
    make = lambda epochs: TrainConfig(model="gru", hidden=8, max_epochs=epochs, batch_size=64, max_train_samples=200)
    whole, h1 = fit(make(3), data, index, log=lambda *_: None)
    file = tmp_path / "gru.lanjut"
    fit(make(1), data, index, log=lambda *_: None, checkpoint=file)
    resumed, h2 = fit(make(3), data, index, log=lambda *_: None, checkpoint=file)
    assert [round(h["val_loss"], 6) for h in h1] == [round(h["val_loss"], 6) for h in h2] and len(h2) == 3
    assert all(np.allclose(a.detach(), b.detach(), atol=1e-6) for a, b in zip(whole.parameters(), resumed.parameters()))
