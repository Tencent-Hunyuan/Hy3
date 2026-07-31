"""Sensitive-text redaction for code review evidence."""

from __future__ import annotations

import re

_SECRET_ASSIGNMENT = re.compile(
    r"(?ix)"
    r"(['\"]?(?:api[_-]?key|token|secret|password|authorization|bearer|"
    r"access[_-]?key|refresh[_-]?token|client[_-]?secret)"
    r"['\"]?\s*[:=]\s*['\"]?(?:bearer\s+)?)"
    r"[^\s,'\";}\]]+"
)
_BEARER_TOKEN = re.compile(r"(?i)(bearer\s+)[a-z0-9._~+/=-]{12,}")
_PRIVATE_KEY_BLOCK = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----",
    re.DOTALL,
)
_URL_SECRET = re.compile(
    r"(?i)([?&](?:token|api_key|apikey|secret|password|access_token)=)[^&#\s]+"
)


def redacted_text(value: str) -> str:
    """Remove common credential shapes before evidence reaches Hy3 or reports."""
    redacted = _PRIVATE_KEY_BLOCK.sub("[REDACTED_PRIVATE_KEY]", value)
    redacted = _URL_SECRET.sub(r"\1[REDACTED]", redacted)
    redacted = _BEARER_TOKEN.sub(r"\1[REDACTED]", redacted)
    return _SECRET_ASSIGNMENT.sub(r"\1[REDACTED]", redacted)
