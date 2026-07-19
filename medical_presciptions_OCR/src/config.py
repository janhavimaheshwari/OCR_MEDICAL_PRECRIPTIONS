from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv
except ModuleNotFoundError:
    load_dotenv = None


PROJECT_ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True, slots=True)
class Settings:
    project_root: Path
    reference_medicine_path: Path
    output_dir: Path
    excel_path: Path
    email_preview_dir: Path
    smtp_host: str | None
    smtp_port: int
    smtp_username: str | None
    smtp_password: str | None
    validation_inbox: str
    email_sender: str

    @property
    def smtp_ready(self) -> bool:
        return all(
            [
                self.smtp_host,
                self.smtp_username,
                self.smtp_password,
                self.validation_inbox,
                self.email_sender,
            ]
        )


def load_settings() -> Settings:
    env_path = PROJECT_ROOT / ".env"
    if load_dotenv:
        load_dotenv(env_path)
    else:
        _load_env_without_dependency(env_path)
    output_dir = PROJECT_ROOT / "output"
    return Settings(
        project_root=PROJECT_ROOT,
        reference_medicine_path=PROJECT_ROOT / "config" / "medicine_reference.csv",
        output_dir=output_dir,
        excel_path=output_dir / "prescription_records.xlsx",
        email_preview_dir=output_dir / "email_previews",
        smtp_host=os.getenv("SMTP_HOST") or None,
        smtp_port=int(os.getenv("SMTP_PORT", "587")),
        smtp_username=os.getenv("SMTP_USERNAME") or None,
        smtp_password=os.getenv("SMTP_PASSWORD") or None,
        validation_inbox=os.getenv("VALIDATION_INBOX", "validation-inbox@example.com"),
        email_sender=os.getenv("EMAIL_SENDER", "prescription-bot@example.com"),
    )


def _load_env_without_dependency(env_path: Path) -> None:
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("\"'"))
