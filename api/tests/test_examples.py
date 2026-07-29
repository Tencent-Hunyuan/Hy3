from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path
from typing import Any

from api.examples.common import Hy3Settings
from api.tests.fakes import (
    FakeClient,
    FakeToolCall,
    FakeToolFunction,
    fake_chunk,
    fake_response,
)


EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "examples"


def load_example(name: str) -> Any:
    path = EXAMPLES_DIR / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"hy3_example_{name}", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load example: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


basic_chat = load_example("01_basic_chat")
streaming = load_example("02_streaming")
latency = load_example("03_latency_comparison")
tool_calling = load_example("04_tool_calling")
reasoning = load_example("05_reasoning_mode")
error_retry = load_example("06_error_handling_retry")


SETTINGS = Hy3Settings(
    provider="self_hosted",
    base_url="http://127.0.0.1:8000/v1",
    api_key="EMPTY",
    model="hy3",
    timeout=60.0,
)


class BasicChatTests(unittest.TestCase):
    def test_single_turn_parses_content_usage_and_finish_reason(self) -> None:
        client = FakeClient([
            fake_response(
                "量子计算使用量子力学规律处理信息。",
                usage={
                    "prompt_tokens": 12,
                    "completion_tokens": 18,
                    "total_tokens": 30,
                },
            )
        ])

        result = basic_chat.run_single_turn(
            client,
            SETTINGS,
            prompt="一句话解释量子计算。",
        )

        self.assertEqual(result["content"], "量子计算使用量子力学规律处理信息。")
        self.assertEqual(result["finish_reason"], "stop")
        self.assertEqual(result["usage"]["total_tokens"], 30)
        call = client.completions.calls[0]
        self.assertEqual(call["model"], "hy3")
        self.assertEqual(call["messages"], [
            {"role": "user", "content": "一句话解释量子计算。"}
        ])

    def test_multi_turn_sends_first_assistant_reply_in_second_request(self) -> None:
        client = FakeClient([
            fake_response("我推荐《三体》。"),
            fake_response("还可以阅读《盲视》。"),
        ])

        result = basic_chat.run_multi_turn(
            client,
            SETTINGS,
            first_prompt="推荐一本科幻小说。",
            follow_up="再推荐一本类似的。",
        )

        self.assertEqual(result["first_reply"], "我推荐《三体》。")
        self.assertEqual(result["second_reply"], "还可以阅读《盲视》。")
        second_messages = client.completions.calls[1]["messages"]
        self.assertEqual(second_messages[1], {
            "role": "assistant",
            "content": "我推荐《三体》。",
        })
        self.assertEqual(second_messages[2], {
            "role": "user",
            "content": "再推荐一本类似的。",
        })


class StreamingTests(unittest.TestCase):
    def test_stream_parser_handles_reasoning_content_usage_and_empty_choices(self) -> None:
        chunks = [
            fake_chunk(empty_choices=True),
            fake_chunk(reasoning_content="先分析"),
            fake_chunk(content="最终"),
            fake_chunk(content="答案", finish_reason="stop"),
            fake_chunk(
                empty_choices=True,
                usage={
                    "prompt_tokens": 10,
                    "completion_tokens": 20,
                    "total_tokens": 30,
                },
            ),
        ]

        result = streaming.consume_stream(chunks, print_chunks=False)

        self.assertEqual(result["reasoning_content"], "先分析")
        self.assertEqual(result["content"], "最终答案")
        self.assertEqual(result["finish_reason"], "stop")
        self.assertEqual(result["usage"]["total_tokens"], 30)
        self.assertEqual(result["chunk_count"], 5)

    def test_stream_request_enables_usage_and_provider_reasoning(self) -> None:
        client = FakeClient([[fake_chunk(content="你好", finish_reason="stop")]])

        result = streaming.run_stream(
            client,
            SETTINGS,
            prompt="你好",
            print_chunks=False,
        )

        self.assertEqual(result["content"], "你好")
        call = client.completions.calls[0]
        self.assertTrue(call["stream"])
        self.assertEqual(call["stream_options"], {"include_usage": True})
        self.assertEqual(
            call["extra_body"],
            {"chat_template_kwargs": {"reasoning_effort": "no_think"}},
        )


