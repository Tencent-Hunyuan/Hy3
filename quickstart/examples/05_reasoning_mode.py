"""
Example 05: Reasoning Mode — 思考过程开 / 关 对比

本示例展示 Hy3 的思考模式（Reasoning Mode）：
1. no_think 模式：直接回复，不展示思考过程
2. high 模式：深度思维链，展示完整推理过程
3. 对比分析：同一问题在不同模式下的输出差异

Hy3 支持三种 reasoning_effort 级别：
- "no_think"（默认）：直接回复
- "low"：轻度思考
- "high"：深度思维链

运行前确保 vLLM/SGLang 服务已启动：
    curl http://127.0.0.1:8000/health

运行：
    python 05_reasoning_mode.py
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
def call_with_reasoning(prompt: str, reasoning_effort: str = "no_think",
                        system_prompt: str = None) -> dict:
    """
    调用 Hy3 API 并返回结果。

    Args:
        prompt: 用户输入
        reasoning_effort: 思考模式级别 ("no_think" | "low" | "high")
        system_prompt: 可选的 system prompt

    Returns:
        dict: 包含 content, reasoning_content, time, tokens 等信息
    """
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    start = time.time()

    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=0.9,
        top_p=1.0,
        extra_body={
            "chat_template_kwargs": {
                "reasoning_effort": reasoning_effort
            }
        },
    )

    end = time.time()
    msg = response.choices[0].message

    return {
        "content": msg.content,
        "reasoning_content": getattr(msg, "reasoning_content", None),
        "time": end - start,
        "prompt_tokens": response.usage.prompt_tokens,
        "completion_tokens": response.usage.completion_tokens,
        "total_tokens": response.usage.total_tokens,
        "reasoning_effort": reasoning_effort,
    }


def call_streaming_with_reasoning(prompt: str, reasoning_effort: str = "no_think") -> dict:
    """
    流式调用并分离思考内容和正式回复。
    """
    start = time.time()
    thinking_parts = []
    content_parts = []
    first_token_time = None

    stream = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.9,
        top_p=1.0,
        stream=True,
        extra_body={
            "chat_template_kwargs": {
                "reasoning_effort": reasoning_effort
            }
        },
    )

    for chunk in stream:
        if not chunk.choices:
            continue
        delta = chunk.choices[0].delta

        if hasattr(delta, "reasoning_content") and delta.reasoning_content:
            thinking_parts.append(delta.reasoning_content)

        if delta.content:
            if first_token_time is None:
                first_token_time = time.time()
            content_parts.append(delta.content)

    end = time.time()

    return {
        "thinking": "".join(thinking_parts),
        "content": "".join(content_parts),
        "ttft": (first_token_time - start) if first_token_time else 0,
        "total_time": end - start,
        "reasoning_effort": reasoning_effort,
    }


# ============================================================
# 1. 基础对比：no_think vs high
# ============================================================
def basic_comparison():
    """
    同一问题在 no_think 和 high 模式下的对比。
    """
    print("=" * 70)
    print("1. 基础对比: no_think vs high")
    print("=" * 70)

    prompt = "一个水池有两个水管，A 管注满需要 6 小时，B 管排空需要 8 小时。两管同时打开，多久能注满？"

    print(f"\n问题: {prompt}")

    # no_think 模式
    print("\n--- no_think 模式（直接回复）---")
    result_nothink = call_with_reasoning(prompt, "no_think")
    print(f"回复: {result_nothink['content']}")
    print(f"耗时: {result_nothink['time']:.2f}s | Tokens: {result_nothink['total_tokens']}")

    # high 模式
    print("\n--- high 模式（深度思考）---")
    result_high = call_with_reasoning(prompt, "high")
    if result_high["reasoning_content"]:
        print(f"思考过程:\n{result_high['reasoning_content'][:500]}...")
    print(f"\n回复: {result_high['content']}")
    print(f"耗时: {result_high['time']:.2f}s | Tokens: {result_high['total_tokens']}")


# ============================================================
# 2. 流式模式下的思考过程观察
# ============================================================
def streaming_reasoning():
    """
    流式模式下观察思考过程的实时输出。
    思考内容在 reasoning_content 字段中流式返回。
    """
    print("\n" + "=" * 70)
    print("2. 流式模式下的思考过程")
    print("=" * 70)

    prompt = "证明：对于任意正整数 n，n^3 - n 能被 6 整除。"

    print(f"\n问题: {prompt}")
    print("\n[开始流式输出 - high 模式]")

    result = call_streaming_with_reasoning(prompt, "high")

    print(f"\n\n[思考过程] ({len(result['thinking'])} 字符)")
    print(result["thinking"][:800] + "..." if len(result["thinking"]) > 800 else result["thinking"])

    print(f"\n[正式回复] ({len(result['content'])} 字符)")
    print(result["content"])

    print(f"\n[性能] TTFT: {result['ttft']:.2f}s, 总耗时: {result['total_time']:.2f}s")


# ============================================================
# 3. 不同任务类型的模式推荐
# ============================================================
def task_type_recommendations():
    """
    不同任务类型适合的思考模式。
    """
    print("\n" + "=" * 70)
    print("3. 不同任务类型的模式推荐")
    print("=" * 70)

    tasks = [
        {
            "name": "日常对话",
            "prompt": "今天天气真好，适合做什么？",
            "recommended": "no_think",
            "reason": "简单对话无需深度思考，直接回复更快",
        },
        {
            "name": "知识问答",
            "prompt": "什么是光合作用？",
            "recommended": "no_think",
            "reason": "事实性问题直接回答即可",
        },
        {
            "name": "数学计算",
            "prompt": "计算 1/7 的小数点后第 100 位是什么数字？",
            "recommended": "high",
            "reason": "需要逐步推理的数学问题",
        },
        {
            "name": "代码生成",
            "prompt": "写一个 Python 函数，实现二叉树的层序遍历。",
            "recommended": "low 或 high",
            "reason": "编程任务需要一定的逻辑推理",
        },
        {
            "name": "逻辑推理",
            "prompt": "甲说乙在说谎，乙说丙在说谎，丙说甲和乙都在说谎。谁在说真话？",
            "recommended": "high",
            "reason": "复杂的逻辑推理需要深度思考",
        },
    ]

    for task in tasks:
        print(f"\n📋 {task['name']}")
        print(f"   问题: {task['prompt']}")
        print(f"   推荐模式: {task['recommended']}")
        print(f"   原因: {task['reason']}")

        # 只对前两个简单任务实际调用（节省时间）
        if task["recommended"] == "no_think":
            result = call_with_reasoning(task["prompt"], "no_think")
            print(f"   回复预览: {result['content'][:100]}...")


# ============================================================
# 4. 性能对比统计
# ============================================================
def performance_comparison():
    """
    对比不同 reasoning_effort 级别的性能差异。
    """
    print("\n" + "=" * 70)
    print("4. 性能对比统计")
    print("=" * 70)

    prompt = "用 Python 实现一个函数，判断一个数是否为回文数。"

    print(f"\n测试 Prompt: {prompt}")
    print("\n运行中...")

    results = {}
    for effort in ["no_think", "low", "high"]:
        result = call_with_reasoning(prompt, effort)
        results[effort] = result
        print(f"  {effort:10} 完成 ({result['time']:.2f}s, {result['total_tokens']} tokens)")

    # 打印对比表格
    print(f"\n{'模式':<12} {'耗时':>8} {'Tokens':>8} {'思考长度':>10} {'回复长度':>10}")
    print("-" * 55)

    for effort, r in results.items():
        thinking_len = len(r["reasoning_content"]) if r["reasoning_content"] else 0
        content_len = len(r["content"]) if r["content"] else 0
        print(f"{effort:<12} {r['time']:>7.2f}s {r['total_tokens']:>8} {thinking_len:>10} {content_len:>10}")

    # 计算差异
    if results.get("high") and results.get("no_think"):
        time_ratio = results["high"]["time"] / results["no_think"]["time"] if results["no_think"]["time"] > 0 else 0
        token_ratio = results["high"]["total_tokens"] / results["no_think"]["total_tokens"] if results["no_think"]["total_tokens"] > 0 else 0
        print(f"\n💡 high vs no_think:")
        print(f"   耗时比: {time_ratio:.1f}x")
        print(f"   Token 比: {token_ratio:.1f}x")


# ============================================================
# 5. 最佳实践
# ============================================================
def best_practices():
    """思考模式使用最佳实践。"""
    print("\n" + "=" * 70)
    print("5. 最佳实践")
    print("=" * 70)

    print("""
