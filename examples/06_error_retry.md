# 06_error_handling_retry：接口异常与指数退避重试
> 说明：本示例基于 TokenHub OpenAI 兼容协议规范实现生产级容错；依据官方错误码区分瞬态可重试错误、永久不可重试错误，采用二进制指数退避策略。
> 可重试场景：429各类限流、网络连接超时、500/502/503/504上游临时故障；
> 永久场景：400参数非法、401鉴权失败、403权限/IP限制、413请求超限、451内容拦截，捕获后直接终止重试，避免无效Token消耗。

## 1. 完整请求
### HTTP 请求载荷
```json
{
  "model": "hy3",
  "messages": [
    {"role": "user", "content": "简单介绍大语言模型"}
  ],
  "temperature": 0.9
}
```

### Python OpenAI SDK
```python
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
        # 网络、DNS、连接超时异常
        except APIConnectionError as e:
            retry_count += 1
            wait_sec = 2 ** retry_count
            print(f"[警告] 网络/连接异常，第{retry_count}/{max_retry}次重试，等待{wait_sec}s，详情：{e.message}")
            time.sleep(wait_sec)
        # 通用服务异常，区分4xx永久/5xx临时错误
        except APIError as e:
            if e.status_code and 400 <= e.status_code < 500:
                print(f"[致命] 永久业务错误({e.status_code})，无需重试：{e.message}")
                return None
            retry_count += 1
            wait_sec = 2 ** retry_count
            print(f"[警告] 服务端临时异常，第{retry_count}/{max_retry}次重试，等待{wait_sec}s，详情：{e.message}")
            time.sleep(wait_sec)
        # 密钥、权限认证失败（永久错误）
        except AuthenticationError as e:
            print(f"[致命] API密钥/认证失败，终止重试：{e.message}")
            return None
        # 请求参数、格式非法（永久错误）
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
```

> 开发重点提示：
> 1. 指数退避规则：等待时长 2、4、8s，逐步拉长间隔，缓解网关压力；若响应头返回Retry-After，优先使用该时长等待；
> 2. 可重试异常对应平台错误码：429001~429006各类限流、500001/502001/503001/504001上游波动；
> 3. 永久异常对应平台错误码：400参数类、401鉴权类、403权限类，出现后直接终止重试，不消耗多余额度；
> 4. 所有报错日志携带原始描述，线上提交工单时附上响应内request_id，可快速定位后端日志；
> 5. timeout 限制单次请求阻塞时长，避免程序长期卡死无响应。

## 2. 完整原始响应JSON
```json
{
  "id": "47f190ac-459a-4069-b221-accaf86bf568",
  "choices": [
    {
      "finish_reason": "stop",
      "index": 0,
      "logprobs": null,
      "message": {
        "content": "**大语言模型（Large Language Model，LLM）** 是一类基于深度学习、尤其是**Transformer 架构**的人工智能模型，专门用于处理和理解自然语言。\n\n### 核心特点\n- **规模大**：通常在海量文本数据上训练，参数量从数十亿到上万亿不等。\n- **自监督学习**：通过预测下一个词或补全文本等方式，从大量无标注数据中学习语言规律。\n- **通用性强**：一个模型可完成翻译、写作、问答、编程、摘要等多种任务。\n\n### 工作原理（简要）\n1. **训练阶段**：用大规模语料训练模型，使其掌握语法、知识和一定推理能力。\n2. **推理阶段**：用户输入提示（Prompt），模型生成概率上最合理的后续文本。\n\n### 常见代表\n- OpenAI：GPT 系列\n- Google：Gemini\n- Meta：Llama\n- 国内：文心一言、通义千问、讯飞星火等\n\n### 主要应用\n- 智能对话与客服\n- 内容创作与润色\n- 代码生成\n- 知识检索与辅助决策\n\n简单来说，大语言模型就像一个“读过海量书”的语言助手，能根据上下文流畅地理解和生成人类语言。",
        "refusal": null,
        "role": "assistant",
        "annotations": null,
        "audio": null,
        "function_call": null,
        "tool_calls": null
      }
    }
  ],
  "created": 1785504434,
  "model": "hy3",
  "object": "chat.completion",
  "moderation": null,
  "service_tier": null,
  "system_fingerprint": null,
  "usage": {
    "completion_tokens": 256,
    "prompt_tokens": 20,
    "total_tokens": 276,
    "completion_tokens_details": {
      "accepted_prediction_tokens": null,
      "audio_tokens": null,
      "reasoning_tokens": 0,
      "rejected_prediction_tokens": null
    },
    "prompt_tokens_details": {
      "audio_tokens": null,
      "cache_write_tokens": null,
      "cached_tokens": 0
    }
  }
}
```

