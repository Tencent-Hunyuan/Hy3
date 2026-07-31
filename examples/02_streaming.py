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

stream = client.chat.completions.create(
    model=model_name,
    messages=[{"role": "user", "content": "简单介绍什么是AI Agent"}],
    temperature=0.9,
    stream=True,
    stream_options={"include_usage": True}  # 末尾chunk返回完整usage统计
)

full_text = ""
final_chunk = None

for chunk in stream:
    final_chunk = chunk
    # 安全判断：存在choices数组且存在delta文本才拼接
    if chunk.choices and len(chunk.choices) > 0:
        delta_content = chunk.choices[0].delta.content
        if delta_content is not None:
            full_text += delta_content
            print(delta_content, end="", flush=True)

# 打印流式最后一块完整JSON
print("\n\n=====【流式最后一块完整响应JSON】=====")
full_resp = final_chunk.model_dump()
print(json.dumps(full_resp, ensure_ascii=False, indent=2))