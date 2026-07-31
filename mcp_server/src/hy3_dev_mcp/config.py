"""Runtime configuration loaded from real environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


class ConfigurationError(RuntimeError):
    """Raised when required runtime configuration is missing or invalid."""


@dataclass(frozen=True)
class Settings:
    hy3_api_key: str | None
    hy3_base_url: str | None
    hy3_model: str
    hy3_web_search_model: str
    hy3_timeout_seconds: float
    document_fetch_timeout_seconds: float
    research_search_query_limit: int
    research_fetch_concurrency: int

    @classmethod
    def from_environment(cls, require_hy3: bool = True) -> "Settings":
        """Load required settings without exposing secret values in errors."""
        _load_runtime_environment()

        hy3_api_key = os.getenv("HY3_API_KEY", "").strip()
        hy3_base_url = os.getenv("HY3_BASE_URL", "").strip()
        hy3_model = os.getenv("HY3_MODEL", "").strip()
        hy3_web_search_model = (
            os.getenv("HY3_WEB_SEARCH_MODEL", "").strip() or hy3_model
        )

        missing = [
            name
            for name, value in {
                "HY3_API_KEY": hy3_api_key,
                "HY3_BASE_URL": hy3_base_url,
                "HY3_MODEL": hy3_model,
            }.items()
            if not value
        ]
        if require_hy3 and missing:
            raise ConfigurationError(
                "Missing required environment variables: " + ", ".join(missing)
            )

        return cls(
            hy3_api_key=hy3_api_key or None,
            hy3_base_url=hy3_base_url or None,
            hy3_model=hy3_model,
            hy3_web_search_model=hy3_web_search_model,
            hy3_timeout_seconds=_read_positive_float("HY3_TIMEOUT_SECONDS", 60.0),
            document_fetch_timeout_seconds=_read_positive_float(
                "DOCUMENT_FETCH_TIMEOUT_SECONDS", 20.0
            ),
            research_search_query_limit=_read_positive_int(
                "RESEARCH_SEARCH_QUERY_LIMIT", 4, maximum=6
            ),
            research_fetch_concurrency=_read_positive_int(
                "RESEARCH_FETCH_CONCURRENCY", 3, maximum=6
            ),
        )


def _load_runtime_environment() -> None:
    """Load the project runtime file without overriding client-provided values."""
    candidates = (
        Path.cwd() / ".env",
        Path(__file__).resolve().parents[2] / ".env",
    )
    for dotenv_path in candidates:
        if dotenv_path.is_file():
            load_dotenv(
                dotenv_path=dotenv_path,
                override=False,
                encoding="utf-8-sig",
            )
            return

    load_dotenv(override=False)


def _read_positive_float(name: str, default: float) -> float:
    raw_value = os.getenv(name, "").strip()
    if not raw_value:
        return default

    try:
        value = float(raw_value)
    except ValueError as error:
        raise ConfigurationError(f"{name} must be a positive number.") from error

    if value <= 0:
        raise ConfigurationError(f"{name} must be a positive number.")
    return value


def _read_positive_int(name: str, default: int, maximum: int) -> int:
    raw_value = os.getenv(name, "").strip()
    if not raw_value:
        return default
    try:
        value = int(raw_value)
    except ValueError as error:
        raise ConfigurationError(f"{name} must be a positive integer.") from error
    if not 1 <= value <= maximum:
        raise ConfigurationError(f"{name} must be between 1 and {maximum}.")
    return value
