from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


def load_environment() -> None:
    """Load an explicit env file, or a .env in the current working directory."""
    explicit_path = os.getenv("HY3_ENV_FILE")
    if explicit_path:
        load_dotenv(Path(explicit_path).expanduser(), override=False)
    else:
        load_dotenv(Path.cwd() / ".env", override=False)


@dataclass(frozen=True, slots=True)
class Settings:
    base_url: str
    api_key: str
    model: str
    reasoning_effort: str
    timeout_seconds: float

    @classmethod
    def from_environment(cls) -> Settings:
        load_environment()
        return cls(
            base_url=(os.getenv("HY3_BASE_URL") or "http://127.0.0.1:8000/v1").rstrip("/"),
            api_key=os.getenv("HY3_API_KEY") or "EMPTY",
            model=os.getenv("HY3_MODEL") or "hy3",
            reasoning_effort=os.getenv("HY3_REASONING_EFFORT") or "no_think",
            timeout_seconds=float(os.getenv("HY3_TIMEOUT_SECONDS") or "120"),
        )

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not self.base_url.startswith(("http://", "https://")):
            errors.append("HY3_BASE_URL must start with http:// or https://")
        if not self.api_key:
            errors.append("HY3_API_KEY is empty")
        if not self.model:
            errors.append("HY3_MODEL is empty")
        if self.reasoning_effort not in {"no_think", "low", "high"}:
            errors.append("HY3_REASONING_EFFORT must be no_think, low, or high")
        if self.timeout_seconds <= 0:
            errors.append("HY3_TIMEOUT_SECONDS must be greater than zero")
        return errors
