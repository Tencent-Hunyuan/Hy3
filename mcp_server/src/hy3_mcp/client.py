from __future__ import annotations

from typing import Any

import httpx

from .config import Settings


class Hy3APIError(RuntimeError):
    """Raised when the configured Hy3 endpoint cannot return a valid answer."""


async def call_hy3(
    prompt: str,
    context: str | None = None,
    *,
    system_prompt: str | None = None,
) -> str:
    settings = Settings.from_environment()
    validation_errors = settings.validate()
    if validation_errors:
        raise Hy3APIError("; ".join(validation_errors))

    messages: list[dict[str, str]] = [
        {
            "role": "system",
            "content": system_prompt
            or (
                "You are a precise assistant. Base your answer on the supplied context. "
                "Separate facts from inferences and explicitly identify missing evidence."
            ),
        }
    ]
    user_content = f"Context:\n{context}\n\nTask:\n{prompt}" if context else prompt
    messages.append({"role": "user", "content": user_content})

    payload: dict[str, Any] = {
        "model": settings.model,
        "messages": messages,
        "temperature": 0.6,
        "top_p": 0.95,
        "chat_template_kwargs": {"reasoning_effort": settings.reasoning_effort},
    }
    try:
        async with httpx.AsyncClient(base_url=settings.base_url, timeout=settings.timeout_seconds) as client:
            response = await client.post(
                "/chat/completions",
                headers={"Authorization": f"Bearer {settings.api_key}"},
                json=payload,
            )
            response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        detail = exc.response.text[:500]
        raise Hy3APIError(f"Hy3 API returned HTTP {exc.response.status_code}: {detail}") from exc
    except httpx.HTTPError as exc:
        raise Hy3APIError(f"Unable to reach Hy3 API: {exc}") from exc

    data = response.json()
    choices = data.get("choices") or []
    content = choices[0].get("message", {}).get("content") if choices else None
    if not isinstance(content, str) or not content.strip():
        raise Hy3APIError("Hy3 API returned no textual content")
    return content.strip()
