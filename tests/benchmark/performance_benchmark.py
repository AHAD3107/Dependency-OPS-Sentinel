"""Manual end-to-end benchmark helper for DependencyGraphAnalyzer (not collected by pytest)."""
import time
from datetime import datetime
import numpy as np
from typing import Dict, List, Tuple
import torch
from dos_sentinel.core.simulation import MicroserviceSimulator

class PerformanceBenchmark:
    """Benchmarking for the DOS system."""
    
    def __init__(self, analyzer):
        self.analyzer = analyzer
        self.simulator = MicroserviceSimulator(num_services=50)
        self.results = {
            'detection_latency': [],
            'rca_accuracy': [],
            'memory_usage': [],
            'cpu_usage': []
        }
    
    def run_detection_benchmark(self, num_iterations: int = 100) -> Dict:
        """Benchmark anomaly detection latency."""
        print("Running detection latency benchmark...")
        for _ in range(num_iterations):
            # Generate test data
            metrics = self.simulator.generate_metrics(datetime.utcnow())
            x = torch.randn(50, 10)  # Mock input data
            
            # Time the forward pass
            start = time.perf_counter()
            with torch.no_grad():
                _ = self.analyzer(x, edge_index=None)  # edge_index not used in this test
            latency = (time.perf_counter() - start) * 1000  # ms
            
            self.results['detection_latency'].append(latency)
        
        return self._summarize_benchmark('detection_latency')
    
    def run_rca_benchmark(self, num_incidents: int = 20) -> Dict:
        """Benchmark root cause analysis accuracy."""
        print("Running RCA accuracy benchmark...")
        correct = 0
        
        for _ in range(num_incidents):
            # Inject an incident
            incident = self.simulator.inject_incident(
                incident_type='latency',
                duration=300
            )
            root_service = incident['services'][0]
            
            # Generate metrics during incident
            metrics = []
            for _ in range(10):  # 10 time steps
                metrics.append(self.simulator.generate_metrics(datetime.utcnow()))
            
            # Convert to model input
            x = torch.randn(50, 10)  # Mock input data
            edge_index = torch.tensor(list(self.simulator.dependency_graph.edges)).t()
            
            # Get root causes
            with torch.no_grad():
                result = self.analyzer(x, edge_index)
                root_causes = result.get('root_causes', [])
                
                # Check if correct root cause is in top 3
                if root_causes and any(rc[0] == root_service for rc in root_causes[:3]):
                    correct += 1
            
            # Clean up
            incident['resolved'] = True
        
        accuracy = correct / num_incidents
        self.results['rca_accuracy'].append(accuracy)
        
        return {
            'accuracy': accuracy,
            'num_incidents': num_incidents,
            'correct': correct
        }
    
    def run_memory_benchmark(self) -> Dict:
        """Benchmark memory usage."""
        import psutil
        import os
        import torch
        
        process = psutil.Process(os.getpid())
        
        # Baseline memory
        baseline_mem = process.memory_info().rss / (1024 ** 2)  # MB
        
        # Allocate some tensors
        large_tensor = torch.randn(1000, 1000)
        
        # Memory after allocation
        current_mem = process.memory_info().rss / (1024 ** 2)
        delta = current_mem - baseline_mem
        
        self.results['memory_usage'].append(delta)
        
        return {
            'baseline_mb': baseline_mem,
            'current_mb': current_mem,
            'delta_mb': delta
        }
    
    def _summarize_benchmark(self, metric: str) -> Dict:
        data = self.results[metric]
        return {
            'min': min(data),
            'max': max(data),
            'mean': np.mean(data),
            'median': np.median(data),
            'p95': np.percentile(data, 95),
            'p99': np.percentile(data, 99)
        }
    
    def run_all_benchmarks(self) -> Dict:
        """Run all benchmarks and return results."""
        return {
            'detection_latency': self.run_detection_benchmark(),
            'rca_accuracy': self.run_rca_benchmark(),
            'memory_usage': self.run_memory_benchmark()
        }