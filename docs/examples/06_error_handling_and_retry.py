"""Example 06: Error Handling & Retry（超时 / 限流 / 网络错误的重试与退避）"""
import time
from openai import OpenAI, APIStatusError, APIConnectionError, APITimeoutError

client = OpenAI(
    api_key="YOUR_API_KEY",
    base_url="https://tokenhub.tencentmaas.com/v1",
)


def chat_with_retry(messages, max_retries=3):
    """带指数退避的 API 调用"""
    for attempt in range(max_retries + 1):
        try:
            response = client.chat.completions.create(
                model="hy3",
                messages=messages,
                temperature=0.9,
            )
            return response.choices[0].message.content

        except APIStatusError as e:
            status = e.status_code

            # 401/400: 不可恢复错误，不重试
            if status in (400, 401, 403):
                print(f"不可恢复错误 ({status}): {e.message}")
                raise

            # 429: 限流，读取 Retry-After
            if status == 429:
                retry_after = e.response.headers.get("Retry-After")
                wait = int(retry_after) if retry_after else 2 ** attempt
                print(f"限流 (429)，等待 {wait}s 后重试...")
                time.sleep(wait)
                continue

            # 5xx: 服务端错误，指数退避
            if status >= 500:
                wait = 2 ** attempt
                print(f"服务端错误 ({status})，等待 {wait}s 后重试...")
                time.sleep(wait)
                continue

            raise

        except (APIConnectionError, APITimeoutError) as e:
            # 网络错误 / 超时
            wait = 2 ** attempt
            print(f"网络错误: {e}，等待 {wait}s 后重试...")
            time.sleep(wait)
            continue

    print("已达最大重试次数，放弃。")
    return None


# 使用
result = chat_with_retry([{"role": "user", "content": "你好"}])
if result:
    print(result)
