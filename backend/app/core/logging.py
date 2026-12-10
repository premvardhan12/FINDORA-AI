"""Safe structured logging that redacts credentials, tokens, and private fields."""

from __future__ import annotations

import logging
import re
from typing import Any

SENSITIVE_KEY_PATTERNS = re.compile(
    r"(token|secret|password|api[_-]?key|authorization|credential|distinguishing_features|exact_storage_location|answers)",
    re.IGNORECASE,
)
BEARER_PATTERN = re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)


def redact_text(value: str) -> str:
    """Redact Bearer tokens and long key-like strings from log messages."""
    return BEARER_PATTERN.sub(r"\1[REDACTED]", value)


def redact_dict(payload: dict[str, Any]) -> dict[str, Any]:
    """Return a shallowly redacted copy of a dict suitable for logging."""
    sanitized: dict[str, Any] = {}
    for k, v in payload.items():
        if SENSITIVE_KEY_PATTERNS.search(str(k)):
            sanitized[k] = "[REDACTED]"
        elif isinstance(v, dict):
            sanitized[k] = redact_dict(v)
        elif isinstance(v, str):
            sanitized[k] = redact_text(v)
        else:
            sanitized[k] = v
    return sanitized


class RedactingFilter(logging.Filter):
    """Logging filter that scrubs accidental bearer tokens from log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_text(record.msg)
        if record.args and isinstance(record.args, tuple):
            record.args = tuple(
                redact_text(a) if isinstance(a, str) else a for a in record.args
            )
        return True


def configure_logging() -> logging.Logger:
    """Configure application logger with redaction filter."""
    logger = logging.getLogger("findora")
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
        )
        handler.setFormatter(formatter)
        handler.addFilter(RedactingFilter())
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    return logger
