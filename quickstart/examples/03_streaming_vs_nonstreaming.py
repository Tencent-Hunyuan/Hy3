"""
Example 03: Non-streaming vs Streaming — 首 token 时延 / 总耗时对比

本示例对比非流式和流式两种调用方式的性能差异：
1. 非流式：等待完整响应后一次性返回
2. 流式：逐 token 返回，首 token 时延更低
3. 性能对比：统计 TTFT、总吞吐量等指标

运行前确保 vLLM/SGLang 服务已启动：
    curl http://127.0.0.1:8000/health

运行：
    python 03_streaming_vs_nonstreaming.py
"""

import time

from openai import OpenAI

# ============================================================
# 配置
# ============================================================
BASE_URL = "http://127.0.0.1:8000/v1"
API_KEY = "EMPTY"
MODEL = "hy3"

client = OpenAI(base_url=BASE_URL, api_key=API_KEY)


# ============================================================
# 辅助函数
# ============================================================
def format_time(seconds: float) -> str:
    """格式化时间显示。"""
    if seconds < 1:
        return f"{seconds * 1000:.0f}ms"
    return f"{seconds:.2f}s"


# ============================================================
# 1. 非流式调用
# ============================================================
def non_streaming_call(prompt: str) -> dict:
    """
    非流式调用：等待完整响应后返回。
    - 优点：实现简单，一次拿到完整结果
    - 缺点：首 token 时延 = 总耗时，用户体验差
    """
    start = time.time()

    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.9,
        top_p=1.0,
        stream=False,
    )

    end = time.time()
    content = response.choices[0].message.content

    return {
        "mode": "non-streaming",
        "content": content,
        "ttft": end - start,  # 非流式：首 token 时延 = 总耗时
        "total_time": end - start,
        "prompt_tokens": response.usage.prompt_tokens,
        "completion_tokens": response.usage.completion_tokens,
        "total_tokens": response.usage.total_tokens,
    }


# ============================================================
# 2. 流式调用
# ============================================================
def streaming_call(prompt: str) -> dict:
    """
    流式调用：逐 token 返回。
    - 优点：首 token 时延低，用户体验好
    - 缺点：需要逐 chunk 解析
    """
    start = time.time()
    first_token_time = None
    content_parts = []
    completion_tokens = 0

    stream = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.9,
        top_p=1.0,
        stream=True,
        stream_options={"include_usage": True},
    )

    for chunk in stream:
        if not chunk.choices:
            # 最后一个 chunk 包含 usage
            if chunk.usage:
                completion_tokens = chunk.usage.completion_tokens
            continue

        delta = chunk.choices[0].delta
        if delta.content:
            if first_token_time is None:
                first_token_time = time.time()
            content_parts.append(delta.content)

    end = time.time()
    content = "".join(content_parts)

    return {
        "mode": "streaming",
        "content": content,
        "ttft": (first_token_time - start) if first_token_time else 0,
        "total_time": end - start,
        "completion_tokens": completion_tokens,
    }


