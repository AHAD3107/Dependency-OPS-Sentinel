"""
Training and evaluation for :class:`DependencyGraphAnalyzer`.

The analyzer is trained as a per-service binary classifier: given the last
``window_size`` metric snapshots of every service and the dependency graph, predict
which services are currently in an incident. Labelled data comes from
:class:`MicroserviceSimulator`, which knows when and where it injected failures.

Typical use (see ``scripts/train_analyzer.py``)::

    train = generate_dataset(num_services=20, steps=3000, seed=1)
    test = generate_dataset(num_services=20, steps=1000, seed=2)
    analyzer = build_analyzer(train, window_size=12)
    train_analyzer(analyzer, train, epochs=5)
    print(evaluate(analyzer, test))
    save_checkpoint(analyzer, "models/analyzer.pt", train)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Union

import numpy as np
import torch
import torch.nn.functional as F

from dos_sentinel.core.analyzer import DependencyGraphAnalyzer
from dos_sentinel.core.simulation import MicroserviceSimulator

logger = logging.getLogger(__name__)

#: Metrics used as model input, in order. Must match what the API receives.
FEATURES: List[str] = ["rps", "error_rate", "latency_ms", "cpu_usage", "memory_usage"]

CHECKPOINT_VERSION = 1


@dataclass
class Dataset:
    """Simulated metrics with per-service incident labels."""

    metrics: np.ndarray  # [time, num_services, num_features], raw values
    labels: np.ndarray  # [time, num_services], 1 = service in an incident
    services: List[str]
    edges: List[List[str]]  # [[caller, dependency], ...]
    features: List[str] = field(default_factory=lambda: list(FEATURES))

    @property
    def edge_index(self) -> torch.Tensor:
        index = {name: i for i, name in enumerate(self.services)}
        if not self.edges:
            return torch.empty((2, 0), dtype=torch.long)
        pairs = [[index[a], index[b]] for a, b in self.edges]
        return torch.tensor(pairs, dtype=torch.long).t().contiguous()

    @property
    def positive_rate(self) -> float:
        return float(self.labels.mean())


def generate_dataset(
    num_services: int = 20,
    steps: int = 3000,
    seed: int = 0,
    interval_seconds: int = 15,
    start: Optional[datetime] = None,
) -> Dataset:
    """
    Run the microservice simulator and record metrics plus incident labels.

    Different seeds give different service graphs and incident histories, so use one
    seed for training and another for evaluation.
    """
    sim = MicroserviceSimulator(num_services=num_services, seed=seed)
    services = list(sim.service_registry)
    edges = [
        [name, dep]
        for name, service in sim.service_registry.items()
        for dep in service.dependencies
        if dep in sim.service_registry
    ]
    start = start or datetime(2025, 1, 6)

    metrics = np.zeros((steps, len(services), len(FEATURES)), dtype=np.float32)
    labels = np.zeros((steps, len(services)), dtype=np.float32)
    for t in range(steps):
        rows = sim.generate_metrics(start + timedelta(seconds=interval_seconds * t))
        for row in rows:
            i = services.index(row["service"])
            metrics[t, i] = [row[f] for f in FEATURES]
            labels[t, i] = float(row["incident"])

    return Dataset(metrics=metrics, labels=labels, services=services, edges=edges)


def build_analyzer(dataset: Dataset, window_size: int = 12, **kwargs) -> DependencyGraphAnalyzer:
    """Create an analyzer sized for ``dataset`` with normalization fitted to it."""
    analyzer = DependencyGraphAnalyzer(
        num_nodes=len(dataset.services),
        input_dim=len(dataset.features),
        window_size=window_size,
        **kwargs,
    )
    flat = dataset.metrics.reshape(-1, dataset.metrics.shape[-1])
    analyzer.feature_mean.copy_(torch.as_tensor(flat.mean(axis=0)))
    analyzer.feature_std.copy_(torch.as_tensor(flat.std(axis=0) + 1e-6))
    return analyzer


def _windows(analyzer: DependencyGraphAnalyzer, dataset: Dataset):
    """Normalized sliding windows [num_windows, nodes, time, features] and their labels."""
    x = analyzer.normalize(torch.as_tensor(dataset.metrics))  # [T, N, F]
    w = analyzer.window_size
    windows = x.unfold(0, w, 1)  # [T-w+1, N, F, w]
    windows = windows.permute(0, 1, 3, 2).contiguous()  # [T-w+1, N, w, F]
    labels = torch.as_tensor(dataset.labels[w - 1 :])  # label at each window's last step
    return windows, labels


def train_analyzer(
    analyzer: DependencyGraphAnalyzer,
    dataset: Dataset,
    epochs: int = 5,
    batch_size: int = 64,
    lr: float = 1e-3,
    seed: int = 0,
) -> List[float]:
    """
    Train the temporal and graph scorers with class-weighted binary cross-entropy.

    Returns the mean training loss per epoch.
    """
    torch.manual_seed(seed)
    windows, labels = _windows(analyzer, dataset)
    edge_index = dataset.edge_index

    positives = labels.sum()
    pos_weight = (labels.numel() - positives) / positives.clamp(min=1.0)
    optimizer = torch.optim.Adam(analyzer.parameters(), lr=lr)

    history = []
    analyzer.train()
    for epoch in range(epochs):
        order = torch.randperm(len(windows))
        total, batches = 0.0, 0
        for start in range(0, len(order), batch_size):
            idx = order[start : start + batch_size]
            _, _, logits = analyzer.score_windows(windows[idx], edge_index)
            loss = F.binary_cross_entropy_with_logits(logits, labels[idx], pos_weight=pos_weight)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            total += loss.item()
            batches += 1
        history.append(total / max(batches, 1))
        logger.info("epoch %d/%d  loss %.4f", epoch + 1, epochs, history[-1])
    analyzer.eval()
    return history


@torch.no_grad()
def evaluate(
    analyzer: DependencyGraphAnalyzer, dataset: Dataset, threshold: float = 0.5
) -> Dict[str, float]:
    """Per-service, per-time-step detection metrics on ``dataset``."""
    analyzer.eval()
    windows, labels = _windows(analyzer, dataset)
    probs = []
    for start in range(0, len(windows), 256):
        _, _, logits = analyzer.score_windows(windows[start : start + 256], dataset.edge_index)
        probs.append(torch.sigmoid(logits))
    p = torch.cat(probs).flatten().numpy()
    y = labels.flatten().numpy().astype(bool)
    pred = p >= threshold

    tp = int((pred & y).sum())
    fp = int((pred & ~y).sum())
    fn = int((~pred & y).sum())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "auroc": _auroc(p, y),
        "positive_rate": float(y.mean()),
        "samples": int(y.size),
    }


def _auroc(scores: np.ndarray, labels: np.ndarray) -> float:
    """Area under the ROC curve via the rank-sum formulation (no sklearn needed)."""
    n_pos, n_neg = int(labels.sum()), int((~labels).sum())
    if n_pos == 0 or n_neg == 0:
        return float("nan")
    order = scores.argsort()
    ranks = np.empty(len(scores))
    ranks[order] = np.arange(1, len(scores) + 1)
    return float((ranks[labels].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg))


def save_checkpoint(
    analyzer: DependencyGraphAnalyzer,
    path: Union[str, Path],
    dataset: Dataset,
    metrics: Optional[Dict[str, float]] = None,
) -> Path:
    """Save weights plus everything needed to rebuild the analyzer for inference."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(
        {
            "version": CHECKPOINT_VERSION,
            "state_dict": analyzer.state_dict(),
            "config": {
                "num_nodes": analyzer.num_nodes,
                "input_dim": analyzer.input_dim,
                "window_size": analyzer.window_size,
                "hidden_dim": analyzer.scorer.in_features,
                "alpha": analyzer.alpha,
                "use_specialized_gat": analyzer.use_specialized_gat,
            },
            "features": dataset.features,
            "services": dataset.services,
            "edges": dataset.edges,
            "metrics": metrics or {},
        },
        path,
    )
    return path


def load_checkpoint(path: Union[str, Path], **overrides) -> tuple:
    """
    Rebuild an analyzer from :func:`save_checkpoint` output.

    Returns ``(analyzer, info)`` where ``info`` holds the features, services, edges and
    evaluation metrics stored with the weights. ``overrides`` are passed to the
    analyzer constructor (for example ``auto_remediate``).
    """
    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    if checkpoint.get("version") != CHECKPOINT_VERSION:
        raise ValueError(f"Unsupported checkpoint version: {checkpoint.get('version')}")
    analyzer = DependencyGraphAnalyzer(**{**checkpoint["config"], **overrides})
    analyzer.load_state_dict(checkpoint["state_dict"])
    analyzer.eval()
    info = {k: checkpoint[k] for k in ("features", "services", "edges", "metrics")}
    return analyzer, info
