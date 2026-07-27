"""Runtime configuration for the Hy3 Data Analyst MCP server.

Everything is read from environment variables so that **no secret is ever
hardcoded**. `HY3_API_KEY` is required only when a Hy3-powered tool is invoked;
the deterministic data tools (load / profile / query) work without it.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

# Default to the official Hy3 hosted, OpenAI-compatible endpoint (Tencent TokenHub).
# Override with HY3_BASE_URL when you self-host Hy3 via vLLM/SGLang (e.g. http://host:8000/v1).
DEFAULT_BASE_URL = "https://tokenhub.tencentmaas.com/v1"
DEFAULT_MODEL = "hy3"


def _get_str(name: str, default: str) -> str:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip()


def _get_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def _get_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _get_int_opt(name: str, default: int | None) -> int | None:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError:
        return default


@dataclass(frozen=True)
class Config:
    """Resolved configuration snapshot."""

    api_key: str
    base_url: str
    model: str
    reasoning_effort: str
    temperature: float
    top_p: float
    max_tokens: int | None
    timeout: float
    data_dir: str | None
    max_file_mb: float
    max_rows: int


def load_config() -> Config:
    """Read configuration from the environment.

    `HY3_REASONING_EFFORT` may be set to an empty string to disable sending the
    `chat_template_kwargs.reasoning_effort` field (useful for endpoints that
    reject unknown `extra_body` keys).
    """

    return Config(
        api_key=(os.getenv("HY3_API_KEY") or "").strip(),
        base_url=_get_str("HY3_BASE_URL", DEFAULT_BASE_URL),
        model=_get_str("HY3_MODEL", DEFAULT_MODEL),
        # Note: empty string is a valid, meaningful value here (disables the field),
        # so we read it directly rather than through _get_str's default fallback.
        reasoning_effort=(os.getenv("HY3_REASONING_EFFORT", "high")).strip(),
        temperature=_get_float("HY3_TEMPERATURE", 0.9),
        top_p=_get_float("HY3_TOP_P", 1.0),
        max_tokens=_get_int_opt("HY3_MAX_TOKENS", None),
        timeout=_get_float("HY3_TIMEOUT", 120.0),
        data_dir=(os.getenv("HY3_DATA_DIR") or "").strip() or None,
        max_file_mb=_get_float("HY3_MAX_FILE_MB", 50.0),
        max_rows=_get_int("HY3_MAX_ROWS", 100_000),
    )
