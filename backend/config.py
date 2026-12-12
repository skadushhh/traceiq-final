"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=False)


def _env_int(name: str, default: int, minimum: int = 1, maximum: int = 120) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
        return max(minimum, min(maximum, value))
    except ValueError:
        return default


@dataclass
class Settings:
    app_name: str = "TRACEIQ"
    app_title: str = "AI-Powered Root Cause Investigation for Cloud-Native Systems"
    app_version: str = "1.0.0"
    challenge_tag: str = "CODE RED 2026 — Challenge 02"

    gemini_api_key: str = field(default_factory=lambda: os.getenv("GEMINI_API_KEY", "").strip())
    gemini_model: str = field(
        default_factory=lambda: os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
    )
    gemini_timeout_seconds: int = field(
        default_factory=lambda: _env_int("GEMINI_TIMEOUT_SECONDS", 25, 3, 90)
    )
    gemini_max_retries: int = field(
        default_factory=lambda: _env_int("GEMINI_MAX_RETRIES", 2, 0, 5)
    )

    db_path: str = field(
        default_factory=lambda: os.getenv("TRACEIQ_DB_PATH", str(BASE_DIR / "data" / "traceiq.db")).strip()
    )
    host: str = field(default_factory=lambda: os.getenv("TRACEIQ_HOST", "127.0.0.1").strip())
    port: int = field(default_factory=lambda: _env_int("TRACEIQ_PORT", 8000, 1, 65535))
    cors_origins: list[str] = field(
        default_factory=lambda: [
            origin.strip()
            for origin in os.getenv(
                "TRACEIQ_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
            ).split(",")
            if origin.strip()
        ]
    )

    prometheus_url: str = field(default_factory=lambda: os.getenv("PROMETHEUS_URL", "").strip())
    jaeger_url: str = field(default_factory=lambda: os.getenv("JAEGER_URL", "").strip())
    otel_endpoint: str = field(
        default_factory=lambda: os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "").strip()
    )

    # Hardcoded safety invariants — TRACEIQ is strictly read-only
    read_only_mode: bool = True
    automated_remediation_enabled: bool = False

    @property
    def gemini_configured(self) -> bool:
        return bool(self.gemini_api_key)

    def reload_env(self) -> None:
        self.gemini_api_key = os.getenv("GEMINI_API_KEY", "").strip()
        self.gemini_model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"
        self.gemini_timeout_seconds = _env_int("GEMINI_TIMEOUT_SECONDS", 25, 3, 90)
        self.gemini_max_retries = _env_int("GEMINI_MAX_RETRIES", 2, 0, 5)
        self.prometheus_url = os.getenv("PROMETHEUS_URL", "").strip()
        self.jaeger_url = os.getenv("JAEGER_URL", "").strip()
        self.otel_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "").strip()


settings = Settings()
