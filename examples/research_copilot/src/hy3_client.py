from __future__ import annotations
from collections.abc import Iterator
from typing import Any, cast

from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam
from tenacity import retry, stop_after_attempt, wait_exponential

class Hy3Client:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
    ) -> None:
        self.model = model

        self._client = OpenAI(
            base_url=base_url.rstrip("/"),
            api_key=api_key,
        )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(
            multiplier=1,
            min=1,
            max=8,
        ),
        reraise=True,
    )
    def complete(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.2,
        max_tokens: int = 2048,
        reasoning_effort: str = "medium",
    ) -> str:
        """发送非流式请求并返回完整文本。"""

        # 把普通字典消息转换为 OpenAI SDK 要求的消息类型。
        typed_messages = cast(
            list[ChatCompletionMessageParam],
            messages,
        )

        response = self._client.chat.completions.create(
            model=self.model,
            messages=typed_messages,
            temperature=temperature,
            top_p=1.0,
            max_tokens=max_tokens,
            extra_body={
                "chat_template_kwargs": {
                    "reasoning_effort": reasoning_effort,
                }
            },
        )

        content = response.choices[0].message.content

        if not content:
            raise RuntimeError("Hy3 API 返回了空内容。")

        return content

    def stream(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.2,
        max_tokens: int = 2048,
        reasoning_effort: str = "medium",
    ) -> Iterator[str]:
        """发送流式请求，并逐段返回生成文本。"""

        typed_messages = cast(
            list[ChatCompletionMessageParam],
            messages,
        )

        response = self._client.chat.completions.create(
            model=self.model,
            messages=typed_messages,
            temperature=temperature,
            top_p=1.0,
            max_tokens=max_tokens,
            stream=True,
            extra_body={
                "chat_template_kwargs": {
                    "reasoning_effort": reasoning_effort,
                }
            },
        )

        for chunk in response:
            if not chunk.choices:
                continue

            delta = chunk.choices[0].delta.content

            if delta:
                yield delta