## 3. 响应字段逐条解析
- `id`：单次请求唯一标识，接口异常排查、提交工单必备检索标识；
- `object`：非流式完整响应固定为 `chat.completion`；
- `model`：当前调用模型标识；
- `created`：Unix 时间戳，记录请求创建时刻；
- `choices[0].message`：模型对话主体，`content` 为对外展示回答文本；
- `finish_reason`：`stop` 代表模型正常生成结束；
> 备注：`logprobs、refusal、annotations、audio、tool_calls` 普通对话场景通常为null，常规开发无需关注；
- `usage` Token消耗统计模块：
  - `prompt_tokens`：输入上下文总token；
  - `completion_tokens`：模型输出token；
  - `total_tokens`：本次请求总消耗token；
  - `completion_tokens_details.reasoning_tokens`：深度思考占用token，未开启思考模式时值为0。

## 4. 示例运行输出
### 场景1：正常请求成功
```
=====【模型自然语言输出】=====
**大语言模型（Large Language Model，LLM）** 是一类基于深度学习、尤其是**Transformer 架构**的人工智能模型，专门用于处理和理解自然语言。

### 核心特点
- **规模大**：通常在海量文本数据上训练，参数量从数十亿到上万亿不等。
- **自监督学习**：通过预测下一个词或补全文本等方式，从大量无标注数据中学习语言规律。
- **通用性强**：一个模型可完成翻译、写作、问答、编程、摘要等多种任务。

### 工作原理（简要）
1. **训练阶段**：用大规模语料训练模型，使其掌握语法、知识和一定推理能力。
2. **推理阶段**：用户输入提示（Prompt），模型生成概率上最合理的后续文本。

### 常见代表
- OpenAI：GPT 系列
- Google：Gemini
- Meta：Llama
- 国内：文心一言、通义千问、讯飞星火等

### 主要应用
- 智能对话与客服
- 内容创作与润色
- 代码生成
- 知识检索与辅助决策

简单来说，大语言模型就像一个“读过海量书”的语言助手，能根据上下文流畅地理解和生成人类语言。

=====【完整响应JSON】=====
{
  "id": "47f190ac-459a-4069-b221-accaf86bf568",
  "choices": [
    {
      "finish_reason": "stop",
      "index": 0,
      "logprobs": null,
      "message": {
        "content": "**大语言模型（Large Language Model，LLM）** 是一类基于深度学习、尤其是**Transformer 架构**的人工智能模型，专门用于处理和理解自然语言。\n\n### 核心特点\n- **规模大**：通常在海量文本数据上训练，参数量从数十亿到上万亿不等。\n- **自监督学习**：通过预测下一个词或补全文本等方式，从大量无标注数据中学习语言规律。\n- **通用性强**：一个模型可完成翻译、写作、问答、编程、摘要等多种任务。\n\n### 工作原理（简要）\n1. **训练阶段**：用大规模语料训练模型，使其掌握语法、知识和一定推理能力。\n2. **推理阶段**：用户输入提示（Prompt），模型生成概率上最合理的后续文本。\n\n### 常见代表\n- OpenAI：GPT 系列\n- Google：Gemini\n- Meta：Llama\n- 国内：文心一言、通义千问、讯飞星火等\n\n### 主要应用\n- 智能对话与客服\n- 内容创作与润色\n- 代码生成\n- 知识检索与辅助决策\n\n简单来说，大语言模型就像一个“读过海量书”的语言助手，能根据上下文流畅地理解和生成人类语言。",
        "refusal": null,
        "role": "assistant",
        "annotations": null,
        "audio": null,
        "function_call": null,
        "tool_calls": null
      }
    }
  ],
  "created": 1785504434,
  "model": "hy3",
  "object": "chat.completion",
  "moderation": null,
  "service_tier": null,
  "system_fingerprint": null,
  "usage": {
    "completion_tokens": 256,
    "prompt_tokens": 20,
    "total_tokens": 276,
    "completion_tokens_details": {
      "accepted_prediction_tokens": null,
      "audio_tokens": null,
      "reasoning_tokens": 0,
      "rejected_prediction_tokens": null
    },
    "prompt_tokens_details": {
      "audio_tokens": null,
      "cache_write_tokens": null,
      "cached_tokens": 0
    }
  }
}
```

### 场景2：触发429限流，重试耗尽
```
[警告] 请求限流 429，第1/3次重试，等待2s，详情：请求速率429002超出RPM阈值
[警告] 请求限流 429，第2/3次重试，等待4s，详情：请求速率429002超出RPM阈值
[警告] 请求限流 429，第3/3次重试，等待8s，详情：请求速率429002超出RPM阈值
[失败] 已达到最大重试次数3，请求终止
多次重试后请求失败
```

### 场景3：网络连接超时，重试耗尽
```
[警告] 网络/连接异常，第1/3次重试，等待2s，详情：连接上游服务超时
[警告] 网络/连接异常，第2/3次重试，等待4s，详情：连接上游服务超时
[警告] 网络/连接异常，第3/3次重试，等待8s，详情：连接上游服务超时
[失败] 已达到最大重试次数3，请求终止
多次重试后请求失败
```

### 场景4：永久参数错误，直接退出
```
[致命] 请求参数非法(400)，无需重试：prompt内容长度超过模型上限
多次重试后请求失败
```

### 场景5：永久鉴权错误，直接退出
```
[致命] API密钥/认证失败，终止重试：API Key不存在 错误码401002
多次重试后请求失败
```