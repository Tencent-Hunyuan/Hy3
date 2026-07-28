"""OpenAI 兼容 Provider：封装云端 API、本地 Hy3/vLLM、以及任意 OpenAI 兼容端点。

实现统一的 chat / chat_stream 接口，供 LLMClient 委托调用。
"""
from __future__ import annotations

import json
from openai import OpenAI

from agent.llm_client import ChatResult, ToolCall


class OpenAIProvider:
    """OpenAI 兼容 chat 接口封装。"""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        reasoning_effort: str | None = None,
    ) -> None:
        self.model = model
        self.reasoning_effort = reasoning_effort
        self._client = OpenAI(base_url=base_url, api_key=api_key)

    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> ChatResult:
        kwargs: dict = {"model": self.model, "messages": messages}
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"
        if self.reasoning_effort:
            kwargs["extra_body"] = {
                "chat_template_kwargs": {"reasoning_effort": self.reasoning_effort}
            }

        resp = self._client.chat.completions.create(**kwargs)
        msg = resp.choices[0].message

        tcs: list[ToolCall] = []
        if msg.tool_calls:
            for tc in msg.tool_calls:
                raw = tc.function.arguments or "{}"
                try:
                    args = json.loads(raw)
                except json.JSONDecodeError:
                    args = {}
                tcs.append(ToolCall(id=tc.id, name=tc.function.name, arguments=args))

        return ChatResult(
            content=msg.content or "",
            tool_calls=tcs,
            reasoning_content=getattr(msg, "reasoning_content", "") or "",
        )

    def chat_stream(self, messages: list[dict], tools: list[dict] | None = None):
        kwargs: dict = {"model": self.model, "messages": messages, "stream": True}
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"
        if self.reasoning_effort:
            kwargs["extra_body"] = {
                "chat_template_kwargs": {"reasoning_effort": self.reasoning_effort}
            }

        stream = self._client.chat.completions.create(**kwargs)
        content_parts: list[str] = []
        reasoning_parts: list[str] = []
        tc_acc: dict[int, dict] = {}
        for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            rc = getattr(delta, "reasoning_content", None)
            if rc:
                reasoning_parts.append(rc)
                yield {"type": "reasoning", "content": rc}
            if getattr(delta, "content", None):
                content_parts.append(delta.content)
                yield {"type": "token", "content": delta.content}
            tcs = getattr(delta, "tool_calls", None)
            if tcs:
                for tc in tcs:
                    idx = getattr(tc, "index", 0)
                    slot = tc_acc.setdefault(
                        idx, {"id": "", "name": "", "arguments": ""}
                    )
                    tc_id = getattr(tc, "id", None)
                    if tc_id:
                        slot["id"] = tc_id
                    fn = getattr(tc, "function", None)
                    if fn and getattr(fn, "name", None):
                        slot["name"] = fn.name
                    if fn and getattr(fn, "arguments", None):
                        slot["arguments"] += fn.arguments

        tool_calls: list[ToolCall] = []
        for idx in sorted(tc_acc):
            slot = tc_acc[idx]
            try:
                args = json.loads(slot["arguments"]) if slot["arguments"] else {}
            except json.JSONDecodeError:
                args = {}
            tool_calls.append(
                ToolCall(id=slot["id"], name=slot["name"], arguments=args)
            )
        yield {
            "type": "done",
            "result": ChatResult(
                content="".join(content_parts),
                tool_calls=tool_calls,
                reasoning_content="".join(reasoning_parts),
            ),
        }
