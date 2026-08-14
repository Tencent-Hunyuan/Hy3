"""
Hy3 API Example 03: Non-Streaming vs Streaming Latency Comparison

This script demonstrates:
  1. Measuring end-to-end latency for non-streaming requests
  2. Measuring TTFT (Time to First Token) for streaming requests
  3. Side-by-side comparison of performance metrics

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
# Test prompts of varying length
# =============================================================================

PROMPTS = {
    "short": "解释什么是递归。",
    "medium": (
        "请详细介绍面向对象编程的三大特性：封装、继承、多态。"
        "每个特性给出一个 Python 代码示例。"
    ),
    "long": (
        "请详细对比分析 Python 和 Go 语言在以下方面的异同：\n"
        "1. 类型系统（静态 vs 动态类型）\n"
        "2. 并发模型（GIL vs Goroutine）\n"
        "3. 错误处理（异常 vs error 返回值）\n"
        "4. 包管理和依赖\n"
        "5. 性能特点\n"
        "6. 适合的应用场景\n\n"
        "请用表格总结对比。"
    ),
}


# =============================================================================
# Non-Streaming Request
# =============================================================================

def run_non_streaming(client: OpenAI, prompt: str) -> dict:
    """Run a non-streaming request and return timing metrics."""
    start_time = time.time()

    response = client.chat.completions.create(
        model="hy3",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.9,
        top_p=1.0,
        stream=False,
    )

    elapsed = time.time() - start_time
    usage = response.usage

    return {
        "mode": "non-streaming",
        "total_time_s": elapsed,
        "prompt_tokens": usage.prompt_tokens,
        "completion_tokens": usage.completion_tokens,
        "total_tokens": usage.total_tokens,
        "tps": usage.completion_tokens / elapsed if elapsed > 0 else 0,
        "content": response.choices[0].message.content,
    }


# =============================================================================
# Streaming Request
# =============================================================================

def run_streaming(client: OpenAI, prompt: str) -> dict:
    """Run a streaming request and return timing metrics including TTFT."""
    start_time = time.time()
    ttft = None
    full_content = ""
    chunk_count = 0
    completion_tokens = 0

    stream = client.chat.completions.create(
        model="hy3",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.9,
        top_p=1.0,
        stream=True,
    )

    for chunk in stream:
        chunk_count += 1
        delta = chunk.choices[0].delta

        # Record TTFT on first content chunk
        if ttft is None and delta.content:
            ttft = time.time() - start_time

        if delta.content:
            full_content += delta.content

        # Usage is only available in the final chunk
        if hasattr(chunk, "usage") and chunk.usage:
            completion_tokens = chunk.usage.completion_tokens

    total_time = time.time() - start_time
    generation_time = total_time - (ttft or 0)

    return {
        "mode": "streaming",
        "total_time_s": total_time,
        "ttft_s": ttft,
        "generation_time_s": generation_time,
        "completion_tokens": completion_tokens,
        "chunk_count": chunk_count,
        "tps": completion_tokens / generation_time if generation_time > 0 else 0,
        "content": full_content,
    }


# =============================================================================
# Comparison
# =============================================================================

def print_metrics(label: str, metrics: dict) -> None:
    """Print metrics for a single run."""
    print(f"\n  [{label}]")
    print(f"    Mode: {metrics['mode']}")

    if metrics["mode"] == "non-streaming":
        print(f"    Total time:        {metrics['total_time_s']:.2f}s")
        print(f"    Completion tokens: {metrics['completion_tokens']}")
        print(f"    TPS (avg):         {metrics['tps']:.1f} tokens/s")
    else:
        print(f"    TTFT:              {metrics['ttft_s']:.2f}s")
        print(f"    Generation time:   {metrics['generation_time_s']:.2f}s")
        print(f"    Total time:        {metrics['total_time_s']:.2f}s")
        print(f"    Chunks received:   {metrics['chunk_count']}")
        print(f"    Completion tokens: {metrics['completion_tokens']}")
        print(f"    TPS (avg):         {metrics['tps']:.1f} tokens/s")


def print_comparison(non: dict, streaming: dict) -> None:
    """Print a side-by-side comparison."""
    print(f"\n  {'─' * 50}")
    print(f"  {'指标':<24} {'非流式':>12} {'流式':>12}")
    print(f"  {'─' * 50}")
    print(f"  {'总耗时':<24} {non['total_time_s']:>11.2f}s {streaming['total_time_s']:>11.2f}s")
    print(f"  {'首 Token 时延 (TTFT)':<24} {'N/A':>12} {streaming['ttft_s']:>11.2f}s")
    print(f"  {'生成 Token 数':<24} {non['completion_tokens']:>12} {streaming['completion_tokens']:>12}")
    print(f"  {'平均 TPS':<24} {non['tps']:>11.1f} t/s {streaming['tps']:>11.1f} t/s")
    print(f"  {'内容长度 (chars)':<24} {len(non['content']):>12} {len(streaming['content']):>12}")
    print(f"  {'─' * 50}")

    # Analysis
    print(f"\n  💡 分析：")
    print(f"     流式模式下，用户在第 {streaming['ttft_s']:.2f}s 就能看到首个 token")
    print(f"     而非流式模式需要等待 {non['total_time_s']:.2f}s 才能看到完整结果")
    time_saved = non['total_time_s'] - streaming['ttft_s']
    print(f"     流式模式为「感知响应」节省了约 {time_saved:.2f}s 的等待时间")


# =============================================================================
# Main
# =============================================================================

if __name__ == "__main__":
    client = create_client()
    print("Hy3 API Example 03: Non-Streaming vs Streaming Latency Comparison")
    print(f"Server: {client.base_url}")

    for name, prompt in PROMPTS.items():
        print_separator(f"Test: {name} prompt ({len(prompt)} chars)")

        print(f"\n  Prompt: {prompt[:80]}...")

        # Run non-streaming
        print("\n  Running non-streaming...")
        non_result = run_non_streaming(client, prompt)

        # Small delay between requests
        time.sleep(0.5)

        # Run streaming
        print("  Running streaming...")
        streaming_result = run_streaming(client, prompt)

        # Print metrics
        print_metrics("非流式", non_result)
        print_metrics("流式", streaming_result)
        print_comparison(non_result, streaming_result)

    print_separator("Done")
    print("All latency comparisons completed successfully.")
