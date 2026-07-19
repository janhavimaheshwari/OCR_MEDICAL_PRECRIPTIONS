from __future__ import annotations

import re


PHONE_PATTERN = re.compile(r"(\+?\d[\d\s().-]{7,}\d)")
EMAIL_PATTERN = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


def redact_for_logs(text: str) -> str:
    """Redact likely PII before writing logs or operational traces."""
    text = PHONE_PATTERN.sub("[REDACTED_PHONE]", text)
    text = EMAIL_PATTERN.sub("[REDACTED_EMAIL]", text)
    return text