class LatencyComparisonTests(unittest.TestCase):
    def test_measures_non_streaming_total_and_streaming_ttft(self) -> None:
        client = FakeClient([
            fake_response(
                "完整回答",
                usage={
                    "prompt_tokens": 8,
                    "completion_tokens": 12,
                    "total_tokens": 20,
                },
            ),
            [
                fake_chunk(empty_choices=True),
                fake_chunk(content="流"),
                fake_chunk(content="式", finish_reason="stop"),
                fake_chunk(
                    empty_choices=True,
                    usage={
                        "prompt_tokens": 8,
                        "completion_tokens": 12,
                        "total_tokens": 20,
                    },
                ),
            ],
        ])
        times = iter([0.0, 3.0, 10.0, 12.0, 16.0])

        result = latency.compare_latency(
            client,
            SETTINGS,
            prompt="解释 Transformer。",
            clock=lambda: next(times),
        )

        self.assertEqual(result["non_streaming"]["total_seconds"], 3.0)
        self.assertEqual(result["streaming"]["ttft_seconds"], 2.0)
        self.assertEqual(result["streaming"]["total_seconds"], 6.0)
        self.assertEqual(result["streaming"]["content"], "流式")
        self.assertEqual(result["non_streaming"]["finish_reason"], "stop")
        self.assertEqual(result["non_streaming"]["usage"]["total_tokens"], 20)
        self.assertEqual(result["streaming"]["finish_reason"], "stop")
        self.assertEqual(result["streaming"]["usage"]["total_tokens"], 20)

    def test_empty_stream_has_no_ttft(self) -> None:
        client = FakeClient([
            fake_response("完整回答"),
            [fake_chunk(empty_choices=True)],
        ])
        times = iter([0.0, 1.0, 2.0, 4.0])

        result = latency.compare_latency(
            client,
            SETTINGS,
            prompt="hello",
            clock=lambda: next(times),
        )

        self.assertIsNone(result["streaming"]["ttft_seconds"])
        self.assertEqual(result["streaming"]["total_seconds"], 2.0)


class ToolCallingTests(unittest.TestCase):
    @staticmethod
    def weather(location: str) -> dict[str, object]:
        return {"location": location, "temperature": 30, "condition": "晴"}

    def test_tool_loop_preserves_assistant_reasoning_and_returns_tool_result(self) -> None:
        call = FakeToolCall(
            id="call_weather",
            function=FakeToolFunction(
                name="get_weather",
                arguments='{"location": "广州"}',
            ),
        )
        client = FakeClient([
            fake_response(
                None,
                reasoning_content="需要查询天气。",
                tool_calls=[call],
                finish_reason="tool_calls",
            ),
            fake_response(
                "广州 30°C，晴。",
                usage={
                    "prompt_tokens": 40,
                    "completion_tokens": 15,
                    "total_tokens": 55,
                },
            ),
        ])

        result = tool_calling.run_tool_loop(
            client,
            SETTINGS,
            user_prompt="广州天气如何？",
            tools=tool_calling.WEATHER_TOOLS,
            tool_registry={"get_weather": self.weather},
        )

        self.assertEqual(result["content"], "广州 30°C，晴。")
        self.assertEqual(result["rounds"], 2)
        self.assertEqual(result["finish_reason"], "stop")
        self.assertEqual(result["usage"]["total_tokens"], 55)
        second_messages = client.completions.calls[1]["messages"]
        assistant_message = second_messages[1]
        self.assertEqual(
            assistant_message["reasoning_content"],
            "需要查询天气。",
        )
        self.assertEqual(
            assistant_message["tool_calls"][0]["id"],
            "call_weather",
        )
        tool_message = second_messages[2]
        self.assertEqual(tool_message["role"], "tool")
        self.assertEqual(tool_message["tool_call_id"], "call_weather")
        self.assertIn('"temperature": 30', tool_message["content"])

    def test_single_tool_call_returns_complete_requested_tool_data(self) -> None:
        call = FakeToolCall(
            id="call_weather",
            function=FakeToolFunction(
                name="get_weather",
                arguments='{"location": "北京"}',
            ),
        )
        client = FakeClient([
            fake_response(
                None,
                reasoning_content="需要天气信息。",
                tool_calls=[call],
                finish_reason="tool_calls",
                usage={
                    "prompt_tokens": 20,
                    "completion_tokens": 10,
                    "total_tokens": 30,
                },
            )
        ])

        result = tool_calling.request_tool_calls(
            client,
            SETTINGS,
            user_prompt="北京天气如何？",
            tools=tool_calling.WEATHER_TOOLS,
        )

        self.assertEqual(result["finish_reason"], "tool_calls")
        self.assertEqual(result["usage"]["total_tokens"], 30)
        self.assertEqual(
            result["assistant_message"]["reasoning_content"],
            "需要天气信息。",
        )
        self.assertEqual(
            result["assistant_message"]["tool_calls"][0]["function"]["name"],
            "get_weather",
        )

    def test_unknown_tool_is_returned_as_structured_error(self) -> None:
        call = FakeToolCall(
            id="call_unknown",
            function=FakeToolFunction(name="delete_files", arguments="{}"),
        )
        client = FakeClient([
            fake_response(None, tool_calls=[call], finish_reason="tool_calls"),
            fake_response("该工具不可用。"),
        ])

        tool_calling.run_tool_loop(
            client,
            SETTINGS,
            user_prompt="执行未知工具",
            tools=tool_calling.WEATHER_TOOLS,
            tool_registry={},
        )

        tool_message = client.completions.calls[1]["messages"][2]
        self.assertIn('"error"', tool_message["content"])
        self.assertIn("delete_files", tool_message["content"])

    def test_tool_loop_stops_at_max_rounds(self) -> None:
        call = FakeToolCall(
            id="call_weather",
            function=FakeToolFunction(
                name="get_weather",
                arguments='{"location": "广州"}',
            ),
        )
        client = FakeClient([
            fake_response(None, tool_calls=[call], finish_reason="tool_calls"),
        ])

        with self.assertRaisesRegex(RuntimeError, "maximum tool rounds"):
            tool_calling.run_tool_loop(
                client,
                SETTINGS,
                user_prompt="持续调用工具",
                tools=tool_calling.WEATHER_TOOLS,
                tool_registry={"get_weather": self.weather},
                max_rounds=1,
            )


