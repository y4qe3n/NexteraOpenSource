"""Redact secrets and raw credentials from audit export payloads."""

from __future__ import annotations

import re
from typing import Any

REDACTED = "[REDACTED]"

_SENSITIVE_KEY = re.compile(
    r"(password|passwd|secret|token|api[_-]?key|credential|authorization|"
    r"auth[_-]?header|private[_-]?key|access[_-]?key|session[_-]?id|"
    r"client[_-]?secret|bearer)",
    re.IGNORECASE,
)

_SENSITIVE_VALUE = re.compile(
    r"(?i)("
    r"bearer\s+[a-z0-9._\-+=/]+|"
    r"sk-[a-z0-9]{8,}|"
    r"ghp_[a-z0-9]{8,}|"
    r"xox[baprs]-[a-z0-9-]{8,}|"
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r")"
)


def is_sensitive_key(key: str) -> bool:
    return bool(_SENSITIVE_KEY.search(key or ""))


def redact_text(value: str) -> str:
    if not value:
        return value
    if _SENSITIVE_VALUE.search(value):
        return _SENSITIVE_VALUE.sub(REDACTED, value)
    return value


def redact_value(value: Any, *, key: str | None = None) -> Any:
    """Return a copy of ``value`` with secrets and credentials replaced."""
    if key is not None and is_sensitive_key(key):
        return REDACTED
    if isinstance(value, dict):
        return {str(item_key): redact_value(item, key=str(item_key)) for item_key, item in value.items()}
    if isinstance(value, list):
        return [redact_value(item) for item in value]
    if isinstance(value, tuple):
        return [redact_value(item) for item in value]
    if isinstance(value, str):
        return redact_text(value)
    return value
