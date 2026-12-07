import numpy as np
import pytest
import torch

from dos_sentinel.core.analyzer import DependencyGraphAnalyzer, ImpactAnalyzer, TemporalAnalyzer


def test_dependency_graph_analyzer_initialization():
    """Test that the dependency graph analyzer initializes correctly."""
    num_nodes = 5
    input_dim = 10
    analyzer = DependencyGraphAnalyzer(num_nodes=num_nodes, input_dim=input_dim)

    # Check that all expected layers are initialized (actual implementation)
    assert hasattr(analyzer, "gat1"), "Missing gat1 (GATv2Conv layer)"
    assert hasattr(analyzer, "gat2"), "Missing gat2 (GATv2Conv layer)"
    assert hasattr(analyzer, "scorer"), "Missing scorer (output layer)"
    assert hasattr(analyzer, "temporal_analyzer"), "Missing temporal_analyzer"
    assert hasattr(analyzer, "thresholder"), "Missing thresholder (AdaptiveThreshold)"
    assert hasattr(analyzer, "pc_algorithm"), "Missing pc_algorithm (PCAlgorithm)"
    assert hasattr(analyzer, "remediation_manager"), "Missing remediation_manager"

    # Test forward pass with dummy data
    x = torch.randn(num_nodes, input_dim)  # 5 nodes with input_dim features
    edge_index = torch.tensor([[0, 1, 2, 3], [1, 2, 3, 4]], dtype=torch.long)  # Simple chain graph

    # Forward pass returns a dictionary
    result = analyzer(x, edge_index)

    # Check that result is a dictionary with expected keys
    assert isinstance(result, dict), "Forward pass should return a dictionary"
    assert "scores" in result, "Result should contain 'scores' key"
    assert "temporal_scores" in result, "Result should contain 'temporal_scores' key"
    assert "graph_scores" in result, "Result should contain 'graph_scores' key"
    assert "is_anomaly" in result, "Result should contain 'is_anomaly' key"

    # Check output shapes
    scores = result["scores"]
    assert scores.shape[0] == num_nodes, f"Expected {num_nodes} scores, got {scores.shape[0]}"

    # Check that scores are valid tensors
    assert torch.is_tensor(scores), "Scores should be a tensor"
    assert not torch.isnan(scores).any(), "Scores should not contain NaN values"


def test_temporal_analyzer():
    """Test the temporal analyzer with LSTM and attention."""
    seq_len = 10
    input_dim = 5
    batch_size = 3

    analyzer = TemporalAnalyzer(input_dim=input_dim)

    # Test forward pass
    x = torch.randn(batch_size, seq_len, input_dim)
    scores = analyzer(x)

    # Check output shape - TemporalAnalyzer returns only the last time step score
    assert scores.shape == (batch_size,), f"Expected shape ({batch_size},), got {scores.shape}"

    # Check that scores are valid tensors
    assert torch.is_tensor(scores), "Scores should be a tensor"
    assert not torch.isnan(scores).any(), "Scores should not contain NaN values"

    # Test that the model can handle different sequence lengths
    x = torch.randn(batch_size, seq_len * 2, input_dim)
    scores = analyzer(x)
    assert scores.shape == (batch_size,), f"Expected shape ({batch_size},), got {scores.shape}"

    # Test with different batch size
    x = torch.randn(1, seq_len, input_dim)
    scores = analyzer(x)
    assert scores.shape == (1,), f"Expected shape (1,), got {scores.shape}"


def test_impact_analyzer():
    """Test the impact analyzer's scoring and recommendations."""
    analyzer = ImpactAnalyzer()

    # Test with critical severity
    result = analyzer.analyze_impact(
        anomaly_scores=np.array([0.95]),
        root_cause_probs=np.array([0.9]),
        metadata={
            "component": "payment-service",
            "can_rollback": True,
            "has_redundancy": True,
            "timestamp": "2023-01-01T00:00:00Z",
        },
    )

    assert result["severity"] == "critical"
    assert result["anomaly_score"] == 0.95
    assert "rollback" in " ".join(result["recommendations"]).lower()

    # Test with low severity
    result = analyzer.analyze_impact(
        anomaly_scores=np.array([0.2]),
        root_cause_probs=np.array([0.3]),
        metadata={"component": "analytics-service", "timestamp": "2023-01-01T00:00:00Z"},
    )

    assert result["severity"] == "low"
    assert len(result["recommendations"]) == 0  # No recommendations for low severity


