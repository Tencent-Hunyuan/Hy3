"""
03_non_streaming_vs_streaming.py — Non-Streaming vs Streaming 对比

演示内容:
  对比两种请求模式的关键性能指标:
  - Non-Streaming: 等待完整响应返回后再处理
  - Streaming:  逐 token 到达，首 token 时延更低

运行方式:
  export OPENROUTER_API_KEY="sk-or-..."
  python 03_non_streaming_vs_streaming.py

依赖:
  pip install openai python-dotenv
"""

import os
import time
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
)

MODEL = "tencent/hy3"

QUESTION = (
    "请详细解释一下量子计算的基本原理，"
    "包括量子比特、叠加态和纠缠态的概念，大约300字。"
)


def non_streaming_request():
    print("⏳ 发起非流式请求...")
    start_time = time.time()
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": QUESTION}],
        temperature=0.7,
        max_tokens=1024,
        stream=False,
    )
    total_time = (time.time() - start_time) * 1000
    content = response.choices[0].message.content
    usage = response.usage
    return {
        "content": content,
        "total_time_ms": total_time,
        "ttft_ms": total_time,
        "completion_tokens": usage.completion_tokens,
        "prompt_tokens": usage.prompt_tokens,
    }


def streaming_request():
    print("⏳ 发起流式请求...")
    start_time = time.time()
    first_token_time = None
    full_content = ""
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": QUESTION}],
        temperature=0.7,
        max_tokens=1024,
        stream=True,
    )
    for chunk in response:
        delta = chunk.choices[0].delta
        finish_reason = chunk.choices[0].finish_reason
        if delta and delta.content:
            full_content += delta.content
            if first_token_time is None:
                first_token_time = time.time()
        if finish_reason is not None:
            total_time = (time.time() - start_time) * 1000
            ttft = (first_token_time - start_time) * 1000 if first_token_time else -1
            return {
                "content": full_content,
                "total_time_ms": total_time,
                "ttft_ms": ttft,
                "completion_tokens": chunk.usage.completion_tokens if chunk.usage else "N/A",
                "prompt_tokens": chunk.usage.prompt_tokens if chunk.usage else "N/A",
            }
    return None


def main():
    print("=" * 60)
    print("[Non-Streaming vs Streaming 对比]")
    print("=" * 60)
    print(f"\n📝 问题:\n{QUESTION}\n")
    
    ns = non_streaming_request()
    print(f"\n📊 非流式: TTFT={ns['ttft_ms']:.1f}ms, 总耗时={ns['total_time_ms']:.1f}ms, tokens={ns['completion_tokens']}")
    
    st = streaming_request()
    print(f"\n📊 流式: TTFT={st['ttft_ms']:.1f}ms, 总耗时={st['total_time_ms']:.1f}ms, tokens={st['completion_tokens']}")
    
    print(f"\n💡 Streaming 的 TTFT 显著低于 Non-Streaming，适合实时对话")


if __name__ == "__main__":
    main()
