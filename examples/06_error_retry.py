from openai import OpenAI, RateLimitError, APIConnectionError, APIError, AuthenticationError, BadRequestError
from dotenv import load_dotenv
import os
import json
import time

load_dotenv()

client = OpenAI(
    api_key=os.getenv("HY3_API_KEY"),
    base_url=os.getenv("HY3_BASE_URL")
)
model_name = os.getenv("HY3_MODEL")

def chat_with_retry(max_retry: int = 3, timeout: int = 15):
    """
    带指数退避的对话请求，区分可重试/永久异常
    :param max_retry: 最大重试次数
    :param timeout: 单次请求超时时间
    :return: 成功返回响应对象，全部重试失败返回None
    """
    prompt = "简单介绍大语言模型"
    retry_count = 0
    while retry_count < max_retry:
        try:
            resp = client.chat.completions.create(
                model=model_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.9,
                timeout=timeout
            )
            return resp
        # 429全品类限流(RPM/TPM/TPD/并发)，瞬态可重试
        except RateLimitError as e:
            retry_count += 1
            wait_sec = 2 ** retry_count
            print(f"[警告] 请求限流 429，第{retry_count}/{max_retry}次重试，等待{wait_sec}s，详情：{e.message}")
            time.sleep(wait_sec)
        # 网络、DNS、连接超时，本地瞬态异常
        except APIConnectionError as e:
            retry_count += 1
            wait_sec = 2 ** retry_count
            print(f"[警告] 网络/连接异常，第{retry_count}/{max_retry}次重试，等待{wait_sec}s，详情：{e.message}")
            time.sleep(wait_sec)
        # 通用服务异常，区分4xx永久 / 5xx上游临时故障
        except APIError as e:
            if e.status_code and 400 <= e.status_code < 500:
                print(f"[致命] 永久业务错误({e.status_code})，无需重试：{e.message}")
                return None
            retry_count += 1
            wait_sec = 2 ** retry_count
            print(f"[警告] 服务端临时异常，第{retry_count}/{max_retry}次重试，等待{wait_sec}s，详情：{e.message}")
            time.sleep(wait_sec)
        # 401类永久鉴权错误：密钥不存在/过期/禁用
        except AuthenticationError as e:
            print(f"[致命] API密钥/认证失败，终止重试：{e.message}")
            return None
        # 400类永久参数错误：模型不存在、上下文超长、格式错误
        except BadRequestError as e:
            print(f"[致命] 请求参数非法，终止重试：{e.message}")
            return None
    print(f"[失败] 已达到最大重试次数{max_retry}，请求终止")
    return None

# 发起带重试逻辑请求
resp = chat_with_retry(max_retry=3, timeout=15)
if resp:
    print("=====【模型自然语言输出】=====")
    print(resp.choices[0].message.content)

    print("\n=====【完整响应JSON】=====")
    full_resp = resp.model_dump()
    print(json.dumps(full_resp, ensure_ascii=False, indent=2))
else:
    print("多次重试后请求失败")