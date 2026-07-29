"""比较非流式总耗时与流式首 token/总耗时。"""

from __future__ import annotations

import argparse
import time
from typing import Any

from common import Hy3Config, create_client, get_field, print_json, to_dict
from fixtures import basic_response, streaming_chunks


def benchmark_non_streaming(
    client: Any, request: dict[str, Any], demo: bool
) -> dict[str, float]:
    start = time.perf_counter()
    if demo:
        _ = basic_response()
        elapsed = 0.842
    else:
        _ = client.chat.completions.create(**request)
        elapsed = time.perf_counter() - start
    return {"total_seconds": round(elapsed, 3)}


def benchmark_streaming(
    client: Any, request: dict[str, Any], demo: bool
) -> dict[str, float]:
    start = time.perf_counter()
    first_token = None
    chunks = (
        streaming_chunks()
        if demo
        else client.chat.completions.create(**request, stream=True)
    )
    for chunk in chunks:
        data = to_dict(chunk)
        choices = data.get("choices") or []
        if not choices:
            continue
        delta = get_field(choices[0], "delta", {}) or {}
        if get_field(delta, "content", "") and first_token is None:
            first_token = time.perf_counter() - start
    total = time.perf_counter() - start
    if demo:
        first_token, total = 0.214, 0.906
    return {
        "time_to_first_token_seconds": round(first_token or total, 3),
        "total_seconds": round(total, 3),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    config = Hy3Config.from_env(require_key=not args.demo)
    client = None if args.demo else create_client(config)
    request = {
        "model": config.model,
        "messages": [{"role": "user", "content": "列出三项显微图像分析前的质量检查。"}],
        "max_tokens": 256,
        "temperature": 0.2,
        "extra_body": {"thinking": {"type": "disabled"}},
    }
    result = {
        "non_streaming": benchmark_non_streaming(client, request, args.demo),
        "streaming": benchmark_streaming(client, request, args.demo),
        "note": (
            "demo 数值仅演示解析；真实时延受网络、负载和输出长度影响。"
            if args.demo
            else "本次为单次在线测量，仅用于接入诊断，不代表服务 SLA。"
        ),
    }
    print_json(result)


if __name__ == "__main__":
    main()
