"""Example 01: Basic Chat（单轮 / 多轮对话）"""
from openai import OpenAI

client = OpenAI(
    api_key="YOUR_API_KEY",
    base_url="https://tokenhub.tencentmaas.com/v1",
)

# ========== 单轮对话 ==========
print("【单轮对话】")
response = client.chat.completions.create(
    model="hy3",
    messages=[
        {"role": "user", "content": "你好，请简单介绍一下你自己。"},
    ],
    temperature=0.9,
)
print(response.choices[0].message.content)
print()

# ========== 多轮对话 ==========
print("【多轮对话】")
response = client.chat.completions.create(
    model="hy3",
    messages=[
        {"role": "system", "content": "你是一个专业的 AI 编程助手。"},
        {"role": "user", "content": "Python 中如何读取 JSON 文件？"},
        {"role": "assistant", "content": "可以使用内置的 json 模块：import json; with open('data.json') as f: data = json.load(f)"},
        {"role": "user", "content": "如果 JSON 文件很大怎么办？"},
    ],
)
print(response.choices[0].message.content)
