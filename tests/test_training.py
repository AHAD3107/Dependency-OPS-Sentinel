"""Tests for training, evaluating and checkpointing DependencyGraphAnalyzer."""

import torch
from fastapi.testclient import TestClient

import dos_sentinel.api.app as app_module
from dos_sentinel.core.training import (
    FEATURES,
    build_analyzer,
    evaluate,
    generate_dataset,
    load_checkpoint,
    save_checkpoint,
    train_analyzer,
)


def _small_dataset(seed, steps=400):
    return generate_dataset(num_services=12, steps=steps, seed=seed)


def test_generate_dataset_shapes_and_labels():
    data = _small_dataset(seed=1, steps=50)
    assert data.metrics.shape == (50, 12, len(FEATURES))
    assert data.labels.shape == (50, 12)
    assert set(data.labels.flatten().tolist()) <= {0.0, 1.0}
    assert data.edge_index.shape[0] == 2
    if data.edges:
        assert int(data.edge_index.max()) < 12


def test_training_learns_to_detect_incidents_on_an_unseen_system():
    torch.manual_seed(0)
    train = generate_dataset(num_services=20, steps=800, seed=1)
    test = generate_dataset(num_services=20, steps=800, seed=2)  # different graph and incidents
    analyzer = build_analyzer(train, window_size=6, hidden_dim=16)

    losses = train_analyzer(analyzer, train, epochs=4, batch_size=32)
    metrics = evaluate(analyzer, test)

    assert losses[-1] < losses[0]
    assert metrics["auroc"] > 0.9
    assert metrics["f1"] > 0.5


def test_checkpoint_round_trip(tmp_path):
    train = _small_dataset(seed=1, steps=60)
    analyzer = build_analyzer(train, window_size=6, hidden_dim=16)
    path = save_checkpoint(analyzer, tmp_path / "model.pt", train, {"auroc": 0.5})

    loaded, info = load_checkpoint(path)
    assert info["features"] == FEATURES
    assert info["services"] == train.services
    assert info["metrics"] == {"auroc": 0.5}
    assert torch.equal(loaded.feature_mean, analyzer.feature_mean)

    x = torch.as_tensor(train.metrics[:6]).permute(1, 0, 2).unsqueeze(0)  # [1, N, T, F]
    with torch.no_grad():
        expected = analyzer.eval().score_windows(analyzer.normalize(x), train.edge_index)[2]
        actual = loaded.score_windows(loaded.normalize(x), train.edge_index)[2]
    assert torch.allclose(expected, actual)


def test_api_reports_whether_the_model_is_trained(tmp_path, monkeypatch):
    client = TestClient(app_module.app)
    assert client.get("/health").json()["model_trained"] is False

    train = _small_dataset(seed=1, steps=60)
    path = save_checkpoint(
        build_analyzer(train, window_size=6, hidden_dim=16), tmp_path / "m.pt", train
    )
    monkeypatch.setattr(app_module.config.ml_models.anomaly_detection, "model_path", str(path))
    loaded, trained = app_module._load_analyzer()
    assert trained is True
    assert loaded.window_size == 6
