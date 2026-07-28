"""Environment-backed settings for the Hy3 API integration."""

from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from .exceptions import Hy3ConfigurationError


class Hy3Settings(BaseSettings):
    """Runtime settings; secrets are read only from environment variables."""

    model_config = SettingsConfigDict(
        env_prefix="HY3_",
        env_file=".env",
        extra="ignore",
    )

    api_key: str | None = Field(default=None, description="Hy3 API key.")
    base_url: str = "https://tokenhub.tencentmaas.com/v1"
    model: str = "hy3"
    timeout_seconds: float = Field(default=120.0, gt=0, le=600)
    max_retries: int = Field(default=3, ge=0, le=10)
    reasoning_effort: str = Field(default="high", pattern="^(no_think|low|medium|high)$")

    def require_api_key(self) -> str:
        """Return the API key or raise a safe configuration error."""

        if not self.api_key:
            raise Hy3ConfigurationError(
                "HY3_API_KEY is not configured; Hy3 analysis tools cannot run."
            )
        return self.api_key
