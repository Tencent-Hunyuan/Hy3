"""Thin wrapper around the Hy3 OpenAI-compatible endpoint (vLLM / SGLang).

Hy3 exposes a per-request `reasoning_effort` switch via chat_template_kwargs:
  "no_think"  -> direct response (cheap, fast; bulk summarization)
  "low"       -> light reasoning (interactive clarification)
  "high"      -> deep chain-of-thought (planning, writing, verification)
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Optional

from openai import OpenAI


@dataclass
class LLMConfig:
    base_url: str = "https://tokenhub.tencentmaas.com/v1"
    api_key: str = "hunyuan_api_key"
    model: str = "hy3"
    temperature: float = 0.9
    top_p: float = 1.0
    reasoning_effort: dict = field(default_factory=dict)


class LLMClient:
    def __init__(self, cfg: LLMConfig):
        self.cfg = cfg
        self.client = OpenAI(base_url=cfg.base_url, api_key=cfg.api_key)
        self.total_calls = 0
        self.total_prompt_tokens = 0
        self.total_completion_tokens = 0

    def chat(
        self,
        messages: list[dict],
        stage: str = "plan",
        max_tokens: int = 8192,
        json_mode: bool = False,
        retries: int = 3,
    ) -> str:
        """Single chat completion with stage-appropriate reasoning effort."""
        effort = self.cfg.reasoning_effort.get(stage, "high")
        extra_body: dict[str, Any] = {
            "chat_template_kwargs": {"reasoning_effort": effort}
        }
        kwargs: dict[str, Any] = dict(
            model=self.cfg.model,
            messages=messages,
            temperature=self.cfg.temperature,
            top_p=self.cfg.top_p,
            max_tokens=max_tokens,
            extra_body=extra_body,
        )
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        last_err: Optional[Exception] = None
        for attempt in range(retries):
            try:
                resp = self.client.chat.completions.create(**kwargs)
                self.total_calls += 1
                if resp.usage:
                    self.total_prompt_tokens += resp.usage.prompt_tokens or 0
                    self.total_completion_tokens += resp.usage.completion_tokens or 0
                return resp.choices[0].message.content or ""
            except Exception as e:  # noqa: BLE001
                last_err = e
                time.sleep(2**attempt)
        raise RuntimeError(f"LLM call failed after {retries} attempts: {last_err}")

    def chat_json(self, messages: list[dict], stage: str = "plan", max_tokens: int = 8192) -> Any:
        """Chat completion that must return parseable JSON. Repairs once on failure."""
        text = self.chat(messages, stage=stage, max_tokens=max_tokens, json_mode=True)
        try:
            return _loads_lenient(text)
        except ValueError:
            repair = self.chat(
                [
                    {"role": "system", "content": "Fix the following into strictly valid JSON. Output ONLY the JSON."},
                    {"role": "user", "content": text},
                ],
                stage="summarize",
                max_tokens=max_tokens,
                json_mode=True,
            )
            return _loads_lenient(repair)

    @property
    def usage(self) -> dict:
        return {
            "calls": self.total_calls,
            "prompt_tokens": self.total_prompt_tokens,
            "completion_tokens": self.total_completion_tokens,
        }


def _loads_lenient(text: str) -> Any:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else text
        if text.endswith("```"):
            text = text[: -3]
        text = text.strip()
        if text.startswith("json"):
            text = text[4:].strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        # try to find the outermost JSON object/array
        for open_c, close_c in (("{", "}"), ("[", "]")):
            start, end = text.find(open_c), text.rfind(close_c)
            if start != -1 and end > start:
                try:
                    return json.loads(text[start : end + 1])
                except json.JSONDecodeError:
                    continue
        raise ValueError(f"Not valid JSON: {e}") from e