┌──────────────────────────────────────────────────────────────────────┐
│                    Hy3 思考模式使用指南                               │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  📌 选择原则                                                         │
│  ────────────────────────────────────────────────────────────────── │
│  • 简单任务 → no_think（快速、省 token）                              │
│  • 中等任务 → low（平衡速度和质量）                                   │
│  • 复杂任务 → high（最佳质量、但更慢更贵）                            │
│                                                                      │
│  📌 流式模式下分离思考内容                                            │
│  ────────────────────────────────────────────────────────────────── │
│  • reasoning_content 字段包含思考过程                                 │
│  • content 字段包含最终回复                                           │
│  • 两者在流式模式下分别返回，可独立展示                                │
│                                                                      │
│  📌 成本控制                                                         │
│  ────────────────────────────────────────────────────────────────── │
│  • high 模式 token 消耗约为 no_think 的 3-10 倍                      │
│  • 生产环境建议：默认 no_think，复杂场景动态切换 high                 │
│  • 使用 streaming 模式可改善用户体验，减少感知等待时间                │
│                                                                      │
│  📌 典型应用场景                                                     │
│  ────────────────────────────────────────────────────────────────── │
│  • Chatbot → no_think（快速响应）                                     │
│  • 代码生成 → low/high（需要逻辑推理）                               │
│  • 数学证明 → high（需要严格的逐步推理）                              │
│  • 数据分析 → low（中等复杂度）                                      │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘
""")


# ============================================================
# 主函数
# ============================================================
if __name__ == "__main__":
    print("Hy3 API Example 05: Reasoning Mode")
    print("=" * 70)

    try:
        basic_comparison()
        streaming_reasoning()
        task_type_recommendations()
        performance_comparison()
        best_practices()

        print("=" * 70)
        print("✅ 所有示例运行完成！")

    except Exception as e:
        print(f"\n❌ 运行出错: {e}")
        print("请确保 vLLM/SGLang 服务已启动: curl http://127.0.0.1:8000/health")
