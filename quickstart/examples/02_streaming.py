"""
Example 02: Streaming — 流式请求 + 逐 chunk 解析

本示例展示 Hy3 API 的流式输出能力：
1. 基础流式调用：逐 token 输出
2. 流式响应解析：提取 chunk 中的各个字段
3. 实时打字机效果：模拟 ChatGPT 式的逐字显示

运行前确保 vLLM/SGLang 服务已启动：
    curl http://127.0.0.1:8000/health

运行：
    python 02_streaming.py
"""

import json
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
# 1. 基础流式调用
# ============================================================
def basic_streaming():
    """最简单的流式调用：逐 chunk 打印内容。"""
    print("=" * 60)
    print("1. 基础流式调用")
    print("=" * 60)

    stream = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "user", "content": "用三句话介绍人工智能的发展历史。"},
        ],
        temperature=0.9,
        top_p=1.0,
        stream=True,
    )

    print("\nHy3: ", end="", flush=True)
    for chunk in stream:
        # chunk.choices 可能为空（最后一个 chunk 用于传输 usage）
        if not chunk.choices:
            continue
        content = chunk.choices[0].delta.content
        if content:
            print(content, end="", flush=True)
    print()  # 换行


# ============================================================
# 2. 流式响应解析
# ============================================================
def streaming_with_parsing():
    """
    解析流式响应的完整结构：
    - chunk.id: 请求 ID
    - chunk.model: 模型名称
    - chunk.choices[0].delta: 当前 chunk 的增量内容
    - chunk.choices[0].finish_reason: 结束原因（最后一个有效 chunk）
    - chunk.usage: token 用量（最后一个 chunk，需 stream_options）
    """
    print("\n" + "=" * 60)
    print("2. 流式响应解析")
    print("=" * 60)

    stream = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "user", "content": "什么是机器学习？用一句话回答。"},
        ],
        temperature=0.9,
        top_p=1.0,
        stream=True,
        stream_options={"include_usage": True},  # 在最后一个 chunk 返回 usage
    )

    chunks = []
    full_content = ""

    print("\n[解析每个 chunk]")
    for i, chunk in enumerate(stream):
        chunk_info = {
            "index": i,
            "id": chunk.id,
            "model": chunk.model,
            "created": chunk.created,
        }

        if chunk.choices:
            choice = chunk.choices[0]
            chunk_info["role"] = choice.delta.role
            chunk_info["content"] = choice.delta.content
            chunk_info["finish_reason"] = choice.finish_reason

            if choice.delta.content:
                full_content += choice.delta.content
        else:
            # 最后一个 chunk 可能只有 usage
            chunk_info["usage"] = (
                {
                    "prompt_tokens": chunk.usage.prompt_tokens,
                    "completion_tokens": chunk.usage.completion_tokens,
                    "total_tokens": chunk.usage.total_tokens,
                }
                if chunk.usage
                else None
            )

        chunks.append(chunk_info)

        # 只打印前 5 个和最后 1 个 chunk 的详情
        if i < 5 or chunk_info.get("finish_reason"):
            print(f"  Chunk {i}: {json.dumps(chunk_info, ensure_ascii=False, indent=2)}")
        elif i == 5:
            print("  ... (省略中间 chunk)")

    print(f"\n[完整回复] {full_content}")
    print(f"[总 chunk 数] {len(chunks)}")


# ============================================================
# 3. 实时打字机效果
# ============================================================
def typewriter_effect():
    """
    模拟 ChatGPT 式的打字机效果：
    - 逐字显示，带光标闪烁
    - 统计首 token 时延和总耗时
    """
    print("\n" + "=" * 60)
    print("3. 打字机效果 + 性能统计")
    print("=" * 60)

    start_time = time.time()
    first_token_time = None
    token_count = 0

    stream = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "user", "content": "写一个关于春天的四行诗。"},
        ],
        temperature=0.9,
        top_p=1.0,
        stream=True,
    )

    print("\nHy3: ", end="", flush=True)
    for chunk in stream:
        if not chunk.choices:
            continue
        content = chunk.choices[0].delta.content
        if content:
            if first_token_time is None:
                first_token_time = time.time()
                ttft = first_token_time - start_time
                print(f"\n[首 token 时延: {ttft:.3f}s]")
                print("Hy3: ", end="", flush=True)

            # 模拟打字机效果（逐字输出，略延迟）
            for char in content:
                print(char, end="", flush=True)
                time.sleep(0.02)  # 每个字符 20ms 延迟
                token_count += 1

    end_time = time.time()
    total_time = end_time - start_time

    print(f"\n\n[性能统计]")
    print(f"  首 token 时延 (TTFT): {ttft:.3f}s" if first_token_time else "  首 token 时延: N/A")
    print(f"  总耗时: {total_time:.3f}s")
    print(f"  Token 数: ~{token_count} chars")
    if total_time > 0:
        print(f"  输出速率: ~{token_count / total_time:.1f} chars/s")


# ============================================================
# 4. 流式 + 思考模式
# ============================================================
def streaming_with_reasoning():
    """
    流式 + 思考模式：观察思考过程和最终回复的流式输出。
    思考内容通常在 reasoning_content 字段中。
    """
    print("\n" + "=" * 60)
    print("4. 流式 + 思考模式")
    print("=" * 60)

    stream = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "user", "content": "计算 17 × 23 的结果，并简要说明你的计算过程。"},
        ],
        temperature=0.9,
        top_p=1.0,
        stream=True,
        extra_body={
            "chat_template_kwargs": {
                "reasoning_effort": "high"
            }
        },
    )

    thinking_content = ""
    final_content = ""
    is_thinking = True

    print("\n[思考过程]", flush=True)
    for chunk in stream:
        if not chunk.choices:
            continue

        delta = chunk.choices[0].delta

        # 思考内容（reasoning_content）
        if hasattr(delta, "reasoning_content") and delta.reasoning_content:
            thinking_content += delta.reasoning_content
            print(delta.reasoning_content, end="", flush=True)

        # 正式回复内容
        if delta.content:
            if is_thinking:
                is_thinking = False
                print("\n\n[正式回复]", flush=True)
            final_content += delta.content
            print(delta.content, end="", flush=True)

    print(f"\n\n[思考长度] {len(thinking_content)} 字符")
    print(f"[回复长度] {len(final_content)} 字符")


# ============================================================
# 主函数
# ============================================================
if __name__ == "__main__":
    print("Hy3 API Example 02: Streaming")
    print("=" * 60)

    try:
        basic_streaming()
        streaming_with_parsing()
        typewriter_effect()
        streaming_with_reasoning()

        print("\n" + "=" * 60)
        print("✅ 所有示例运行完成！")

    except Exception as e:
        print(f"\n❌ 运行出错: {e}")
        print("请确保 vLLM/SGLang 服务已启动: curl http://127.0.0.1:8000/health")
