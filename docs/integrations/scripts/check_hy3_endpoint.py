#!/usr/bin/env python3
"""Safely smoke-test the TokenHub Hy3 OpenAI-compatible endpoints."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

DEFAULT_BASE_URL = "https://tokenhub.tencentmaas.com/v1"
DEFAULT_MODEL = "hy3"
Transport = Callable[[urllib.request.Request, float], tuple[int, bytes]]


class CheckError(RuntimeError):
    """A user-facing endpoint check failure."""


@dataclass(frozen=True)
class Config:
    api_key: str
    base_url: str
    model: str
    timeout: float

    @classmethod
    def from_env(cls, *, timeout: float, require_key: bool) -> Config:
        api_key = os.getenv("HY3_API_KEY", "").strip()
        base_url = os.getenv("HY3_BASE_URL", DEFAULT_BASE_URL).strip().rstrip("/")
        model = os.getenv("HY3_MODEL", DEFAULT_MODEL).strip()

        parsed = urlparse(base_url)
        if parsed.scheme != "https" or not parsed.netloc:
            raise CheckError("HY3_BASE_URL 必须是完整的 HTTPS URL")
        if parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise CheckError("HY3_BASE_URL 不能包含凭据、查询参数或片段")
        if not parsed.path.endswith("/v1"):
            raise CheckError("HY3_BASE_URL 必须以 /v1 结束")
        if model != DEFAULT_MODEL:
            raise CheckError("本指南只验证模型 ID hy3；请检查 HY3_MODEL")
        if require_key and not api_key:
            raise CheckError("缺少 HY3_API_KEY")
        return cls(api_key=api_key, base_url=base_url, model=model, timeout=timeout)


def _default_transport(
    request: urllib.request.Request, timeout: float
) -> tuple[int, bytes]:
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.status, response.read()


def _redact(text: str, api_key: str) -> str:
    if api_key:
        text = text.replace(api_key, "***")
    text = re.sub(
        r"(?i)(authorization\s*[:=]\s*bearer\s+)[^\s,\"']+",
        r"\1***",
        text,
    )
    return text[:1000]


class EndpointClient:
    def __init__(self, config: Config, transport: Transport = _default_transport):
        self.config = config
        self.transport = transport

    def _request(
        self, method: str, path: str, payload: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        body = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self.config.base_url}{path}",
            data=body,
            method=method,
            headers={
                "Authorization": f"Bearer {self.config.api_key}",
                "Content-Type": "application/json",
                "User-Agent": "hy3-integration-check/1.0",
            },
        )
        try:
            status, raw = self.transport(request, self.config.timeout)
        except urllib.error.HTTPError as exc:
            details = _redact(
                exc.read().decode("utf-8", errors="replace"), self.config.api_key
            )
            raise CheckError(f"{path} 返回 HTTP {exc.code}: {details}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise CheckError(
                f"{path} 连接失败: {_redact(str(exc), self.config.api_key)}"
            ) from exc

        if not 200 <= status < 300:
            details = _redact(
                raw.decode("utf-8", errors="replace"), self.config.api_key
            )
            raise CheckError(f"{path} 返回 HTTP {status}: {details}")
        try:
            value = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise CheckError(f"{path} 返回的不是 JSON") from exc
        if not isinstance(value, dict):
            raise CheckError(f"{path} 返回 JSON 顶层不是对象")
        return value

    def check_models(self) -> int:
        response = self._request("GET", "/models")
        data = response.get("data")
        if not isinstance(data, list):
            raise CheckError("/models 响应缺少 data 数组")
        ids = {
            item.get("id")
            for item in data
            if isinstance(item, dict) and isinstance(item.get("id"), str)
        }
        if self.config.model not in ids:
            raise CheckError(f"/models 未返回 {self.config.model}")
        return len(ids)

    def check_chat(self) -> str:
        response = self._request(
            "POST",
            "/chat/completions",
            {
                "model": self.config.model,
                "messages": [{"role": "user", "content": "只回复 HY3_CHAT_OK"}],
                "temperature": 0,
                "max_tokens": 32,
            },
        )
        try:
            text = response["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise CheckError("Chat Completions 响应缺少 message.content") from exc
        if not isinstance(text, str) or not text.strip():
            raise CheckError("Chat Completions 返回空文本")
        return text.strip()

    def check_responses(self) -> str:
        response = self._request(
            "POST",
            "/responses",
            {
                "model": self.config.model,
                "input": "只回复 HY3_RESPONSES_OK",
                "max_output_tokens": 32,
            },
        )
        output_text = response.get("output_text")
        if isinstance(output_text, str) and output_text.strip():
            return output_text.strip()

        texts: list[str] = []
        for item in response.get("output", []):
            if not isinstance(item, dict):
                continue
            for content in item.get("content", []):
                if isinstance(content, dict) and isinstance(content.get("text"), str):
                    texts.append(content["text"])
        text = "".join(texts).strip()
        if not text:
            raise CheckError("Responses 响应缺少可解析文本")
        return text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--protocol",
        choices=("chat", "responses", "both"),
        default="both",
        help="要验证的生成协议，默认 both",
    )
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="只验证环境和 URL，不发送网络请求",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        config = Config.from_env(timeout=args.timeout, require_key=not args.dry_run)
        print(f"base_url={config.base_url}")
        print(f"model={config.model}")
        print(f"api_key={'configured' if config.api_key else 'not-set (dry-run)'}")
        if args.dry_run:
            print("dry_run=ok")
            return 0

        client = EndpointClient(config)
        model_count = client.check_models()
        print(f"models=ok ({model_count} available)")
        if args.protocol in {"chat", "both"}:
            print(f"chat=ok ({client.check_chat()[:80]})")
        if args.protocol in {"responses", "both"}:
            print(f"responses=ok ({client.check_responses()[:80]})")
        return 0
    except CheckError as exc:
        print(f"check_failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