class ReasoningModeTests(unittest.TestCase):
    def test_cloud_reasoning_uses_top_level_extra_body(self) -> None:
        cloud = Hy3Settings(
            provider="tokenhub",
            base_url="https://tokenhub.tencentmaas.com/v1",
            api_key="test-key",
            model="hy3",
            timeout=60.0,
        )
        client = FakeClient([
            fake_response(
                "答案是 7.5 小时。",
                reasoning_content="先计算净注水速度。",
                usage={
                    "prompt_tokens": 18,
                    "completion_tokens": 42,
                    "total_tokens": 60,
                },
            )
        ])

        result = reasoning.run_reasoning_mode(
            client,
            cloud,
            prompt="求水池注满时间。",
            effort="high",
        )

        self.assertEqual(result["reasoning_content"], "先计算净注水速度。")
        self.assertEqual(result["content"], "答案是 7.5 小时。")
        self.assertEqual(result["usage"]["total_tokens"], 60)
        call = client.completions.calls[0]
        self.assertEqual(call["extra_body"], {"reasoning_effort": "high"})
        self.assertGreaterEqual(call["max_tokens"], 16000)

    def test_self_hosted_reasoning_uses_chat_template_kwargs(self) -> None:
        client = FakeClient([fake_response("直接回答。")])

        reasoning.run_reasoning_mode(
            client,
            SETTINGS,
            prompt="简单问题",
            effort="no_think",
        )

        self.assertEqual(
            client.completions.calls[0]["extra_body"],
            {"chat_template_kwargs": {"reasoning_effort": "no_think"}},
        )


class ErrorHandlingRetryTests(unittest.TestCase):
    class HttpError(RuntimeError):
        def __init__(self, status_code: int) -> None:
            super().__init__(f"HTTP {status_code}")
            self.status_code = status_code

    def test_rate_limit_retries_then_returns_parsed_response(self) -> None:
        client = FakeClient([
            self.HttpError(429),
            fake_response(
                "重试成功。",
                usage={
                    "prompt_tokens": 5,
                    "completion_tokens": 6,
                    "total_tokens": 11,
                },
            ),
        ])
        delays: list[float] = []
        retry_events: list[dict[str, object]] = []

        result = error_retry.run_chat_with_retry(
            client,
            SETTINGS,
            prompt="hello",
            max_attempts=3,
            sleep_fn=delays.append,
            random_fn=lambda: 0.0,
            on_retry=retry_events.append,
        )

        self.assertEqual(result["content"], "重试成功。")
        self.assertEqual(result["usage"]["total_tokens"], 11)
        self.assertEqual(len(client.completions.calls), 2)
        self.assertEqual(delays, [1.0])
        self.assertEqual(retry_events[0]["status_code"], 429)

    def test_authentication_error_is_not_retried(self) -> None:
        client = FakeClient([self.HttpError(401), fake_response("不应调用")])

        with self.assertRaises(self.HttpError):
            error_retry.run_chat_with_retry(
                client,
                SETTINGS,
                prompt="hello",
                max_attempts=3,
                sleep_fn=lambda _: self.fail("401 must not sleep"),
            )

        self.assertEqual(len(client.completions.calls), 1)


if __name__ == "__main__":
    unittest.main()
