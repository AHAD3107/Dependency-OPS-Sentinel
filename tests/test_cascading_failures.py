"""Failure injection, alert suppression and model drift tests."""

from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression

from dos_sentinel.core.alerting.alert_manager import AlertManager
from dos_sentinel.core.model_monitor import ModelMonitor
from dos_sentinel.core.simulation import FailureMode, MicroserviceSimulator


@pytest.fixture
def sim():
    return MicroserviceSimulator(num_services=10, seed=42)


def _dependency_pair(sim):
    """Return (dependent_service, dependency) for some edge in the service graph."""
    for name, service in sim.service_registry.items():
        if service.dependencies:
            return name, service.dependencies[0]
    pytest.fail("simulator generated no dependencies")


def test_injected_failure_is_visible_to_dependents(sim):
    """A failure in one service shows up in the health of services that depend on it."""
    dependent, dependency = _dependency_pair(sim)

    assert sim.inject_failure(dependency, FailureMode.CASCADING_FAILURE, timedelta(minutes=5))

    assert sim.get_service_health(dependency)["status"] == "degraded"
    dep_status = {
        d["name"]: d["status"] for d in sim.get_service_health(dependent)["dependencies_status"]
    }
    assert dep_status[dependency] == "degraded"

    system = sim.get_system_health()
    assert system["healthy_services"] == system["total_services"] - 1


def test_inject_failure_rejects_unknown_service(sim):
    assert sim.inject_failure("no-such-service", FailureMode.ERROR_RATE) is False


def test_alert_suppression():
    """Alerts matching an active suppression rule are dropped; others are kept."""
    alert_manager = AlertManager()
    alert_manager.add_suppression_rule(
        name="test_alert",
        conditions={"test": True},
        until=datetime.now() + timedelta(minutes=5),
    )

    suppressed = alert_manager.add_alert(
        name="test_alert",
        severity="warning",
        message="This should be suppressed",
        metadata={"test": True},
    )
    assert suppressed is None, "Alert was not suppressed as expected"

    kept = alert_manager.add_alert(
        name="test_alert",
        severity="warning",
        message="This should not be suppressed",
        metadata={"test": False},
    )
    assert kept is not None, "Valid alert was incorrectly suppressed"


def _dataset(rng, n=400, shift=0.0):
    x1 = rng.normal(0, 1, n) + shift
    x2 = rng.normal(0, 1, n)
    y = (x1 + x2 > shift).astype(int)
    return pd.DataFrame({"feature1": x1, "feature2": x2, "target": y})


def test_model_drift_detection():
    """Shifting a feature's distribution is reported as drift; identical data is not."""
    rng = np.random.default_rng(0)
    reference = _dataset(rng)
    model = LogisticRegression().fit(reference[["feature1", "feature2"]], reference["target"])
    monitor = ModelMonitor(model=model, reference_data=reference, target_column="target")

    no_drift, score_same = monitor.check_drift(reference.copy())
    assert not no_drift
    assert score_same == pytest.approx(0.0)

    drifted = reference.copy()
    drifted["feature1"] = drifted["feature1"] + 3.0
    drift_detected, score = monitor.check_drift(drifted)
    assert drift_detected, "Drift was not detected in the data"
    assert score > monitor.drift_threshold


def test_generate_metrics_survives_incidents(sim):
    """Spontaneous incidents must not crash metric generation (regression test)."""
    for service in sim.service_registry.values():
        service.failure_rate = 1.0  # force an incident on every service
    metrics = sim.generate_metrics(datetime(2025, 1, 6, 12, 0))
    assert metrics
    assert sim.active_incidents
