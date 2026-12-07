# src/dos_sentinel/core/__init__.py
# Core components
from .analyzer import (
    DependencyGraphAnalyzer,
    ImpactAnalyzer,
    PCAlgorithm,
    RemediationManager,
    TemporalAnalyzer,
)
from .thresholding.adaptive_threshold import AdaptiveThreshold

# Optional imports - only import if they exist
try:
    from .rca.advanced_rca import RootCauseAnalyzer
except ImportError:
    RootCauseAnalyzer = None

try:
    from .simulation import MicroserviceSimulator
except ImportError:
    MicroserviceSimulator = None

try:
    from .benchmark import PerformanceBenchmark
except ImportError:
    PerformanceBenchmark = None

__all__ = [
    # Core exports
    "AdaptiveThreshold",
    "DependencyGraphAnalyzer",
    "TemporalAnalyzer",
    "PCAlgorithm",
    "RemediationManager",
    "ImpactAnalyzer",
]

# Add optional exports if available
if RootCauseAnalyzer is not None:
    __all__.append("RootCauseAnalyzer")
if MicroserviceSimulator is not None:
    __all__.append("MicroserviceSimulator")
if PerformanceBenchmark is not None:
    __all__.append("PerformanceBenchmark")
