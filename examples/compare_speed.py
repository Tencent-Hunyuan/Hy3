import os
import time
from dotenv import load_dotenv
from openai import OpenAI

script_dir = os.path.dirname(os.path.abspath(__file__))
env_path = os.path.join(script_dir, '.env')
load_dotenv(dotenv_path=env_path)

api_key = os.getenv("DEEPSEEK_API_KEY")
base_url = os.getenv("BASE_URL")
model_name = os.getenv("MODEL_NAME")

if not api_key:
    print("错误：未读取到 API Key")
    exit(1)

client = OpenAI(base_url=base_url, api_key=api_key)

question = "请写一篇 200 字左右的短文，介绍春天的景色。"

start = time.time()
response = client.chat.completions.create(
    model=model_name,
    messages=[{"role": "user", "content": question}],
    temperature=0.7,
    stream=False
)
end = time.time()
print(f"非流式总耗时：{end - start:.2f} 秒")
print(f"回复内容：{response.choices[0].message.content[:50]}...")
print(f"消耗 Token：{response.usage.total_tokens}")

start = time.time()
first_token_time = None
stream = client.chat.completions.create(
    model=model_name,
    messages=[{"role": "user", "content": question}],
    temperature=0.7,
    stream=True
)
full_text = ""
for chunk in stream:
    text = chunk.choices[0].delta.content
    if text:
        if first_token_time is None:
            first_token_time = time.time()
        full_text += text
end = time.time()
print(f"流式首字时延：{first_token_time - start:.2f} 秒")
print(f"流式总耗时：{end - start:.2f} 秒")