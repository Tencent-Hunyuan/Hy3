import time
from openai import OpenAI

client = OpenAI(base_url="http://127.0.0.1:8000/v1", api_key="EMPTY")
messages = [{"role": "user", "content": "写一首关于夏天的短诗"}]

# 非流式
start = time.time()
response = client.chat.completions.create(model="hy3", messages=messages)
print("非流式耗时:", time.time() - start, "秒")

# 流式
start = time.time()
stream = client.chat.completions.create(model="hy3", messages=messages, stream=True)
first = True
for chunk in stream:
    if first and chunk.choices[0].delta.content:
        print("流式首token时延:", time.time() - start, "秒")
        first = False