from openai import OpenAI
from dotenv import load_dotenv
import os
import json

load_dotenv()

client = OpenAI(
    api_key=os.getenv("HY3_API_KEY"),
    base_url=os.getenv("HY3_BASE_URL")
)
model_name = os.getenv("HY3_MODEL")

print("=====【1.单轮对话】=====")
resp_single = client.chat.completions.create(
    model=model_name,
    messages=[{"role": "user", "content": "简短介绍混元"}],
    stream=False
)
print(resp_single.choices[0].message.content)

# 输出单轮完整响应JSON
print("\n=====【单轮对话 完整原始响应JSON】=====")
full_resp_single = resp_single.model_dump()
print(json.dumps(full_resp_single, ensure_ascii=False, indent=2))

print("\n=====【2.动态多轮上下文对话】=====")
messages = []
# 第一轮提问
messages.append({"role": "user", "content": "1+3等于多少？"})
r1 = client.chat.completions.create(model=model_name, messages=messages)
ans1 = r1.choices[0].message.content
print(f"assistant: {ans1}")
messages.append({"role": "assistant", "content": ans1})

# 第二轮提问，携带全部历史上下文
messages.append({"role": "user", "content": "结果再加5等于？"})
r2 = client.chat.completions.create(model=model_name, messages=messages)
ans2 = r2.choices[0].message.content
print(f"assistant: {ans2}")

# 输出多轮第二轮完整响应JSON
print("\n=====【多轮对话(第二轮) 完整原始响应JSON】=====")
full_resp_multi = r2.model_dump()
print(json.dumps(full_resp_multi, ensure_ascii=False, indent=2))