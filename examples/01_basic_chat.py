"""
01_basic_chat.py — Hy3 API 基础对话示例

演示内容:
  1. 单轮对话: 一次提问 + 一次回答
  2. 多轮对话: 携带历史上下文的多轮交互

运行方式:
  # 先设置环境变量 (或创建 .env 文件写入 OPENROUTER_API_KEY=sk-or-...)
  export OPENROUTER_API_KEY="sk-or-..."
  python 01_basic_chat.py                     # 默认单轮对话
  python 01_basic_chat.py --mode multi        # 多轮对话

依赖:
  pip install openai python-dotenv
"""

import os
import argparse
from openai import OpenAI

from dotenv import load_dotenv
load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
)

MODEL = "tencent/hy3"


def single_turn():
    """单轮对话: 最简单的调用方式"""
    print("=" * 60)
    print("[单轮对话]")
    print("=" * 60)

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "user", "content": "请用一句话介绍 Hy3 模型。"},
        ],
        temperature=0.7,
        max_tokens=512,
        top_p=0.9,
    )

    print(f"\n🟢 模型回复:\n{response.choices[0].message.content}")
    print(f"\n📊 统计信息:")
    print(f"  - 模型:         {response.model}")
    print(f"  - 结束原因:     {response.choices[0].finish_reason}")
    print(f"  - 提示 tokens:  {response.usage.prompt_tokens}")
    print(f"  - 生成 tokens:  {response.usage.completion_tokens}")
    print(f"  - 总计 tokens:  {response.usage.total_tokens}")


def multi_turn():
    """多轮对话: 携带对话历史"""
    print("=" * 60)
    print("[多轮对话]")
    print("=" * 60)

    messages = [
        {"role": "user", "content": "世界上最⾼的山是哪座？请简短回答。"},
        {"role": "assistant", "content": "珠穆朗玛峰。"},
        {"role": "user", "content": "第二高的呢？"},
    ]

    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=0.7,
        max_tokens=256,
    )

    print(f"\n🟢 模型回复:\n{response.choices[0].message.content}")
    print(f"\n📊 统计信息:")
    print(f"  - 模型:         {response.model}")
    print(f"  - 结束原因:     {response.choices[0].finish_reason}")
    print(f"  - 总计 tokens:  {response.usage.total_tokens}")


def main():
    parser = argparse.ArgumentParser(description="Hy3 API 基础对话示例")
    parser.add_argument("--mode", choices=["single", "multi"], default="single", help="选择模式: single(单轮) / multi(多轮)")
    args = parser.parse_args()
    if args.mode == "single":
        single_turn()
    else:
        multi_turn()


if __name__ == "__main__":
    main()
