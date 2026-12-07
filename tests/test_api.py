import json
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from dos_sentinel.api.app import app, data_manager

# Create a test client
client = TestClient(app)

# Test data
TEST_ANALYSIS_REQUEST = {
    "metrics": {
        "gateway": {
            "rps": 900,
            "error_rate": 0.01,
            "latency_ms": 40,
            "cpu_usage": 30,
            "memory_usage": 40,
        },
        "orders": {
            "rps": 120,
            "error_rate": 0.15,
            "latency_ms": 450,
            "cpu_usage": 90,
            "memory_usage": 85,
        },
    },
    "edges": [["gateway", "orders"]],
    "metadata": {"environment": "production"},
}

# Mock data for data collection
MOCK_COLLECTED_METRICS = {
    "kubernetes": [
        {
            "source": "kubernetes",
            "component_type": "pod",
            "component_id": "default/test-pod-1",
            "metrics": {
                "cpu_usage": 0.6,
                "memory_usage": 150,
                "status": "Running",
                "restart_count": 0,
            },
            "metadata": {
                "namespace": "default",
                "pod_name": "test-pod-1",
                "timestamp": "2023-01-01T00:00:00Z",
            },
        }
    ],
    "aws_metrics": [
        {
            "source": "aws_cloud",
            "component_type": "cloud_instance",
            "component_id": "aws:us-east-1:i-12345678",
            "metrics": {"CPUUtilization": 55.0, "NetworkIn": 1024, "NetworkOut": 2048},
            "metadata": {
                "instance_id": "i-12345678",
                "instance_type": "t3.medium",
                "region": "us-east-1",
                "status": "running",
                "timestamp": "2023-01-01T00:00:00Z",
            },
        }
    ],
}


def test_health_check():
    """Test the health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "version" in data
    assert "timestamp" in data


@pytest.mark.asyncio
async def test_analyze_endpoint():
    """A valid snapshot returns per-service scores and the response contract."""
    response = client.post("/analyze", json=TEST_ANALYSIS_REQUEST)

    assert response.status_code == 200
    data = response.json()
    for key in (
        "model_trained",
        "warming_up",
        "threshold",
        "services",
        "root_causes",
        "severity",
        "recommendations",
        "timestamp",
    ):
        assert key in data
    assert [s["name"] for s in data["services"]] == ["gateway", "orders"]
    assert all(0.0 <= s["anomaly_score"] <= 1.0 for s in data["services"])
    # First snapshot for this graph: not enough history to flag anything yet
    assert data["warming_up"] is True
    assert not any(s["is_anomaly"] for s in data["services"])


@pytest.mark.asyncio
async def test_analyze_endpoint_invalid_request():
    """Malformed snapshots are rejected with 422."""
    # Missing metrics
    assert client.post("/analyze", json={"edges": []}).status_code == 422
    # Old single-component format is no longer accepted
    old = {"component_id": "x", "metrics": {"cpu_usage": 0.9}}
    assert client.post("/analyze", json=old).status_code == 422
    # A service missing a required metric
    bad = {"metrics": {"a": {"rps": 1, "error_rate": 0, "latency_ms": 1, "cpu_usage": 1}}}
    assert client.post("/analyze", json=bad).status_code == 422
    # Service names with characters that could forge log lines
    newline = {"metrics": {"a\nFAKE LOG LINE": TEST_ANALYSIS_REQUEST["metrics"]["gateway"]}}
    assert client.post("/analyze", json=newline).status_code == 422
    # Edges that reference unknown services
    unknown = {**TEST_ANALYSIS_REQUEST, "edges": [["gateway", "nope"]]}
    response = client.post("/analyze", json=unknown)
    assert response.status_code == 422
    assert "nope" in response.text


@pytest.mark.asyncio
async def test_collect_metrics_endpoint():
    """Test the collect metrics endpoint."""
    # Mock the data manager's collect_data method
    with patch.object(data_manager, "collect_data") as mock_collect:
        # Setup mock return value
        mock_collect.return_value = MOCK_COLLECTED_METRICS

        # Make the request
        response = client.get("/collect-metrics")

        # Verify the response
        assert response.status_code == 200
        data = response.json()

        # Check the response structure
        assert data["status"] == "success"
        assert "data" in data
        assert "kubernetes" in data["data"]
        assert "aws_metrics" in data["data"]

        # Check the data structure
        k8s_data = data["data"]["kubernetes"]
        assert len(k8s_data) == 1
        assert k8s_data[0]["component_type"] == "pod"

        aws_data = data["data"]["aws_metrics"]
        assert len(aws_data) == 1
        assert aws_data[0]["source"] == "aws_cloud"


@pytest.mark.asyncio
async def test_collect_metrics_error_handling():
    """Test error handling in the collect metrics endpoint."""
    # Mock the data manager's collect_data method to raise an exception
    with patch.object(data_manager, "collect_data") as mock_collect:
        mock_collect.side_effect = Exception("Test error")

        # Make the request
        response = client.get("/collect-metrics")

        # Verify the error response
        assert response.status_code == 500
        data = response.json()
        assert "detail" in data
        # Internal exception messages must not leak to clients
        assert "Test error" not in data["detail"]