@pytest.mark.parametrize(
    "anomaly_score,expected_severity",
    [(0.95, "critical"), (0.8, "high"), (0.6, "medium"), (0.2, "low")],
)
def test_impact_analyzer_severity_thresholds(anomaly_score, expected_severity):
    """Test that severity thresholds are applied correctly."""
    analyzer = ImpactAnalyzer()
    result = analyzer.analyze_impact(
        anomaly_scores=np.array([anomaly_score]),
        root_cause_probs=np.array([0.5]),
        metadata={"timestamp": "2023-01-01T00:00:00Z"},
    )
    assert result["severity"] == expected_severity


def test_impact_analyzer_with_multiple_anomalies():
    """Test that the analyzer handles multiple anomaly scores correctly."""
    analyzer = ImpactAnalyzer()

    # Should pick the highest severity
    result = analyzer.analyze_impact(
        anomaly_scores=np.array([0.4, 0.9, 0.2]),
        root_cause_probs=np.array([0.3, 0.8, 0.1]),
        metadata={"component": "multi-service", "timestamp": "2023-01-01T00:00:00Z"},
    )

    assert result["severity"] == "critical"  # Because of the 0.9 score
    assert result["anomaly_score"] == 0.9  # Should be the max score


def test_dependency_graph_analyzer_full_pipeline():
    """
    Run many steps through forward() with no mocking, so the threshold, root cause
    analysis and PC algorithm paths all execute (regression test: they used to crash
    after the second call).
    """
    torch.manual_seed(0)
    num_nodes, input_dim = 5, 4
    analyzer = DependencyGraphAnalyzer(num_nodes=num_nodes, input_dim=input_dim, hidden_dim=16)
    analyzer.eval()
    edge_index = torch.tensor([[0, 1, 2, 3], [1, 2, 3, 4]], dtype=torch.long)

    thresholds = []
    with torch.no_grad():
        for step in range(40):
            x = torch.rand(num_nodes, input_dim)
            if step >= 30:
                x[2] += 5.0  # inject a spike into one service
            result = analyzer(x, edge_index)
            thresholds.append(result["threshold"])

            assert result["scores"].shape == (num_nodes,)
            assert result["is_anomaly"].dtype == torch.bool
            if result["is_anomaly"].any():
                assert result["root_causes"], "flagged anomalies must get root causes"
            for node, score in result["root_causes"]:
                assert 0 <= node < num_nodes, "root cause must be a real service index"
                assert np.isfinite(score)

    # Nothing is flagged during the thresholder's warm-up, then a finite threshold applies
    assert thresholds[2] == float("inf")
    assert np.isfinite(thresholds[-1])


def test_deployment_metadata_relaxes_threshold():
    """metadata={'is_deployment': True} is accepted and raises the threshold."""
    torch.manual_seed(0)
    edge_index = torch.tensor([[0, 1], [1, 2]], dtype=torch.long)
    normal = DependencyGraphAnalyzer(num_nodes=3, input_dim=4, hidden_dim=8).eval()
    deploying = DependencyGraphAnalyzer(num_nodes=3, input_dim=4, hidden_dim=8).eval()
    deploying.load_state_dict(normal.state_dict())

    inputs = [torch.rand(3, 4) for _ in range(15)]
    with torch.no_grad():
        for x in inputs[:-1]:
            normal(x, edge_index)
            deploying(x, edge_index)
        base = normal(inputs[-1], edge_index)["threshold"]
        relaxed = deploying(inputs[-1], edge_index, metadata={"is_deployment": True})["threshold"]
    assert relaxed > base
