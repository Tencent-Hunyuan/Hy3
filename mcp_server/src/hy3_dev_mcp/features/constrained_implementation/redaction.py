"""Sensitive-text redaction for the constrained implementation tool."""

from __future__ import annotations

import re

_SECRET_ASSIGNMENT = re.compile(
    r"(?ix)"
    r"(['\"]?(?:api[_-]?key|token|secret|password|authorization|bearer)"
    r"['\"]?\s*[:=]\s*['\"]?(?:bearer\s+)?)"
    r"[^\s,'\";}\]]+"
)
_PRIVATE_KEY_BLOCK = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----",
    re.DOTALL,
)
_URL_SECRET = re.compile(
    r"(?i)([?&](?:token|api_key|apikey|secret|password|access_token)=)[^&#\s]+"
)


def redacted_text(value: str) -> str:
    """Return user-visible text with common credential shapes removed."""
    redacted = _PRIVATE_KEY_BLOCK.sub("[REDACTED_PRIVATE_KEY]", value)
    redacted = _URL_SECRET.sub(r"\1[REDACTED]", redacted)
    return _SECRET_ASSIGNMENT.sub(r"\1[REDACTED]", redacted)
