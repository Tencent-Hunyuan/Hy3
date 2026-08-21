import os
import time
import random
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

def call_with_retry(max_retries=3):
    for attempt in range(max_retries):
        try:
            print(f"尝试第 {attempt + 1} 次调用...")
            if random.random() < 0.4:
                raise Exception("模拟触发限流错误")
            response = client.chat.completions.create(
                model=model_name,
                messages=[{"role": "user", "content": "请用一句话介绍你自己"}],
                temperature=0.7,
                timeout=10.0
            )
            print(f"调用成功！回复：{response.choices[0].message.content}")
            return response
        except Exception as e:
            print(f"遇到错误：{e}")
            if attempt == max_retries - 1:
                print("已达最大重试次数，放弃重试。")
                raise
            wait_time = 2 ** attempt
            print(f"等待 {wait_time} 秒后重试...")
            time.sleep(wait_time)

if __name__ == "__main__":
    try:
        call_with_retry()
    except Exception as e:
        print(f"程序最终失败：{e}")