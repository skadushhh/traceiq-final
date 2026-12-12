"""Secret and sensitive value redactor applied before sending telemetry context to Gemini."""

from __future__ import annotations

import re
from typing import Any

SENSITIVE_KEY_PATTERNS = (
    "password",
    "passwd",
    "secret",
    "token",
    "api_key",
    "apikey",
    "authorization",
    "auth_header",
    "private_key",
    "client_secret",
    "cookie",
    "credit_card",
    "card_number",
    "ssn",
    "connection_string",
    "dsn",
)

VALUE_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE), "Bearer [REDACTED_TOKEN]"),
    (re.compile(r"\b(sk_live|sk_test|pk_live|ghp|AIza)[A-Za-z0-9_\-]{10,}\b"), "[REDACTED_API_KEY]"),
    (re.compile(r"([a-zA-Z0-9+.\-]+://[^:\s/]+:)([^@\s/]+)(@)"), r"\1[REDACTED_PASSWORD]\3"),
    (re.compile(r"\b(?:\d[ -]*?){13,16}\b"), "[REDACTED_CARD]"),
    (re.compile(r"(?i)(password|secret|token|api[_-]?key)\s*[:=]\s*([^\s,;\"']+)"), r"\1=[REDACTED]"),
    (re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
]


class SecretRedactor:
    """Recursively redacts credentials, tokens, connection strings, and PII."""

    @classmethod
    def redact_string(cls, text: str) -> tuple[str, int]:
        redacted = text
        count = 0
        for pattern, replacement in VALUE_PATTERNS:
            redacted, n = pattern.subn(replacement, redacted)
            count += n
        return redacted, count

    @classmethod
    def redact_value(cls, value: Any, key_hint: str = "") -> tuple[Any, int]:
        lowered_key = key_hint.lower()
        if any(marker in lowered_key for marker in SENSITIVE_KEY_PATTERNS):
            if value is None or value == "":
                return value, 0
            return "[REDACTED_SENSITIVE_FIELD]", 1

        if isinstance(value, str):
            return cls.redact_string(value)
        if isinstance(value, dict):
            total = 0
            cleaned: dict[str, Any] = {}
            for k, v in value.items():
                new_v, n = cls.redact_value(v, key_hint=str(k))
                cleaned[k] = new_v
                total += n
            return cleaned, total
        if isinstance(value, list):
            total = 0
            cleaned_list: list[Any] = []
            for item in value:
                new_item, n = cls.redact_value(item)
                cleaned_list.append(new_item)
                total += n
            return cleaned_list, total
        return value, 0
