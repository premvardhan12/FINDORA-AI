"""Input sanitization and identifier safety guards."""

from __future__ import annotations

import html
import re
import unicodedata

CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
HTML_TAG_RE = re.compile(r"<[^>]+>")
SAFE_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{3,128}$")


def sanitize_text(value: str, max_length: int = 1500) -> str:
    """Normalize unicode, remove control chars/HTML tags, and bound length."""
    normalized = unicodedata.normalize("NFKC", value)
    without_controls = CONTROL_CHARS_RE.sub("", normalized)
    without_tags = HTML_TAG_RE.sub("", without_controls)
    # Unescape common entities only after stripping tags, or keep clean plain text
    cleaned = html.unescape(without_tags).strip()
    # Collapse excessive newlines/spaces while keeping readable paragraphs
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned[:max_length]


def sanitize_optional_text(value: str | None, max_length: int = 800) -> str | None:
    if value is None:
        return None
    cleaned = sanitize_text(value, max_length=max_length)
    return cleaned if cleaned else None


def validate_safe_id(identifier: str, label: str = "identifier") -> str:
    """Reject path traversal or malformed IDs."""
    if not SAFE_ID_RE.match(identifier):
        raise ValueError(f"Invalid {label} format.")
    return identifier
