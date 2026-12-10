"""In-app notification dispatcher with optional verified SMTP email support."""

from __future__ import annotations

import logging
import smtplib
import uuid
from email.message import EmailMessage
from typing import Optional

from app.core.config import Settings, get_settings
from app.models.schemas import NotificationType
from app.services.repository import DataRepository, utc_now_iso

logger = logging.getLogger("findora.notifications")


class NotificationService:
    """Handles persistent in-app notifications and optional SMTP delivery."""

    def __init__(self, repo: DataRepository, settings: Settings) -> None:
        self._repo = repo
        self._settings = settings

    def send(
        self,
        user_id: str,
        notif_type: NotificationType,
        title: str,
        message: str,
        related_id: Optional[str] = None,
    ) -> dict:
        user_record = self._repo.get_user(user_id) or {}
        prefs = user_record.get("notification_preferences") or {
            "in_app_enabled": True,
            "email_enabled": False,
            "match_alerts": True,
            "recovery_alerts": True,
        }

        email_dispatched = False
        if (
            self._settings.smtp_configured
            and prefs.get("email_enabled", False)
            and user_record.get("email")
        ):
            email_dispatched = self._send_smtp_email(
                to_email=str(user_record["email"]),
                subject=f"[FINDORA AI] {title}",
                body=message,
            )

        notif_id = f"notif_{uuid.uuid4().hex[:16]}"
        record = {
            "id": notif_id,
            "user_id": user_id,
            "type": notif_type.value,
            "title": title[:140],
            "message": message[:500],
            "related_id": related_id,
            "read": False,
            "email_dispatched": email_dispatched,
            "created_at": utc_now_iso(),
        }
        return self._repo.create_notification(notif_id, record)

    def _send_smtp_email(self, to_email: str, subject: str, body: str) -> bool:
        """Attempt SMTP delivery and return True ONLY when server accepts message."""
        try:
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = self._settings.smtp_from
            msg["To"] = to_email
            msg.set_content(body)

            with smtplib.SMTP(
                self._settings.smtp_host, self._settings.smtp_port, timeout=8
            ) as server:
                server.starttls()
                server.login(self._settings.smtp_user, self._settings.smtp_password)
                server.send_message(msg)
            return True
        except Exception as exc:
            logger.warning("Optional SMTP email delivery failed: %s", type(exc).__name__)
            return False


def get_notification_service(repo: DataRepository) -> NotificationService:
    return NotificationService(repo, get_settings())
