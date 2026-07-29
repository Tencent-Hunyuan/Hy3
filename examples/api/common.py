"""Hy3 API 示例共享的配置、解析与有限重试工具。"""

from __future__ import annotations

import json
import os
import random
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, TypeVar

DEFAULT_BASE_URL = "https://tokenhub.tencentmaas.com/v1"
DEFAULT_MODEL = "hy3"
RETRYABLE_STATUS_CODES = {408, 409, 429, 500, 502, 503, 504}
T = TypeVar("T")


@dataclass(frozen=True)
class Hy3Config:
    """从环境变量读取的 Hy3 托管 API 配置。"""

    api_key: str
    base_url: str = DEFAULT_BASE_URL
    model: str = DEFAULT_MODEL

    @classmethod
    def from_env(cls, *, require_key: bool = True) -> Hy3Config:
        api_key = os.getenv("HY3_API_KEY", "").strip()
        if require_key and not api_key:
            raise RuntimeError(
                "缺少 HY3_API_KEY。请复制 .env.example 中的变量到当前终端，"
                "或使用 --demo 运行离线回放。"
            )
        return cls(
            api_key=api_key,
            base_url=os.getenv("HY3_BASE_URL", DEFAULT_BASE_URL).rstrip("/"),
            model=os.getenv("HY3_MODEL", DEFAULT_MODEL),
        )


def create_client(config: Hy3Config, *, timeout: float = 60.0) -> Any:
    """创建 OpenAI 兼容客户端；关闭 SDK 内建重试以便示例显式展示策略。"""

    from openai import OpenAI

    return OpenAI(
        api_key=config.api_key,
        base_url=config.base_url,
        timeout=timeout,
        max_retries=0,
    )


def to_dict(value: Any) -> dict[str, Any]:
    """同时兼容 OpenAI SDK 对象与离线字典夹具。"""

    if isinstance(value, dict):
        return value
    if hasattr(value, "model_dump"):
        return value.model_dump(exclude_none=True)
    raise TypeError(f"无法解析响应类型：{type(value).__name__}")


def get_field(value: Any, name: str, default: Any = None) -> Any:
    """从 SDK 对象或字典读取字段。"""

    if isinstance(value, Mapping):
        return value.get(name, default)
    return getattr(value, name, default)


def print_json(value: Any) -> None:
    """以 UTF-8 JSON 输出结构化结果。"""

    print(json.dumps(value, ensure_ascii=False, indent=2))


def redact(value: str, *, visible: int = 4) -> str:
    """仅用于诊断输出，绝不打印完整凭据。"""

    if not value:
        return "<unset>"
    if len(value) <= visible * 2:
        return "***"
    return f"{value[:visible]}...{value[-visible:]}"


def parse_retry_after(error: BaseException) -> float | None:
    """读取服务端 Retry-After，兼容 OpenAI SDK 的响应对象。"""

    response = getattr(error, "response", None)
    headers = getattr(response, "headers", None)
    if not headers:
        return None
    raw = headers.get("retry-after")
    if raw is None:
        return None
    try:
        return max(0.0, float(raw))
    except (TypeError, ValueError):
        return None


def status_code(error: BaseException) -> int | None:
    """提取 HTTP 状态码。"""

    code = getattr(error, "status_code", None)
    if isinstance(code, int):
        return code
    response = getattr(error, "response", None)
    code = getattr(response, "status_code", None)
    return code if isinstance(code, int) else None


def is_retryable(error: BaseException) -> bool:
    """只重试瞬时错误；请求、鉴权和权限错误立即失败。"""

    code = status_code(error)
    if code is not None:
        return code in RETRYABLE_STATUS_CODES
    name = type(error).__name__
    return name in {
        "APIConnectionError",
        "APITimeoutError",
        "TimeoutError",
        "ConnectionError",
    }


def call_with_retry(
    operation: Callable[[], T],
    *,
    max_attempts: int = 4,
    max_total_wait: float = 30.0,
    base_delay: float = 0.5,
    sleep: Callable[[float], None] = time.sleep,
    rng: random.Random | None = None,
    on_retry: Callable[[int, BaseException, float], None] | None = None,
) -> T:
    """遵守 Retry-After 的有界指数退避，不无限吞掉错误。"""

    if max_attempts < 1:
        raise ValueError("max_attempts 必须至少为 1")
    rng = rng or random.Random()
    waited = 0.0

    for attempt in range(1, max_attempts + 1):
        try:
            return operation()
        except Exception as error:
            if attempt >= max_attempts or not is_retryable(error):
                raise

            server_delay = parse_retry_after(error)
            delay = (
                server_delay
                if server_delay is not None
                else base_delay * (2 ** (attempt - 1))
            )
            delay += rng.uniform(0.0, min(0.25, delay * 0.2))
            if waited + delay > max_total_wait:
                raise
            if on_retry:
                on_retry(attempt, error, delay)
            sleep(delay)
            waited += delay

    raise AssertionError("重试循环不应运行到这里")
