# tests/benchmark/test_performance.py
import pytest
import time
import numpy as np
from dos_sentinel.core.simulation import MicroserviceSimulator
from dos_sentinel.core.causal.pc_algorithm import PCAlgorithm

@pytest.mark.benchmark
def test_simulation_throughput(benchmark):
    """Benchmark the throughput of the simulation."""
    sim = MicroserviceSimulator(num_services=20)
    
    def run_simulation():
        for _ in range(1000):
            sim.process_request("web")
            
    # Run benchmark
    benchmark(run_simulation)
    
    # Verify we processed all requests
    assert sim.metrics["total_requests"] == 1000

@pytest.mark.benchmark
def test_pc_algorithm_scaling(benchmark):
    """Benchmark PC algorithm with different numbers of variables."""
    def run_pc_algorithm(n_vars):
        data = np.random.randn(1000, n_vars)
        pc = PCAlgorithm()
        return pc.fit(data)
    
    # Test with different numbers of variables
    for n_vars in [10, 20, 50]:
        result = benchmark.pedantic(
            run_pc_algorithm,
            args=(n_vars,),
            rounds=5,
            iterations=3
        )
        print(f"n_vars={n_vars}, time={result.wall_time:.2f}s")

def test_alert_manager_latency(benchmark):
    """Benchmark alert manager latency under load."""
    alert_manager = AlertManager()
    
    # Register a simple notification channel
    def mock_notification(alert):
        time.sleep(0.001)  # Simulate some processing time
        
    alert_manager.register_notification_channel("mock", mock_notification)
    
    # Benchmark alert generation
    def generate_alerts(n=1000):
        for i in range(n):
            alert_manager.add_alert(
                name=f"test_alert_{i % 10}",
                severity="warning",
                message=f"Test alert {i}",
                metadata={"iteration": i}
            )
            
    benchmark(generate_alerts)