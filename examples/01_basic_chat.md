# 01_basic_chat：基础对话（单轮对话 + 多轮对话）
> 说明：下方两个代码片段为拆分演示，完整可运行 py 文件仅需初始化一次客户端，无需重复导入与实例化。
## 1. 完整请求
### ① 单轮对话
#### HTTP JSON 请求载荷
```json
{
  "model": "hy3",
  "messages": [
    {"role": "user", "content": "简短介绍混元Hy3"}
  ],
  "stream": false
}
```
#### Python OpenAI SDK 
```python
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

resp_single = client.chat.completions.create(
    model=model_name,
    messages=[{"role": "user", "content": "简短介绍混元Hy3"}],
    stream=False
)
print(resp_single.choices[0].message.content)

# 输出单轮完整原始响应JSON
print("\n=====【单轮对话 完整原始响应JSON】=====")
full_resp_single = resp_single.model_dump()
print(json.dumps(full_resp_single, ensure_ascii=False, indent=2))
```

### ② 动态对话
#### HTTP JSON 请求载荷
```json
{
  "model": "hy3",
  "messages": [
    {"role": "user", "content": "1+3等于多少？"},
    {"role": "assistant", "content": "1+3=4"},
    {"role": "user", "content": "结果再加5等于？"}
  ],
  "stream": false
}
```
#### Python OpenAI SDK 
```python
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

messages = []
# 第一轮提问
messages.append({"role": "user", "content": "1+3等于多少？"})
r1 = client.chat.completions.create(model=model_name, messages=messages)
ans1 = r1.choices[0].message.content
print(f"assistant: {ans1}")
messages.append({"role": "assistant", "content": ans1})

# 第二轮提问
messages.append({"role": "user", "content": "结果再加5等于？"})
r2 = client.chat.completions.create(model=model_name, messages=messages)
ans2 = r2.choices[0].message.content
print(f"assistant: {ans2}")

# 输出多轮第二轮完整原始响应JSON
print("\n=====【多轮对话(第二轮) 完整原始响应JSON】=====")
full_resp_multi = r2.model_dump()
print(json.dumps(full_resp_multi, ensure_ascii=False, indent=2))
```

> 开发重点提示：
> API 不会保存任何会话历史，每一次请求都需要传入完整上下文消息列表。

