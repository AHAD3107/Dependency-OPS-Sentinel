# tests/chaos/test_cascading_failures.py
import pytest
from dos_sentinel.core.simulation import MicroserviceSimulator, ServiceType, FailureMode
from dos_sentinel.core.alerting.alert_manager import AlertManager
import time

@pytest.fixture
def setup_simulator():
    return MicroserviceSimulator(num_services=5)

def test_cascading_failure(setup_simulator):
    """Test that a failure in one service can cascade to dependent services."""
    sim = setup_simulator
    alert_manager = AlertManager()
    
    # Inject failure in a random service
    failed_service = random.choice(list(sim.services.values()))
    failed_service.health = 0.0  # Complete failure
    
    # Simulate traffic
    affected_services = set()
    for _ in range(100):  # Simulate 100 requests
        try:
            sim.process_request("web")  # Start from web service
        except Exception as e:
            # Track which services were affected by the failure
            affected_services.add(str(e).split()[-1])  # Extract service name
            
    # Verify that dependent services were affected
    assert len(affected_services) > 1, "Failure did not cascade to dependent services"
    
    # Verify alerts were generated
    assert len(alert_manager.alerts) >= 1, "No alerts were generated for the failure"

def test_alert_suppression():
    """Test that alert suppression works as expected."""
    alert_manager = AlertManager()
    
    # Add a suppression rule for test alerts during this test
    alert_manager.add_suppression_rule(
        name="test_alert",
        conditions={"test": True},
        until=datetime.now() + timedelta(minutes=5)
    )
    
    # Try to add an alert that should be suppressed
    alert = alert_manager.add_alert(
        name="test_alert",
        severity="warning",
        message="This should be suppressed",
        metadata={"test": True}
    )
    
    assert alert is None, "Alert was not suppressed as expected"
    
    # Add a different alert that shouldn't be suppressed
    alert = alert_manager.add_alert(
        name="test_alert",
        severity="warning",
        message="This should not be suppressed",
        metadata={"test": False}
    )
    
    assert alert is not None, "Valid alert was incorrectly suppressed"

def test_model_drift_detection():
    """Test that model drift is detected and triggers retraining."""
    # Setup model and monitor
    model = ...  # Your model here
    reference_data = ...  # Reference dataset
    monitor = ModelMonitor(
        model=model,
        reference_data=reference_data,
        target_column="target"
    )
    
    # Create drifted data
    drifted_data = reference_data.copy()
    drifted_data["feature1"] = drifted_data["feature1"] * 1.5  # Introduce drift
    
    # Check for drift
    drift_detected, _ = monitor.check_drift(drifted_data)
    
    assert drift_detected, "Drift was not detected in the data"