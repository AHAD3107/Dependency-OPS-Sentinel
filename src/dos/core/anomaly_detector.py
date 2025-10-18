import torch
from typing import Dict, List, Optional, Tuple
import numpy as np
from collections import deque
from datetime import datetime

class AnomalyDetector:
    """
    Implements Algorithm 1: Real-time Anomaly Detection with adaptive thresholding.
    """
    
    def __init__(self, window_size: int = 60, alpha: float = 0.7):
        """
        Initialize the anomaly detector.
        
        Args:
            window_size: Size of the sliding window for metrics
            alpha: Weight for combining temporal and graph scores (0-1)
        """
        self.window_size = window_size
        self.alpha = alpha
        self.metrics_buffer = deque(maxlen=window_size)
        self.score_history = deque(maxlen=window_size)
        
    def update_metrics(self, metrics: np.ndarray):
        """Update the sliding window of metrics."""
        self.metrics_buffer.append(metrics)
        
    def detect(self, temporal_scores: np.ndarray, graph_scores: np.ndarray, 
              context: Optional[Dict] = None) -> Dict[str, np.ndarray]:
        """
        Detect anomalies using combined temporal and graph analysis.
        
        Implements Algorithm 1 from the paper.
        """
        # Combine scores (Algorithm 1, line 12)
        combined_scores = self.alpha * temporal_scores + (1 - self.alpha) * graph_scores
        self.score_history.append(combined_scores)
        
        # Get adaptive threshold
        threshold = self._compute_threshold(combined_scores, context or {})
        
        # Detect anomalies
        is_anomaly = combined_scores > threshold
        
        return {
            'scores': combined_scores,
            'threshold': threshold,
            'is_anomaly': is_anomaly
        }
    
    def _compute_threshold(self, scores: np.ndarray, context: Dict) -> float:
        """
        Compute adaptive threshold based on historical scores and context.
        """
        if not self.score_history:
            return np.percentile(scores, 99)  # Default threshold
            
        # Use historical scores to compute threshold
        historical_scores = np.array(self.score_history)
        threshold = np.percentile(historical_scores, 99)
        
        # Adjust based on context
        if context.get('is_deployment', False):
            threshold *= 1.5  # Be more permissive during deployments
            
        return threshold
