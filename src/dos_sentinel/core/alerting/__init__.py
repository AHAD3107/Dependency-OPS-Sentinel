"""
Alerting module for Dependency Ops Sentinel.

Provides alert management, deduplication, suppression, and notification delivery.
"""

from .alert_manager import Alert, AlertManager
from .notifiers import EmailNotifier, PagerDutyNotifier, SlackNotifier, create_notifier

__all__ = [
    "AlertManager",
    "Alert",
    "EmailNotifier",
    "SlackNotifier",
    "PagerDutyNotifier",
    "create_notifier",
]