## 2. 完整原始响应 JSON
### ① 单轮对话
```json
{
  "id": "371661a1-6979-40d1-bc18-ec61a8a2bf98",
  "choices": [
    {
      "finish_reason": "stop",
      "index": 0,
      "logprobs": null,
      "message": {
        "content": "混元是腾讯自主研发的AI大模型系列，具备多模态理解与生成能力，可应用于对话交互、内容创作、逻辑推理等场景，支持文本、图像、代码等多种信息处理，致力于为用户提供安全、实用的智能服务。",
        "refusal": null,
        "role": "assistant",
        "annotations": null,
        "audio": null,
        "function_call": null,
        "tool_calls": null
      }
    }
  ],
  "created": 1785429817,
  "model": "hy3",
  "object": "chat.completion",
  "moderation": null,
  "service_tier": null,
  "system_fingerprint": null,
  "usage": {
    "completion_tokens": 48,
    "prompt_tokens": 19,
    "total_tokens": 67,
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
### ② 动态对话（第二轮）
```json
{
  "id": "0cab0b8e-e62a-4326-a3fc-55f3044d8974",
  "choices": [
    {
      "finish_reason": "stop",
      "index": 0,
      "logprobs": null,
      "message": {
        "content": "上一步结果是 4，再加 5：\n\n4 + 5 = 9\n\n所以答案是 **9**。",
        "refusal": null,
        "role": "assistant",
        "annotations": null,
        "audio": null,
        "function_call": null,
        "tool_calls": null
      }
    }
  ],
  "created": 1785429820,
  "model": "hy3",
  "object": "chat.completion",
  "moderation": null,
  "service_tier": null,
  "system_fingerprint": null,
  "usage": {
    "completion_tokens": 24,
    "prompt_tokens": 37,
    "total_tokens": 61,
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
- `id`：单次请求唯一标识；接口异常排查时，可凭借该ID定位日志。
- `object`：固定为 `chat.completion`，标识非流式完整对话响应。
- `model`：处理本次请求的模型名称。
- `created`：Unix 时间戳，代表请求创建时刻。
- `choices`：模型生成结果数组：
  - `index`：结果序号，单次请求一般为0；
  - `message`：模型消息主体：
    - `role`：消息角色，`assistant` 代表模型回复；
    - `content`：模型输出文本；
    - `tool_calls`：工具调用信息，普通对话场景为`null`；
  - `finish_reason`：生成终止原因：
    - `stop`：正常生成完毕；
    - `length`：到达最大token上限被截断；
    - `tool_calls`：模型触发工具调用。
> 备注：`logprobs、refusal、annotations、audio、function_call、moderation、service_tier、system_fingerprint` 等字段，普通对话场景通常为`null`，一般业务开发无需关注。

- `usage`：Token消耗统计，用于计费、限流观测：
  - `prompt_tokens`：输入上下文总token；多轮对话越长，数值越大；
  - `completion_tokens`：模型输出token；
  - `total_tokens`：总消耗token；
  - `completion_tokens_details.reasoning_tokens`：深度思考token，未开启思考模式为0；
  - `prompt_tokens_details.cached_tokens`：缓存命中token，未命中缓存为0。
> 备注：`completion_tokens_details`、`prompt_tokens_details` 内音频、预测相关细分字段，文本对话场景通常为`null`。

## 4. 示例运行输出
### ① 单轮对话
```
=====【1.单轮对话】=====
混元是腾讯自主研发的AI大模型系列，具备多模态理解与生成能力，可应用于对话交互、内容创作、逻辑推理等场景，支持文本、图像、代码等多种信息处理，致力于为用户提供安全、实用的智能服务。
=====【单轮对话 完整原始响应JSON】=====
{
  "id": "371661a1-6979-40d1-bc18-ec61a8a2bf98",
  "choices": [
    {
      "finish_reason": "stop",
      "index": 0,
      "logprobs": null,
      "message": {
        "content": "混元是腾讯自主研发的AI大模型系列，具备多模态理解与生成能力，可应用于对话交互、内容创作、逻辑推理等场景，支持文本、图像、代码等多种信息处理，致力于为用户提供安全、实用的智能服务。",
        "refusal": null,
        "role": "assistant",
        "annotations": null,
        "audio": null,
        "function_call": null,
        "tool_calls": null
      }
    }
  ],
  "created": 1785429817,
  "model": "hy3",
  "object": "chat.completion",
  "moderation": null,
  "service_tier": null,
  "system_fingerprint": null,
  "usage": {
    "completion_tokens": 48,
    "prompt_tokens": 19,
    "total_tokens": 67,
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
### ② 动态对话
```
=====【2.动态多轮上下文对话】=====
assistant: 1 + 3 = 4
assistant: 上一步结果是 4，再加 5：

4 + 5 = 9

所以答案是 **9**。

{
  "id": "0cab0b8e-e62a-4326-a3fc-55f3044d8974",
  "choices": [
    {
      "finish_reason": "stop",
      "index": 0,
      "logprobs": null,
      "message": {
        "content": "上一步结果是 4，再加 5：\n\n4 + 5 = 9\n\n所以答案是 **9**。",
        "refusal": null,
        "role": "assistant",
        "annotations": null,
        "audio": null,
        "function_call": null,
        "tool_calls": null
      }
    }
  ],
  "created": 1785429820,
  "model": "hy3",
  "object": "chat.completion",
  "moderation": null,
  "service_tier": null,
  "system_fingerprint": null,
  "usage": {
    "completion_tokens": 24,
    "prompt_tokens": 37,
    "total_tokens": 61,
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
