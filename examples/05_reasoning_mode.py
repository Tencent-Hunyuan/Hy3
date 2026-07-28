"""
05_reasoning_mode.py — Hy3 API 思考模式 (Reasoning) 示例

演示内容:
  对比思考模式开启与关闭的效果差异

运行方式:
  export OPENROUTER_API_KEY="sk-or-..."
  python 05_reasoning_mode.py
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

REASONING_QUESTION = (
    "一个池塘里有一片荷叶，荷叶的面积每天扩大一倍。"
    "如果第30天荷叶覆盖了整个池塘，"
    "那么第几天荷叶覆盖了池塘的一半？请一步步推理。"
)


def reasoning_mode_off():
    print("=" * 60)
    print("[思考模式: 关闭 (no_think)]")
    print("=" * 60)
    messages = [{"role": "user", "content": REASONING_QUESTION}]
    start_time = time.time()
    try:
        response = client.chat.completions.create(
            model=MODEL, messages=messages, temperature=0.7, max_tokens=1024,
            extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}}
        )
        elapsed = (time.time() - start_time) * 1000
        print(f"\n🟢 回答:\n{response.choices[0].message.content}")
        print(f"\n📊 耗时: {elapsed:.1f} ms, tokens: {response.usage.total_tokens}")
    except Exception as e:
        print(f"  ⚠️ OpenRouter 不支持 extra_body: {e}")
        response = client.chat.completions.create(model=MODEL, messages=messages, temperature=0.7, max_tokens=1024)
        print(f"\n🟢 回答:\n{response.choices[0].message.content}")


def reasoning_mode_on():
    print("=" * 60)
    print("[思考模式: 开启 (high)]")
    print("=" * 60)
    messages = [{"role": "user", "content": REASONING_QUESTION}]
    start_time = time.time()
    try:
        response = client.chat.completions.create(
            model=MODEL, messages=messages, temperature=0.7, max_tokens=2048,
            extra_body={"chat_template_kwargs": {"reasoning_effort": "high"}}
        )
        print(f"\n🟢 回答:\n{response.choices[0].message.content}")
        print(f"\n📊 耗时: {(time.time()-start_time)*1000:.1f} ms, tokens: {response.usage.total_tokens}")
    except Exception as e:
        print(f"  ⚠️ {e}")
        print(f"  💡 TokenHub 原生 API 支持此参数: model='hy3', base_url='https://tokenhub.tencentmaas.com/v1'")


def main():
    print(f"📝 问题:\n{REASONING_QUESTION}\n")
    reasoning_mode_off()
    print()
    reasoning_mode_on()


if __name__ == "__main__":
    main()
