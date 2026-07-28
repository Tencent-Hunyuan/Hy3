import time
from openai import OpenAI, APIError, RateLimitError, APITimeoutError

client = OpenAI(base_url="http://127.0.0.1:8000/v1", api_key="EMPTY")

def call_with_retry(max_retries=3, base_delay=1):
    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model="hy3",
                messages=[{"role": "user", "content": "Hello"}],
                timeout=5,
            )
            return response.choices[0].message.content
        except (RateLimitError, APITimeoutError, APIError) as e:
            print(f"第{attempt+1}次尝试失败: {e}")
            if attempt == max_retries - 1:
                raise
            wait = base_delay * (2 ** attempt)
            print(f"等待 {wait} 秒后重试...")
            time.sleep(wait)

print("最终结果:", call_with_retry())