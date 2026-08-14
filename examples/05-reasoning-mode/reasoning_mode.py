"""
Hy3 API Example 05: Reasoning Mode (Thinking On/Off)

This script demonstrates:
  1. Fast thinking (no_think): direct response, no reasoning chain
  2. Deep thinking (high): full chain-of-thought before answering
  3. Side-by-side comparison of both modes on the same query
  4. Extracting reasoning_content from both non-streaming and streaming

Prerequisites:
  pip install openai
  A valid Hy3 API key. See quickstart.md for setup instructions.
"""

import time
from openai import OpenAI


def create_client() -> OpenAI:
    """Create and return an OpenAI client configured for Hy3."""
    return OpenAI(
        base_url="https://tokenhub.tencentmaas.com/v1",
        api_key="YOUR_API_KEY",
    )


def print_separator(title: str) -> None:
    """Print a formatted section separator."""
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}")


# =============================================================================
# Test queries — simple vs complex
# =============================================================================

QUERIES = {
    "simple": "请用一句话解释什么是递归。",
    "medium": "请用 Python 写一个函数检查一个字符串是否是回文。",
    "complex": (
        "一个农夫需要将一只狼、一只羊和一棵白菜运过河。"
        "船每次只能带一样东西。如果农夫不在，狼会吃羊，羊会吃白菜。"
        "请设计一个安全的运输方案，用步骤说明。"
    ),
}


# =============================================================================
# 1. Non-streaming: Compare no_think vs high
# =============================================================================

def compare_non_streaming(client: OpenAI, query: str) -> None:
    """Compare no_think vs high reasoning modes (non-streaming)."""
    print(f"\n  Query: {query[:80]}...")

    for effort, label in [("no_think", "快思考 (no_think)"), ("high", "慢思考 (high)")]:
        print(f"\n  {'─' * 50}")
        print(f"  [{label}]")

        start_time = time.time()

        try:
            response = client.chat.completions.create(
                model="hy3",
                messages=[{"role": "user", "content": query}],
                temperature=0.5,
                top_p=1.0,
                extra_body={"reasoning_effort": effort},
            )
        except Exception as e:
            print(f"  ⚠️  Error: {e}")
            continue

        elapsed = time.time() - start_time
        message = response.choices[0].message

        # Extract reasoning content
        reasoning = getattr(message, "reasoning_content", None)

        if reasoning:
            print(f"  [思考过程] ({len(reasoning)} chars):")
            # Show first 500 chars of reasoning
            preview = reasoning[:500]
            if len(reasoning) > 500:
                preview += f"\n  ... (truncated, total {len(reasoning)} chars)"
            print(f"  {preview}")
            print()

        content = message.content or "(无文本输出)"
        print(f"  [最终回答] ({len(content)} chars):")
        print(f"  {content[:500]}")

        if len(content) > 500:
            print(f"  ... (truncated, total {len(content)} chars)")

        print(f"\n  📊 用时: {elapsed:.2f}s | 总 tokens: {response.usage.total_tokens}")


# =============================================================================
# 2. Streaming: Extract reasoning content from stream
# =============================================================================

def streaming_with_reasoning(client: OpenAI, query: str) -> None:
    """Demonstrate streaming with reasoning_content extraction (high mode)."""
    print(f"\n  Query: {query[:80]}...")

    stream = client.chat.completions.create(
        model="hy3",
        messages=[{"role": "user", "content": query}],
        temperature=0.5,
        top_p=1.0,
        stream=True,
        extra_body={"reasoning_effort": "high"},
    )

    reason_buffer = ""
    content_buffer = ""
    ttft = None
    start_time = time.time()
    in_reasoning = True

    for chunk in stream:
        delta = chunk.choices[0].delta

        # Extract reasoning content
        reasoning = getattr(delta, "reasoning_content", None)
        if reasoning:
            if ttft is None:
                ttft = time.time() - start_time
                print(f"\n  ⏱  TTFT (reasoning): {ttft:.2f}s")
            reason_buffer += reasoning
            # Show hint that reasoning is being generated
            if len(reason_buffer) % 100 < len(reasoning):
                print(".", end="", flush=True)

        # Extract main content
        if delta.content:
            if in_reasoning:
                in_reasoning = False
                print(f"\n  [思考过程结束，开始输出回答]")

            if not content_buffer:
                # First content token — if no reasoning appeared
                if ttft is None:
                    ttft = time.time() - start_time
                    print(f"\n  ⏱  TTFT (content): {ttft:.2f}s")

            content_buffer += delta.content
            print(delta.content, end="", flush=True)

    elapsed = time.time() - start_time

    print(f"\n\n  📊 统计:")
    print(f"     总耗时:      {elapsed:.2f}s")
    print(f"     首 token 延迟: {ttft:.2f}s" if ttft else "     N/A")
    print(f"     思考内容:    {len(reason_buffer)} chars")
    print(f"     回答内容:    {len(content_buffer)} chars")


# =============================================================================
# 3. Quick comparison summary
# =============================================================================

def run_comparison_summary(client: OpenAI) -> None:
    """Run a quick comparison of all three modes on a complex query."""
    print(f"\n  Query: {QUERIES['complex'][:80]}...")

    results = {}
    for effort, label in [
        ("no_think", "no_think"),
        ("low", "low"),
        ("high", "high"),
    ]:
        print(f"\n  Running {label}... ", end="", flush=True)
        start = time.time()

        try:
            response = client.chat.completions.create(
                model="hy3",
                messages=[{"role": "user", "content": QUERIES["complex"]}],
                temperature=0.5,
                extra_body={"reasoning_effort": effort},
            )
            elapsed = time.time() - start
            message = response.choices[0].message
            reasoning_len = len(getattr(message, "reasoning_content", None) or "")
            content_len = len(message.content or "")

            results[label] = {
                "time": elapsed,
                "reasoning_chars": reasoning_len,
                "content_chars": content_len,
                "total_tokens": response.usage.total_tokens,
            }
            print(f"{elapsed:.1f}s, {response.usage.total_tokens} tokens")
        except Exception as e:
            print(f"Error: {e}")
            results[label] = None

    # Print summary table
    print(f"\n  {'─' * 55}")
    print(f"  {'模式':<12} {'耗时':>8} {'总tokens':>10} {'思考字数':>10} {'回答字数':>10}")
    print(f"  {'─' * 55}")
    for mode, r in results.items():
        if r:
            print(f"  {mode:<12} {r['time']:>7.2f}s {r['total_tokens']:>10} "
                  f"{r['reasoning_chars']:>10} {r['content_chars']:>10}")
    print(f"  {'─' * 55}")


# =============================================================================
# Main
# =============================================================================

if __name__ == "__main__":
    client = create_client()
    print("Hy3 API Example 05: Reasoning Mode")
    print(f"Server: {client.base_url}")

    # Compare no_think vs high on simple query
    print_separator("1. 非流式对比：no_think vs high（简单问题）")
    compare_non_streaming(client, QUERIES["simple"])

    time.sleep(0.5)

    # Streaming with reasoning
    print_separator("2. 流式 + 思考模式（复杂问题）")
    streaming_with_reasoning(client, QUERIES["complex"])

    time.sleep(0.5)

    # Full mode comparison
    print_separator("3. 三模式对比汇总")
    run_comparison_summary(client)

    print_separator("Done")
    print("All reasoning mode scenarios completed successfully.")