# ============================================================
# 3. 性能对比
# ============================================================
def compare_performance():
    """
    对比非流式和流式的性能指标：
    - TTFT (Time To First Token): 首 token 时延
    - Total Time: 总耗时
    - Throughput: 吞吐量 (tokens/s)
    """
    print("=" * 70)
    print("性能对比: Non-streaming vs Streaming")
    print("=" * 70)

    prompts = [
        "用三句话介绍 Python 语言的特点。",
        "写一个快速排序算法的 Python 实现，包含注释。",
        "解释什么是微服务架构，以及它的优缺点。",
    ]

    results = []

    for i, prompt in enumerate(prompts):
        print(f"\n--- 测试 {i + 1}/{len(prompts)} ---")
        print(f"Prompt: {prompt[:50]}...")

        # 非流式
        print("  [Non-streaming] 运行中...", end="", flush=True)
        ns_result = non_streaming_call(prompt)
        print(f" 完成 ({format_time(ns_result['total_time'])})")

        # 流式
        print("  [Streaming]     运行中...", end="", flush=True)
        s_result = streaming_call(prompt)
        print(f" 完成 ({format_time(s_result['total_time'])})")

        results.append({
            "prompt": prompt,
            "non_streaming": ns_result,
            "streaming": s_result,
        })

    # 打印对比表格
    print("\n" + "=" * 70)
    print("对比结果")
    print("=" * 70)
    print(f"{'指标':<20} {'Non-streaming':>15} {'Streaming':>15} {'差异':>15}")
    print("-" * 70)

    for i, r in enumerate(results):
        ns = r["non_streaming"]
        s = r["streaming"]

        print(f"\n测试 {i + 1}: {r['prompt'][:40]}...")
        print(f"  {'首 token 时延':<18} {format_time(ns['ttft']):>15} {format_time(s['ttft']):>15} "
              f"{format_time(ns['ttft'] - s['ttft']):>15}")
        print(f"  {'总耗时':<18} {format_time(ns['total_time']):>15} {format_time(s['total_time']):>15} "
              f"{format_time(ns['total_time'] - s['total_time']):>15}")

        if s["total_time"] > 0 and s.get("completion_tokens"):
            throughput = s["completion_tokens"] / s["total_time"]
            print(f"  {'吞吐量 (tok/s)':<18} {'N/A':>15} {throughput:>14.1f} {'':>15}")

    # 总结
    print("\n" + "=" * 70)
    print("总结")
    print("=" * 70)

    avg_ns_ttft = sum(r["non_streaming"]["ttft"] for r in results) / len(results)
    avg_s_ttft = sum(r["streaming"]["ttft"] for r in results) / len(results)
    avg_ns_total = sum(r["non_streaming"]["total_time"] for r in results) / len(results)
    avg_s_total = sum(r["streaming"]["total_time"] for r in results) / len(results)

    print(f"平均首 token 时延 (TTFT):")
    print(f"  Non-streaming: {format_time(avg_ns_ttft)}")
    print(f"  Streaming:     {format_time(avg_s_ttft)}")
    print(f"  流式快了 {format_time(avg_ns_ttft - avg_s_ttft)}")

    print(f"\n平均总耗时:")
    print(f"  Non-streaming: {format_time(avg_ns_total)}")
    print(f"  Streaming:     {format_time(avg_s_total)}")

    print(f"\n💡 结论:")
    print(f"  - 流式模式的首 token 时延显著低于非流式（通常快 50%+）")
    print(f"  - 总耗时两者接近，流式略慢（因 chunk 解析开销）")
    print(f"  - 用户体验：流式模式下用户感知等待时间更短")


# ============================================================
# 4. 实际场景建议
# ============================================================
def usage_recommendations():
    """实际使用场景建议。"""
    print("\n" + "=" * 70)
    print("使用建议")
    print("=" * 70)

    print("""
┌─────────────────────┬────────────────────────────────────────────┐
│ 场景                │ 建议                                       │
├─────────────────────┼────────────────────────────────────────────┤
│ Chat UI             │ ✅ Streaming（用户看到逐字输出）            │
│ API 后端处理        │ ✅ Non-streaming（代码更简单）              │
│ 批量处理任务        │ ✅ Non-streaming（减少网络开销）            │
│ 长文本生成          │ ✅ Streaming（避免超时，实时反馈）          │
│ Function Calling    │ ✅ Non-streaming（结构化输出更可靠）        │
│ 实时对话            │ ✅ Streaming（低延迟体验）                  │
└─────────────────────┴────────────────────────────────────────────┘
""")


# ============================================================
# 主函数
# ============================================================
if __name__ == "__main__":
    print("Hy3 API Example 03: Non-streaming vs Streaming")
    print("=" * 70)

    try:
        compare_performance()
        usage_recommendations()

        print("=" * 70)
        print("✅ 所有示例运行完成！")

    except Exception as e:
        print(f"\n❌ 运行出错: {e}")
        print("请确保 vLLM/SGLang 服务已启动: curl http://127.0.0.1:8000/health")
