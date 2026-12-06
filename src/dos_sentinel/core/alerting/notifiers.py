"""
Notification channels for alert delivery.

Supports email, Slack, PagerDuty, and other notification methods.
"""

import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Optional, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)


class EmailNotifier:
    """
    Email notification channel using SMTP.
    
    Sends formatted email alerts to configured recipients.
    """
    
    def __init__(
        self,
        smtp_host: str,
        smtp_port: int,
        smtp_user: str,
        smtp_password: str,
        from_email: str,
        to_emails: List[str],
        use_tls: bool = True
    ):
        """
        Initialize email notifier.
        
        Args:
            smtp_host: SMTP server hostname
            smtp_port: SMTP server port (usually 587 for TLS, 465 for SSL)
            smtp_user: SMTP username
            smtp_password: SMTP password
            from_email: Sender email address
            to_emails: List of recipient email addresses
            use_tls: Whether to use TLS encryption
        """
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.smtp_user = smtp_user
        self.smtp_password = smtp_password
        self.from_email = from_email
        self.to_emails = to_emails
        self.use_tls = use_tls
        
    def send(self, alert) -> bool:
        """
        Send alert via email.
        
        Args:
            alert: Alert object to send
            
        Returns:
            bool: True if sent successfully, False otherwise
        """
        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = self._format_subject(alert)
            msg['From'] = self.from_email
            msg['To'] = ', '.join(self.to_emails)
            
            # Create plain text and HTML versions
            text_body = self._format_text_body(alert)
            html_body = self._format_html_body(alert)
            
            msg.attach(MIMEText(text_body, 'plain'))
            msg.attach(MIMEText(html_body, 'html'))
            
            # Send email
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                if self.use_tls:
                    server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)
                
            logger.info(f"Email alert sent successfully for {alert.name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email alert: {e}", exc_info=True)
            return False
    
    def _format_subject(self, alert) -> str:
        """Format email subject line."""
        severity_emoji = {
            'critical': '🔴',
            'high': '🟠',
            'medium': '🟡',
            'low': '🟢'
        }
        emoji = severity_emoji.get(alert.severity.lower(), '⚠️')
        return f"{emoji} [{alert.severity.upper()}] DOS Alert: {alert.name}"
    
    def _format_text_body(self, alert) -> str:
        """Format plain text email body."""
        lines = [
            f"Dependency Ops Sentinel Alert",
            f"=" * 50,
            f"",
            f"Alert Name: {alert.name}",
            f"Severity: {alert.severity.upper()}",
            f"Status: {alert.status}",
            f"Timestamp: {alert.timestamp.strftime('%Y-%m-%d %H:%M:%S UTC')}",
            f"",
            f"Message:",
            f"{alert.message}",
            f"",
        ]
        
        if alert.metadata:
            lines.append("Additional Information:")
            for key, value in alert.metadata.items():
                lines.append(f"  {key}: {value}")
            lines.append("")
        
        lines.extend([
            f"Alert ID: {alert.id}",
            f"Fingerprint: {alert.fingerprint}",
            f"",
            f"This is an automated alert from Dependency Ops Sentinel.",
        ])
        
        return "\n".join(lines)
    
    def _format_html_body(self, alert) -> str:
        """Format HTML email body."""
        severity_colors = {
            'critical': '#dc3545',
            'high': '#fd7e14',
            'medium': '#ffc107',
            'low': '#28a745'
        }
        color = severity_colors.get(alert.severity.lower(), '#6c757d')
        
        metadata_rows = ""
        if alert.metadata:
            for key, value in alert.metadata.items():
                metadata_rows += f"<tr><td><strong>{key}:</strong></td><td>{value}</td></tr>"
        
        html = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background-color: {color}; color: white; padding: 20px; border-radius: 5px 5px 0 0; }}
                .content {{ background-color: #f8f9fa; padding: 20px; border: 1px solid #dee2e6; border-top: none; }}
                .footer {{ background-color: #e9ecef; padding: 15px; border-radius: 0 0 5px 5px; font-size: 12px; color: #6c757d; }}
                table {{ width: 100%; border-collapse: collapse; margin: 15px 0; }}
                td {{ padding: 8px; }}
                .severity-badge {{ display: inline-block; padding: 5px 10px; border-radius: 3px; background-color: {color}; color: white; font-weight: bold; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h2>🚨 Dependency Ops Sentinel Alert</h2>
                </div>
                <div class="content">
                    <h3>{alert.name}</h3>
                    <p><span class="severity-badge">{alert.severity.upper()}</span></p>
                    
                    <table>
                        <tr><td><strong>Status:</strong></td><td>{alert.status}</td></tr>
                        <tr><td><strong>Timestamp:</strong></td><td>{alert.timestamp.strftime('%Y-%m-%d %H:%M:%S UTC')}</td></tr>
                    </table>
                    
                    <h4>Message:</h4>
                    <p style="background-color: white; padding: 15px; border-left: 4px solid {color};">
                        {alert.message}
                    </p>
                    
                    {f'<h4>Additional Information:</h4><table>{metadata_rows}</table>' if metadata_rows else ''}
                    
                    <p style="font-size: 12px; color: #6c757d; margin-top: 20px;">
                        <strong>Alert ID:</strong> {alert.id}<br>
                        <strong>Fingerprint:</strong> {alert.fingerprint}
                    </p>
                </div>
                <div class="footer">
                    This is an automated alert from Dependency Ops Sentinel.<br>
                    Generated at {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}
                </div>
            </div>
        </body>
        </html>
        """
        
        return html


class SlackNotifier:
    """
    Slack notification channel (placeholder for future implementation).
    
    Would use Slack webhooks or API to send formatted messages.
    """
    
    def __init__(self, webhook_url: str, channel: str = "#alerts"):
        """
        Initialize Slack notifier.
        
        Args:
            webhook_url: Slack webhook URL
            channel: Slack channel to post to
        """
        self.webhook_url = webhook_url
        self.channel = channel
        logger.info("SlackNotifier initialized (not yet implemented)")
    
    def send(self, alert) -> bool:
        """Send alert via Slack (placeholder)."""
        logger.warning("Slack notifications not yet implemented")
        # TODO: Implement Slack webhook integration
        # import requests
        # payload = {
        #     "channel": self.channel,
        #     "text": f"*{alert.severity.upper()}*: {alert.name}",
        #     "attachments": [...]
        # }
        # response = requests.post(self.webhook_url, json=payload)
        return False


class PagerDutyNotifier:
    """
    PagerDuty notification channel (placeholder for future implementation).
    
    Would use PagerDuty Events API v2 to create incidents.
    """
    
    def __init__(self, api_key: str, service_id: str):
        """
        Initialize PagerDuty notifier.
        
        Args:
            api_key: PagerDuty API key
            service_id: PagerDuty service ID
        """
        self.api_key = api_key
        self.service_id = service_id
        logger.info("PagerDutyNotifier initialized (not yet implemented)")
    
    def send(self, alert) -> bool:
        """Send alert via PagerDuty (placeholder)."""
        logger.warning("PagerDuty notifications not yet implemented")
        # TODO: Implement PagerDuty Events API integration
        # import requests
        # payload = {
        #     "routing_key": self.api_key,
        #     "event_action": "trigger",
        #     "payload": {
        #         "summary": alert.message,
        #         "severity": alert.severity,
        #         "source": "DOS",
        #         ...
        #     }
        # }
        # response = requests.post("https://events.pagerduty.com/v2/enqueue", json=payload)
        return False


def create_notifier(notifier_type: str, config: Dict[str, Any]):
    """
    Factory function to create notifiers based on type.
    
    Args:
        notifier_type: Type of notifier ('email', 'slack', 'pagerduty')
        config: Configuration dictionary for the notifier
        
    Returns:
        Notifier instance
        
    Raises:
        ValueError: If notifier type is unknown
    """
    if notifier_type == 'email':
        return EmailNotifier(
            smtp_host=config['smtp_host'],
            smtp_port=config['smtp_port'],
            smtp_user=config['smtp_user'],
            smtp_password=config['smtp_password'],
            from_email=config['from_email'],
            to_emails=config['to_emails'],
            use_tls=config.get('use_tls', True)
        )
    elif notifier_type == 'slack':
        return SlackNotifier(
            webhook_url=config['webhook_url'],
            channel=config.get('channel', '#alerts')
        )
    elif notifier_type == 'pagerduty':
        return PagerDutyNotifier(
            api_key=config['api_key'],
            service_id=config['service_id']
        )
    else:
        raise ValueError(f"Unknown notifier type: {notifier_type}")
