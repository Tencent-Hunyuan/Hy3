"""Hy3 超时、限流和瞬时网络错误的有限重试。"""

from __future__ import annotations

import argparse
import random
from typing import Any

from common import (
    Hy3Config,
    call_with_retry,
    create_client,
    print_json,
    status_code,
    to_dict,
)
from fixtures import basic_response


class DemoRateLimitError(Exception):
    """离线模式使用的 429 错误。"""

    status_code = 429


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    config = Hy3Config.from_env(require_key=not args.demo)
    attempts = 0

    if args.demo:

        def operation() -> dict[str, Any]:
            nonlocal attempts
            attempts += 1
            if attempts < 3:
                raise DemoRateLimitError("demo: HTTP 429")
            return basic_response("有限退避后请求成功。")

        sleep = lambda _seconds: None
    else:
        client = create_client(config, timeout=30)

        def operation() -> dict[str, Any]:
            nonlocal attempts
            attempts += 1
            response = client.chat.completions.create(
                model=config.model,
                messages=[{"role": "user", "content": "只回答：连接正常"}],
                max_tokens=32,
                extra_body={"thinking": {"type": "disabled"}},
            )
            return to_dict(response)

        import time

        sleep = time.sleep

    retry_log: list[dict[str, Any]] = []
    response = call_with_retry(
        operation,
        max_attempts=4,
        max_total_wait=20,
        sleep=sleep,
        rng=random.Random(7),
        on_retry=lambda attempt, error, delay: retry_log.append(
            {
                "failed_attempt": attempt,
                "status_code": status_code(error),
                "error_type": type(error).__name__,
                "next_delay_seconds": round(delay, 3),
            }
        ),
    )
    print_json(
        {
            "attempts": attempts,
            "retry_log": retry_log,
            "answer": response["choices"][0]["message"]["content"],
        }
    )


if __name__ == "__main__":
    main()
