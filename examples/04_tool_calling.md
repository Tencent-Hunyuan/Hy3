## 04_function_calling：工具调用
> 说明：本示例演示完整工具调用闭环：模型识别需求→发起工具调用→本地执行函数→回填工具结果→生成自然语言回复。
## 1. 完整请求
### ① 第一轮 HTTP 请求载荷（携带工具定义，模型触发工具调用）
```json
{
  "model": "hy3",
  "messages": [
    {"role": "user", "content": "深圳今天天气怎么样？"}
  ],
  "tools": [
    {
      "type": "function",
      "function": {
        "name": "get_weather",
        "description": "获取指定城市的当前天气信息",
        "parameters": {
          "type": "object",
          "properties": {
            "city": {
              "type": "string",
              "description": "城市名称，例如：北京、深圳"
            }
          },
          "required": ["city"]
        }
      }
    }
  ],
  "tool_choice": "auto",
  "stream": false
}
```
### ② 第二轮 HTTP 请求载荷（追加工具调用消息与工具返回结果）
```json
{
  "model": "hy3",
  "messages": [
    {"role": "user", "content": "深圳今天天气怎么样？"},
    {
      "role": "assistant",
      "tool_calls": [
        {
          "id": "chatcmpl-tool-8d55c0046b1a475ab4b65cd4f0676efd",
          "type": "function",
          "function": {
            "name": "get_weather",
            "arguments": "{\"city\": \"深圳\"}"
          }
        }
      ]
    },
    {
      "role": "tool",
      "tool_call_id": "chatcmpl-tool-8d55c0046b1a475ab4b65cd4f0676efd",
      "name": "get_weather",
      "content": "28~33℃，多云，微风"
    }
  ],
  "tools": [
    {
      "type": "function",
      "function": {
        "name": "get_weather",
        "description": "获取指定城市的当前天气信息",
        "parameters": {
          "type": "object",
          "properties": {
            "city": {
              "type": "string",
              "description": "城市名称，例如：北京、深圳"
            }
          },
          "required": ["city"]
        }
      }
    }
  ],
  "stream": false
}
```
### Python OpenAI SDK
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

# 工具函数定义：获取城市天气（模拟数据）
def get_weather(city: str):
    mock_data = {
        "深圳": "28~33℃，多云，微风",
        "北京": "22~29℃，晴天"
    }
    return mock_data.get(city, f"暂无{city}天气数据")

# 工具描述结构体，遵循OpenAI function calling标准
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "获取指定城市的当前天气信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称，例如：北京、深圳"
                    }
                },
                "required": ["city"]
            }
        }
    }
]

# 初始对话上下文
messages = [
    {"role": "user", "content": "深圳今天天气怎么样？"}
]

# 第一轮请求：模型自主判断是否调用工具
resp_tool = client.chat.completions.create(
    model=model_name,
    messages=messages,
    tools=tools,
    tool_choice="auto"
)
msg = resp_tool.choices[0].message
# 第一轮：先输出文本内容，再输出JSON
print("=====【第一轮模型工具调用内容】=====")
print(msg)
print("\n=====【第一轮工具调用完整原始响应JSON】=====")
print(json.dumps(resp_tool.model_dump(), ensure_ascii=False, indent=2))

# 判定存在工具调用，执行本地逻辑并回填结果
if msg.tool_calls:
    # 将模型工具调用消息存入上下文
    messages.append(msg)
    # 遍历多工具调用（兼容多函数场景）
    for tool_call in msg.tool_calls:
        func_name = tool_call.function.name
        args = json.loads(tool_call.function.arguments)
        # 匹配本地函数执行
        if func_name == "get_weather":
            res_data = get_weather(args["city"])
        else:
            res_data = "不存在该工具方法"
        # 工具结果回写到对话上下文
        messages.append({
            "role": "tool",
            "tool_call_id": tool_call.id,
            "name": func_name,
            "content": res_data
        })
    # 第二轮请求：传入工具返回数据，生成自然语言最终回答
    resp_final = client.chat.completions.create(
        model=model_name,
        messages=messages,
        tools=tools
    )
    # 第二轮：先输出文本回答，再输出JSON，满足你的顺序要求
    print("\n=====【模型最终自然语言回答】=====")
    print(resp_final.choices[0].message.content)
    print("\n=====【第二轮最终回答完整原始响应JSON】=====")
    print(json.dumps(resp_final.model_dump(), ensure_ascii=False, indent=2))
else:
    # 无工具调用场景兜底
    print("\n=====【模型直接回答，未触发工具调用】=====")
    print(msg.content)
