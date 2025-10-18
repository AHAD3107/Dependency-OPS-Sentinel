import numpy as np
from collections import deque
from datetime import datetime
from typing import Deque, Optional, Dict, Any
import logging

class AdaptiveThreshold:
    """
    Implements adaptive thresholding using Median Absolute Deviation (MAD) with time-based adjustments.
    
    The threshold is calculated as:
    τ_t(v) = μ_t + λ · MAD_t · f(context_t)
    
    Where:
    - μ_t = median(S_{t-k:t-1}) is the rolling median
    - MAD_t = median(|S_i - μ_t|) is the Median Absolute Deviation
    - f(context_t) adjusts for time-of-day, day-of-week, deployments
    - λ is a sensitivity parameter (typically 3-5)
    """
    
    def __init__(self, window_size: int = 24*60//5,  # 24 hours of 5-minute intervals
                 lambda_param: float = 4.0,
                 min_data_points: int = 10):
        """
        Initialize the adaptive threshold calculator.
        
        Args:
            window_size: Number of historical points to consider
            lambda_param: Sensitivity parameter (higher = more sensitive)
            min_data_points: Minimum points needed before calculating thresholds
        """
        self.window_size = window_size
        self.lambda_param = lambda_param
        self.min_data_points = min(min_data_points, 3)  # Need at least 3 for MAD
        self.history: Deque[float] = deque(maxlen=window_size)
        self.logger = logging.getLogger(__name__)
        
    def _time_based_factor(self, timestamp: datetime) -> float:
        """
        Calculate time-based adjustment factor.
        
        Args:
            timestamp: Current timestamp for context
            
        Returns:
            float: Multiplier based on time patterns
        """
        hour = timestamp.hour
        day = timestamp.weekday()
        
        # Higher thresholds during business hours
        if 9 <= hour < 17 and day < 5:  # Weekday business hours
            return 1.2
        # Lower thresholds at night
        elif 0 <= hour < 6:
            return 0.8
        return 1.0
        
    def _get_deployment_factor(self, metadata: Optional[Dict[str, Any]] = None) -> float:
        """
        Adjust threshold based on deployment status.
        
        Args:
            metadata: Optional metadata about current system state
            
        Returns:
            float: Deployment-based adjustment factor
        """
        if metadata and metadata.get('is_deploying', False):
            return 1.5  # Be more permissive during deployments
        return 1.0
        
    def update(self, score: float, 
               timestamp: Optional[datetime] = None,
               metadata: Optional[Dict[str, Any]] = None) -> float:
        """
        Update threshold with new score and return current threshold.
        
        Args:
            score: Current anomaly score
            timestamp: Timestamp of the score
            metadata: Additional context (e.g., deployment status)
            
        Returns:
            float: Updated threshold
        """
        if timestamp is None:
            timestamp = datetime.now()
            
        self.history.append(score)
        
        # Not enough data yet - use default threshold
        if len(self.history) < self.min_data_points:
            return 0.85  # Default threshold
            
        # Calculate rolling median
        history_array = np.array(self.history)
        median = float(np.median(history_array))
        
        # Calculate MAD (Median Absolute Deviation)
        deviations = np.abs(history_array - median)
        mad = float(np.median(deviations))
        
        # Small constant to avoid division by zero
        mad = max(mad, 1e-6)
        
        # Calculate adjustment factors
        time_factor = self._time_based_factor(timestamp)
        deploy_factor = self._get_deployment_factor(metadata)
        
        # Combine factors (multiplicative)
        context_factor = time_factor * deploy_factor
        
        # Calculate final threshold
        threshold = median + self.lambda_param * mad * context_factor
        
        self.logger.debug(
            f"Adaptive threshold - Score: {score:.4f}, "
            f"Median: {median:.4f}, MAD: {mad:.4f}, "
            f"Context Factor: {context_factor:.2f}, "
            f"Threshold: {threshold:.4f}"
        )
        
        return threshold

    def get_current_stats(self) -> Dict[str, float]:
        """Get current statistics for monitoring."""
        if not self.history:
            return {
                'median': 0.0,
                'mad': 0.0,
                'threshold': 0.85,
                'history_size': 0
            }
            
        history = np.array(self.history)
        median = float(np.median(history))
        mad = float(np.median(np.abs(history - median)))
        threshold = median + self.lambda_param * mad
        
        return {
            'median': median,
            'mad': mad,
            'threshold': threshold,
            'history_size': len(self.history)
        }