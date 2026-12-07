"""
Dependency Ops Sentinel - Signal Ingestion Module (Experimental)

This module handles the collection, validation, and processing of monitoring signals
from various sources. It provides a pluggable architecture for adding new data sources
and processing pipelines.

⚠️ Status: Experimental - API may change in future releases
"""

from dos_sentinel import __version__  # noqa: F401  (single source of truth)

__status__ = "experimental"

from .processors.base import Processor
from .schemas import Log, Metric, Signal, Trace
from .sources.base import DataSource

__all__ = ["DataSource", "Processor", "Signal", "Metric", "Log", "Trace"]
