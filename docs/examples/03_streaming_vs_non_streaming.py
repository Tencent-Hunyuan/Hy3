"""Example 03: Non-Streaming vs Streaming（首 token 时延 / 总耗时对比）"""
import time
from openai import OpenAI

client = OpenAI(
    api_key="YOUR_API_KEY",
    base_url="https://tokenhub.tencentmaas.com/v1",
)

prompt = "请用 200 字介绍一下 Python 语言的特点。"

# ========== 非流式 ==========
start = time.time()
response = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": prompt}],
    temperature=0.9,
)
end = time.time()

print("【非流式】")
print(f"总耗时: {end - start:.2f}s")
print(f"回答: {response.choices[0].message.content[:50]}...")
print()

# ========== 流式 ==========
start = time.time()
ttft = None
full_content = ""

stream = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": prompt}],
    temperature=0.9,
    stream=True,
)
for chunk in stream:
    if chunk.choices and chunk.choices[0].delta.content:
        if ttft is None:
            ttft = time.time() - start
        full_content += chunk.choices[0].delta.content

end = time.time()

print("【流式】")
print(f"首 token 时延: {ttft:.2f}s")
print(f"总耗时: {end - start:.2f}s")
print(f"回答: {full_content[:50]}...")
