from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
from openai import APIStatusError

EXAMPLES_DIR = Path(__file__).resolve().parents[1]
REPOSITORY_ROOT = EXAMPLES_DIR.parents[1]
sys.path.insert(0, str(EXAMPLES_DIR))

from common import (  # noqa: E402
    Hy3Config,
    StreamAccumulator,
    assistant_message_dict,
    completion_summary,
    reasoning_extra_body,
)


def load_script(filename: str) -> Any:
    path = EXAMPLES_DIR / filename
    spec = importlib.util.spec_from_file_location(path.stem, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[path.stem] = module
    spec.loader.exec_module(module)
    return module


def ns(**kwargs: Any) -> SimpleNamespace:
    return SimpleNamespace(**kwargs)


def test_config_defaults_to_tokenhub_and_requires_key() -> None:
    config = Hy3Config.from_env({"HY3_API_KEY": "test-only"})
    assert config.base_url == "https://tokenhub.tencentmaas.com/v1"
    assert config.api_style == "tokenhub"
    assert config.model == "hy3"


def test_self_hosted_config_uses_empty_key_and_strips_slash() -> None:
    config = Hy3Config.from_env(
        {
            "HY3_BASE_URL": "http://127.0.0.1:8000/v1/",
            "HY3_API_STYLE": "self_hosted",
        }
    )
    assert config.base_url == "http://127.0.0.1:8000/v1"
    assert config.api_key == "EMPTY"


def test_reasoning_parameters_are_backend_specific() -> None:
    tokenhub = Hy3Config("https://example.test/v1", "x", "hy3", "tokenhub", 10)
    local = Hy3Config("http://localhost:8000/v1", "EMPTY", "hy3", "self_hosted", 10)

    assert reasoning_extra_body(tokenhub, enabled=False) == {
        "thinking": {"type": "disabled"}
    }
    assert reasoning_extra_body(tokenhub, enabled=True, effort="high") == {
        "thinking": {"type": "enabled"},
        "reasoning_effort": "high",
    }
    assert reasoning_extra_body(local, enabled=False) == {
        "chat_template_kwargs": {"reasoning_effort": "no_think"}
    }
    assert reasoning_extra_body(local, enabled=True, effort="low") == {
        "chat_template_kwargs": {"reasoning_effort": "low"}
    }


def test_completion_summary_parses_optional_fields() -> None:
    completion = ns(
        id="chatcmpl-test",
        model="hy3",
        choices=[
            ns(
                message=ns(
                    content="answer",
                    reasoning_content="plan",
                    tool_calls=[],
                ),
                finish_reason="stop",
            )
        ],
        usage=ns(
            model_dump=lambda **_: {
                "prompt_tokens": 2,
                "completion_tokens": 3,
                "total_tokens": 5,
            }
        ),
    )
    result = completion_summary(completion)
    assert result["content"] == "answer"
    assert result["reasoning_content"] == "plan"
    assert result["usage"]["total_tokens"] == 5


def test_assistant_message_preserves_reasoning_and_tools() -> None:
    message = {
        "role": "assistant",
        "content": None,
        "reasoning_content": "plan",
        "tool_calls": [{"id": "call_1"}],
        "refusal": None,
    }
    assert assistant_message_dict(message) == {
        "role": "assistant",
        "content": None,
        "reasoning_content": "plan",
        "tool_calls": [{"id": "call_1"}],
    }


def test_stream_accumulator_handles_empty_and_fragmented_chunks() -> None:
    chunks = [
        ns(choices=[], usage=None),
        ns(
            choices=[
                ns(
                    delta=ns(
                        content="Hello ",
                        reasoning_content="plan ",
                        tool_calls=[
                            ns(
                                index=0,
                                id="call_",
                                type="function",
                                function=ns(name="get_", arguments='{"city":'),
                            )
                        ],
                    ),
                    finish_reason=None,
                )
            ],
            usage=None,
        ),
        ns(
            choices=[
                ns(
                    delta=ns(
                        content="world",
                        reasoning_content="carefully",
                        tool_calls=[
                            ns(
                                index=0,
                                id="1",
                                type=None,
                                function=ns(name="weather", arguments='"深圳"}'),
                            )
                        ],
                    ),
                    finish_reason="tool_calls",
                )
            ],
            usage=None,
        ),
        ns(choices=[], usage={"total_tokens": 12}),
    ]
    accumulator = StreamAccumulator()
    for chunk in chunks:
        accumulator.add_chunk(chunk)
    result = accumulator.result()
    assert result["content"] == "Hello world"
    assert result["reasoning_content"] == "plan carefully"
    assert result["finish_reason"] == "tool_calls"
    assert result["usage"] == {"total_tokens": 12}
    assert result["tool_calls"][0] == {
        "id": "call_1",
        "type": "function",
        "function": {"name": "get_weather", "arguments": '{"city":"深圳"}'},
    }


def test_tool_dispatcher_accepts_known_call_and_rejects_unknown_call() -> None:
    module = load_script("04_tool_calling.py")
    known = ns(
        id="call_1",
        function=ns(name="get_weather", arguments='{"city":"深圳"}'),
    )
    result = module.execute_tool_call(known)
    assert result["tool_call_id"] == "call_1"
    assert json.loads(result["content"])["condition"].endswith("（演示数据）")

    unknown = ns(id="call_2", function=ns(name="run_shell", arguments="{}"))
    try:
        module.execute_tool_call(unknown)
    except ValueError as exc:
        assert "unknown tool" in str(exc)
    else:
        raise AssertionError("Unknown tools must be rejected")


def test_retry_is_bounded_and_uses_injected_waits() -> None:
    module = load_script("06_error_handling.py")
    request = httpx.Request("POST", "https://example.test/v1/chat/completions")
    response = httpx.Response(503, request=request)
    error = APIStatusError("temporary", response=response, body=None)
    attempts = 0
    waits: list[float] = []

    def operation() -> str:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise error
        return "ok"

    result = module.call_with_retry(
        operation,
        max_attempts=4,
        base_delay=1,
        sleep=waits.append,
        random_unit=lambda: 0.25,
    )
    assert result == "ok"
    assert attempts == 3
    assert waits == [1.25, 2.25]


def test_every_example_has_script_guide_and_required_sections() -> None:
    stems = [
        "01_basic_chat",
        "02_streaming",
        "03_latency_compare",
        "04_tool_calling",
        "05_reasoning_mode",
        "06_error_handling",
    ]
    for stem in stems:
        assert (EXAMPLES_DIR / f"{stem}.py").is_file()
        guide = (EXAMPLES_DIR / f"{stem}.md").read_text(encoding="utf-8")
        assert "完整请求" in guide
        assert "响应" in guide
        assert "示例输出" in guide


def test_relative_markdown_links_resolve() -> None:
    markdown_files = [
        REPOSITORY_ROOT / "quickstart.md",
        EXAMPLES_DIR / "README.md",
        *sorted(EXAMPLES_DIR.glob("[0-9][0-9]_*.md")),
    ]
    link_pattern = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
    for markdown_file in markdown_files:
        for target in link_pattern.findall(markdown_file.read_text(encoding="utf-8")):
            if target.startswith(("http://", "https://", "#")):
                continue
            path_text = target.split("#", 1)[0]
            assert (markdown_file.parent / path_text).resolve().exists(), (
                f"Broken link in {markdown_file}: {target}"
            )


def test_examples_do_not_contain_secret_shaped_literals() -> None:
    secret_pattern = re.compile(r"\bsk-[A-Za-z0-9_-]{12,}\b")
    for path in EXAMPLES_DIR.rglob("*"):
        if path.is_file() and path.suffix in {".py", ".md", ".example"}:
            assert not secret_pattern.search(path.read_text(encoding="utf-8"))
