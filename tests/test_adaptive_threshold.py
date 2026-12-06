import pytest
from datetime import datetime, timedelta
from dos_sentinel.core.thresholding.adaptive_threshold import AdaptiveThreshold

def test_adaptive_threshold_basic():
    """Test basic threshold calculation."""
    thresholder = AdaptiveThreshold(window_size=10, lambda_param=3.0)
    
    # Add some test data
    for score in [0.1, 0.2, 0.15, 0.18, 0.25]:
        threshold = thresholder.update(score)
    
    # Should have a reasonable threshold above the median
    assert 0.25 < threshold < 0.5

def test_time_based_adjustment():
    """Test time-based threshold adjustment."""
    # Business hours
    biz_hours = datetime(2023, 1, 2, 10, 0)  # Monday 10am
    # Weekend
    weekend = datetime(2023, 1, 1, 10, 0)    # Sunday 10am
    
    thresholder = AdaptiveThreshold()
    
    # Business hours should have higher threshold
    biz_threshold = thresholder.update(0.5, timestamp=biz_hours)
    weekend_threshold = thresholder.update(0.5, timestamp=weekend)
    
    assert biz_threshold > weekend_threshold

def test_deployment_adjustment():
    """Test deployment-based threshold adjustment."""
    thresholder = AdaptiveThreshold()
    
    # Normal operation
    normal_threshold = thresholder.update(0.5, metadata={'is_deploying': False})
    # During deployment
    deploy_threshold = thresholder.update(0.5, metadata={'is_deploying': True})
    
    assert deploy_threshold > normal_threshold

def test_mad_calculation():
    """Test MAD calculation with known values."""
    thresholder = AdaptiveThreshold(window_size=100, lambda_param=3.0)
    
    # Add some test data with a clear outlier
    for _ in range(10):
        thresholder.update(0.1)
    thresholder.update(0.9)  # Outlier
    
    # The MAD should be robust to the single outlier
    stats = thresholder.get_current_stats()
    assert 0.0 < stats['mad'] < 0.2