```

> 开发重点提示：
> 1. `tool_choice="auto"`：模型自动判断是否需要调用工具；可选 `required` 强制调用、`none` 禁止调用；
> 2. `tool` 角色消息必须携带与调用匹配的 `tool_call_id`，用于关联本次工具请求；

## 2. 完整原始响应 JSON
### 2.1 第一轮 工具调用响应JSON
```json
{
  "id": "6e7b0158-31fe-465d-a256-f09a52adf35d",
  "choices": [
    {
      "finish_reason": "tool_calls",
      "index": 0,
      "logprobs": null,
      "message": {
        "content": "",
        "refusal": null,
        "role": "assistant",
        "annotations": null,
        "audio": null,
        "function_call": null,
        "tool_calls": [
          {
            "id": "chatcmpl-tool-8d55c0046b1a475ab4b65cd4f0676efd",
            "function": {
              "arguments": "{\"city\": \"深圳\"}",
              "name": "get_weather"
            },
            "type": "function"
          }
        ]
      }
    }
  ],
  "created": 1785498403,
  "model": "hy3",
  "object": "chat.completion",
  "moderation": null,
  "service_tier": null,
  "system_fingerprint": null,
  "usage": {
    "completion_tokens": 20,
    "prompt_tokens": 210,
    "total_tokens": 230,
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
### 2.2 第二轮 最终自然回答响应JSON
```json
{
  "id": "de7ff87b-0e97-4bc0-ba40-9494ef6fd3dd",
  "choices": [
    {
      "finish_reason": "stop",
      "index": 0,
      "logprobs": null,
      "message": {
        "content": "深圳今天的天气情况如下：\n\n- **气温**：28～33℃\n- **天气**：多云\n- **风力**：微风\n\n整体比较温暖，早晚温差不大，穿轻薄透气的衣物比较合适，出门记得做好防晒和补水哦～",
        "refusal": null,
        "role": "assistant",
        "annotations": null,
        "audio": null,
        "function_call": null,
        "tool_calls": null
      }
    }
  ],
  "created": 1785498404,
  "model": "hy3",
  "object": "chat.completion",
  "moderation": null,
  "service_tier": null,
  "system_fingerprint": null,
  "usage": {
    "completion_tokens": 53,
    "prompt_tokens": 249,
    "total_tokens": 302,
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
- `object`：非流式完整响应固定为 `chat.completion`；流式分片为 `chat.completion.chunk`。
- `model`：处理本次请求的模型名称。
- `created`：Unix 时间戳，代表请求创建时刻。
- `choices`：模型生成结果数组：
  - `index`：结果序号，单次请求一般为0；
  - `message`：完整消息主体：
    - `tool_calls`：模型需要调用的工具数组，触发工具调用时非空；
    - `content`：普通回答文本，触发工具调用时通常为空；
  - `finish_reason`：终止原因：
    - `stop`：正常生成自然语言回答结束；
    - `tool_calls`：模型判定需要调用工具，返回调用参数。
> 备注：`logprobs、refusal、annotations、audio、function_call、moderation、service_tier、system_fingerprint` 普通工具调用场景通常为`null`，一般业务开发无需关注。
- `usage`：Token消耗统计，用于计费、限流观测：
  - `prompt_tokens`：输入上下文总token；携带tools、多轮消息时数值更大；
  - `completion_tokens`：模型输出token；
  - `total_tokens`：总消耗token；
  - `completion_tokens_details.reasoning_tokens`：深度思考token，未开启思考模式为0；
  - `prompt_tokens_details.cached_tokens`：缓存命中token，未命中缓存为0。

## 4. 示例运行输出
```
=====【第一轮模型工具调用内容】=====
ChatCompletionMessage(content='', refusal=None, role='assistant', annotations=None, audio=None, function_call=None, tool_calls=[ChatCompletionMessageFunctionToolCall(id='chatcmpl-tool-8d55c0046b1a475ab4b65cd4f0676efd', function=Function(arguments='{"city": "深圳"}', name='get_weather'), type='function')])

=====【第一轮工具调用完整原始响应JSON】=====
{
  "id": "6e7b0158-31fe-465d-a256-f09a52adf35d",
  "choices": [
    {
      "finish_reason": "tool_calls",
      "index": 0,
      "logprobs": null,
      "message": {
        "content": "",
        "refusal": null,
        "role": "assistant",
        "annotations": null,
        "audio": null,
        "function_call": null,
        "tool_calls": [
          {
            "id": "chatcmpl-tool-8d55c0046b1a475ab4b65cd4f0676efd",
            "function": {
              "arguments": "{\"city\": \"深圳\"}",
              "name": "get_weather"
            },
            "type": "function"
          }
        ]
      }
    }
  ],
  "created": 1785498403,
  "model": "hy3",
  "object": "chat.completion",
  "moderation": null,
  "service_tier": null,
  "system_fingerprint": null,
  "usage": {
    "completion_tokens": 20,
    "prompt_tokens": 210,
    "total_tokens": 230,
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

=====【模型最终自然语言回答】=====
深圳今天的天气情况如下：

- **气温**：28～33℃
- **天气**：多云
- **风力**：微风

整体比较温暖，早晚温差不大，穿轻薄透气的衣物比较合适，出门记得做好防晒和补水哦～

=====【第二轮最终回答完整原始响应JSON】=====
{
  "id": "de7ff87b-0e97-4bc0-ba40-9494ef6fd3dd",
  "choices": [
    {
      "finish_reason": "stop",
      "index": 0,
      "logprobs": null,
      "message": {
        "content": "深圳今天的天气情况如下：\n\n- **气温**：28～33℃\n- **天气**：多云\n- **风力**：微风\n\n整体比较温暖，早晚温差不大，穿轻薄透气的衣物比较合适，出门记得做好防晒和补水哦～",
        "refusal": null,
        "role": "assistant",
        "annotations": null,
        "audio": null,
        "function_call": null,
        "tool_calls": null
      }
    }
  ],
  "created": 1785498404,
  "model": "hy3",
  "object": "chat.completion",
  "moderation": null,
  "service_tier": null,
  "system_fingerprint": null,
  "usage": {
    "completion_tokens": 53,
    "prompt_tokens": 249,
    "total_tokens": 302,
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