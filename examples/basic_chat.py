import os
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

response = client.chat.completions.create(
    model=model_name,
    messages=[{"role": "user", "content": "请用一句话介绍你自己，不超过20个字。"}],
    temperature=0.7,
)

print("回复内容：", response.choices[0].message.content)
print("消耗 Token：", response.usage.total_tokens)