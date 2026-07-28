"""
02_streaming.py — Hy3 API 流式请求示例

演示内容:
  1. 流式请求 (stream=True): 逐 chunk 接收模型输出
  2. 解析每个 chunk 的 delta 内容
  3. 统计首 token 时延 (TTFT) 和总耗时

运行方式:
  export OPENROUTER_API_KEY="sk-or-..."
  python 02_streaming.py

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


def streaming_chat():
    messages = [
        {"role": "user", "content": "请写一首关于人工智能的短诗，4行即可。"},
    ]

    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=0.8,
        max_tokens=512,
        stream=True,
    )

    print("\n🟢 模型输出:")
    print("-" * 40)

    full_content = ""
    first_token_time = None
    start_time = time.time()

    for chunk in response:
        delta = chunk.choices[0].delta
        finish_reason = chunk.choices[0].finish_reason

        if delta and delta.content:
            token = delta.content
            full_content += token
            print(token, end="", flush=True)
            if first_token_time is None:
                first_token_time = time.time()

        if finish_reason is not None:
            print()
            ttft = (first_token_time - start_time) * 1000 if first_token_time else -1
            total_time = (time.time() - start_time) * 1000
            print("-" * 40)
            print(f"\n📊 流式统计:")
            print(f"  - 首 token 时延 (TTFT):  {ttft:.1f} ms")
            print(f"  - 总耗时:                {total_time:.1f} ms")
            print(f"  - 总字符数:              {len(full_content)}")
            print(f"  - 结束原因:              {finish_reason}")
            print(f"  - 模型:                  {chunk.model}")


def show_chunk_structure():
    print("=" * 60)
    print("[查看 Chunk 结构 (仅获取1个chunk)]")
    print("=" * 60)

    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": "嗨"}],
        max_tokens=10,
        stream=True,
    )

    for i, chunk in enumerate(response):
        if i == 0:
            print(repr(chunk))
        break


def main():
    streaming_chat()
    print("\n")
    show_chunk_structure()


if __name__ == "__main__":
    main()
