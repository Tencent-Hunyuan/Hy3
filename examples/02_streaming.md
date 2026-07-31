# 02_streaming：流式输出
## 1. 完整请求
### HTTP JSON 请求载荷
```json
{
  "model": "hy3",
  "messages": [
    {"role": "user", "content": "简单介绍什么是AI Agent"}
  ],
  "temperature": 0.9,
  "stream": true,
  "stream_options": {
    "include_usage": true
  }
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

stream = client.chat.completions.create(
    model=model_name,
    messages=[{"role": "user", "content": "简单介绍什么是AI Agent"}],
    temperature=0.9,
    stream=True,
    stream_options={"include_usage": True}  # 末尾chunk返回完整usage统计
)

full_text = ""
final_chunk = None

for chunk in stream:
    final_chunk = chunk
    # 安全判断：存在choices数组且存在delta文本才拼接
    if chunk.choices and len(chunk.choices) > 0:
        delta_content = chunk.choices[0].delta.content
        if delta_content is not None:
            full_text += delta_content
            print(delta_content, end="", flush=True)

# 打印流式最后一块完整JSON
print("\n\n=====【流式最后一块完整响应JSON】=====")
full_resp = final_chunk.model_dump()
print(json.dumps(full_resp, ensure_ascii=False, indent=2))
```

> 开发重点提示：
>  需要手动循环拼接所有delta内容，得到完整回答。

## 2. 完整原始响应 JSON（流式最后一块）
```json
{
  "id": "367b2614-bc8e-44f4-bd18-2c66800fe570",
  "choices": [],
  "created": 1785431063,
  "model": "hy3",
  "object": "chat.completion.chunk",
  "moderation": null,
  "service_tier": null,
  "system_fingerprint": null,
  "usage": {
    "completion_tokens": 193,
    "prompt_tokens": 20,
    "total_tokens": 213,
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
- `object`：流式块固定为 `chat.completion.chunk`，区分非流式 `chat.completion`。
- `model`：处理本次请求的模型名称。
- `created`：Unix 时间戳，代表请求创建时刻。
- `choices`：增量文本数组。
  > 注意：本样例为末尾用量块，`choices` 为空数组，仅用于返回token用量；中间文本chunk会携带`delta`增量内容。
- `usage`：仅在开启 `include_usage` 时，于最后一块返回完整Token消耗统计：
  - `prompt_tokens`：输入上下文总token；
  - `completion_tokens`：模型输出token；
  - `total_tokens`：总消耗token；
  - `completion_tokens_details.reasoning_tokens`：深度思考token，未开启思考模式为0；
  - `prompt_tokens_details.cached_tokens`：缓存命中token，未命中缓存为0。
> 备注：`moderation、service_tier、system_fingerprint`、音频与预测相关细分字段，普通流式场景常为`null`，常规开发无需关注。

## 4. 示例运行输出
```
**AI Agent（人工智能代理）** 是一种能够**自主感知环境、进行决策并执行动作**以实现特定目标的人工智能系统。

简单来说，它不像传统程序那样“你给指令、它做一步”，而是更像一个有主动性的“助手”：

- **感知**：通过文本、语音、图像、传感器数据等获取信息  
- **思考/规划**：利用大模型或规则系统理解任务、拆解步骤、做决策  
- **行动**：调用工具（如搜索、写代码、发邮件、控制设备）来完成任务  
- **反馈与迭代**：根据结果调整行为，直到目标达成  

**例子**：  
- 帮你自动查资料并写周报的助手  
- 能自己下单、跟踪物流的购物代理  
- 在游戏中自主探索并完成任务的角色  

相比普通聊天机器人，AI Agent 的核心特点是：**有目标、能自主行动、会用工具**。

=====【流式最后一块完整响应JSON】=====
{
  "id": "367b2614-bc8e-44f4-bd18-2c66800fe570",
  "choices": [],
  "created": 1785431063,
  "model": "hy3",
  "object": "chat.completion.chunk",
  "moderation": null,
  "service_tier": null,
  "system_fingerprint": null,
  "usage": {
    "completion_tokens": 193,
    "prompt_tokens": 20,
    "total_tokens": 213,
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