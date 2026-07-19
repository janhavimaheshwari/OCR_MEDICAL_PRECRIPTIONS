from __future__ import annotations

import smtplib
from email.message import EmailMessage
from pathlib import Path

from config import Settings
from models import DeliveryStatus


class EmailDispatcher:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.settings.email_preview_dir.mkdir(parents=True, exist_ok=True)

    def dispatch(self, subject: str, body: str, prescription_id: str | None) -> DeliveryStatus:
        message = EmailMessage()
        message["From"] = self.settings.email_sender
        message["To"] = self.settings.validation_inbox
        message["Subject"] = subject
        message.set_content(body)

        if not self.settings.smtp_ready:
            self._write_preview(message, prescription_id)
            return DeliveryStatus.PREVIEW_WRITTEN

        try:
            with smtplib.SMTP(self.settings.smtp_host, self.settings.smtp_port, timeout=20) as smtp:
                smtp.starttls()
                smtp.login(self.settings.smtp_username, self.settings.smtp_password)
                smtp.send_message(message)
            return DeliveryStatus.SENT
        except Exception:
            self._write_preview(message, prescription_id)
            return DeliveryStatus.FAILED

    def _write_preview(self, message: EmailMessage, prescription_id: str | None) -> Path:
        safe_id = "".join(ch for ch in (prescription_id or "unknown") if ch.isalnum() or ch in {"-", "_"})
        path = self.settings.email_preview_dir / f"{safe_id}.eml"
        path.write_text(message.as_string(), encoding="utf-8")
        return path

