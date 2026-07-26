"""Thin wrapper around the Hy3 OpenAI-compatible chat completions API.

Hy3 is served through an OpenAI-compatible endpoint. The deep-thinking mode is
controlled with ``reasoning_effort`` ("no_think" | "low" | "high"), passed via
``extra_body={"chat_template_kwargs": {"reasoning_effort": ...}}`` as documented
in the Hy3 README.
"""

from __future__ import annotations

from .config import Config


class Hy3Error(RuntimeError):
    """Raised for any problem talking to the Hy3 API."""


class Hy3Client:
    """Lazy OpenAI client for Hy3. Only requires a key when actually called."""

    def __init__(self, config: Config):
        self._config = config
        self._client = None  # created on first use

    def _ensure_client(self):
        if not self._config.api_key:
            raise Hy3Error(
                "HY3_API_KEY is not set. Export your Hy3 API key before using "
                "Hy3-powered tools, e.g. `export HY3_API_KEY=sk-...` (the "
                "deterministic data tools work without it)."
            )
        if self._client is None:
            try:
                from openai import OpenAI
            except ImportError as exc:  # pragma: no cover - dependency guard
                raise Hy3Error(
                    "The 'openai' package is required. Install it with "
                    "`pip install openai`."
                ) from exc
            self._client = OpenAI(
                base_url=self._config.base_url,
                api_key=self._config.api_key,
                timeout=self._config.timeout,
            )
        return self._client

    def chat(
        self,
        system: str,
        user: str,
        reasoning_effort: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> str:
        """Send a system+user turn to Hy3 and return the assistant text."""

        client = self._ensure_client()
        cfg = self._config

        effort = cfg.reasoning_effort if reasoning_effort is None else reasoning_effort

        kwargs: dict = {
            "model": cfg.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": cfg.temperature if temperature is None else temperature,
            "top_p": cfg.top_p,
        }
        # Empty effort disables the field entirely for stricter endpoints.
        if effort:
            kwargs["extra_body"] = {"chat_template_kwargs": {"reasoning_effort": effort}}
        resolved_max = cfg.max_tokens if max_tokens is None else max_tokens
        if resolved_max:
            kwargs["max_tokens"] = resolved_max

        try:
            response = client.chat.completions.create(**kwargs)
        except Exception as exc:  # noqa: BLE001 - surface a readable message
            raise Hy3Error(f"Hy3 API call failed: {exc}") from exc

        try:
            content = response.choices[0].message.content
        except (AttributeError, IndexError, KeyError) as exc:
            raise Hy3Error(f"Unexpected Hy3 API response shape: {exc}") from exc

        return content or ""
