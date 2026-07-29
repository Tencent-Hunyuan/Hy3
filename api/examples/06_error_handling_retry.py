"""Hy3 error handling with bounded exponential backoff."""

from __future__ import annotations

import json
import random
import time
from pathlib import Path
from typing import Any, Callable

try:
    from api.examples.common import (
        Hy3Settings,
        call_with_retry,
        create_client,
        usage_to_dict,
    )
except ModuleNotFoundError:
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from api.examples.common import (
        Hy3Settings,
        call_with_retry,
        create_client,
        usage_to_dict,
    )


def _status_code(error: BaseException) -> int | None:
    status = getattr(error, "status_code", None)
    if isinstance(status, int):
        return status
    response = getattr(error, "response", None)
    response_status = getattr(response, "status_code", None)
    return response_status if isinstance(response_status, int) else None


def run_chat_with_retry(
    client: Any,
    settings: Hy3Settings,
    *,
    prompt: str,
    max_attempts: int = 4,
    sleep_fn: Callable[[float], None] = time.sleep,
    random_fn: Callable[[], float] = random.random,
    on_retry: Callable[[dict[str, object]], None] | None = None,
) -> dict[str, Any]:
    """Send a chat request and retry only transient failures."""

    def operation() -> Any:
        return client.chat.completions.create(
            model=settings.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.9,
            top_p=1.0,
            max_tokens=2048,
        )

    def record_retry(
        attempt: int,
        delay: float,
        error: BaseException,
    ) -> None:
        event: dict[str, object] = {
            "attempt": attempt,
            "delay_seconds": delay,
            "error_type": type(error).__name__,
            "status_code": _status_code(error),
        }
        if on_retry is not None:
            on_retry(event)

    response = call_with_retry(
        operation,
        max_attempts=max_attempts,
        base_delay=1.0,
        max_delay=8.0,
        sleep_fn=sleep_fn,
        random_fn=random_fn,
        on_retry=record_retry,
    )
    choice = response.choices[0]
    return {
        "content": choice.message.content,
        "finish_reason": choice.finish_reason,
        "usage": usage_to_dict(response.usage),
    }


def main() -> None:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    settings = Hy3Settings.from_env()
    client = create_client(settings)
    retry_events: list[dict[str, object]] = []

    try:
        result = run_chat_with_retry(
            client,
            settings,
            prompt="用一句话介绍 Hy3。",
            on_retry=retry_events.append,
        )
    except Exception as error:
        print(
            json.dumps(
                {
                    "error_type": type(error).__name__,
                    "status_code": _status_code(error),
                    "message": str(error),
                    "retry_events": retry_events,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        raise
    else:
        print(
            json.dumps(
                {"result": result, "retry_events": retry_events},
                ensure_ascii=False,
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
