"""
Alerting module for Dependency Ops Sentinel.

Provides alert management, deduplication, suppression, and notification delivery.
"""

from .alert_manager import AlertManager, Alert
from .notifiers import EmailNotifier, SlackNotifier, PagerDutyNotifier, create_notifier

__all__ = [
    'AlertManager',
    'Alert',
    'EmailNotifier',
    'SlackNotifier',
    'PagerDutyNotifier',
    'create_notifier',
]
