"""Configuration loaded from environment variables.

No API key is ever hardcoded. All secrets come from the environment, normally
loaded from a local `.env` file by server.py (see its dotenv resolution order).
The MCP client config (mcp.json) does NOT need to embed secrets.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field


@dataclass
class Settings:
    """Runtime settings resolved from environment variables."""

    hy3_base_url: str = ""
    hy3_api_key: str = "EMPTY"
    hy3_model: str = "hy3"
    hy3_temperature: float = 0.9
    hy3_top_p: float = 1.0
    hy3_timeout: float = 300.0
    search_provider: str = "tavily"
    search_api_key: str = ""
    max_context_chars: int = field(default=400_000)

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            hy3_base_url=os.environ.get("HY3_BASE_URL", "").strip(),
            hy3_api_key=os.environ.get("HY3_API_KEY", "EMPTY").strip() or "EMPTY",
            hy3_model=os.environ.get("HY3_MODEL", "hy3").strip() or "hy3",
            hy3_temperature=_env_float("HY3_TEMPERATURE", 0.9),
            hy3_top_p=_env_float("HY3_TOP_P", 1.0),
            hy3_timeout=_env_float("HY3_TIMEOUT", 300.0),
            search_provider=os.environ.get("SEARCH_PROVIDER", "tavily").strip().lower(),
            search_api_key=os.environ.get("SEARCH_API_KEY", "").strip(),
            max_context_chars=int(_env_float("HY3_MAX_CONTEXT_CHARS", 400_000)),
        )

    def validate_or_die(self) -> None:
        """Fail fast with an actionable message if required settings are missing."""
        if not self.hy3_base_url:
            print(
                "[hy3-research-mcp] Missing required environment variable HY3_BASE_URL.\n"
                "  Set it to your Hy3 OpenAI-compatible endpoint, e.g.\n"
                "    HY3_BASE_URL=http://127.0.0.1:8000/v1\n"
                "  (Start a local server with vLLM/SGLang, see the Hy3 README.)",
                file=sys.stderr,
            )
            raise SystemExit(1)


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError:
        print(
            f"[hy3-research-mcp] Ignoring invalid value for {name}: {raw!r}",
            file=sys.stderr,
        )
        return default
