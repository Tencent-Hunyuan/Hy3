# 05_reasoning_mode：Hy3 深度思考对比
> `thinking.type="disabled"`：关闭思维链，无`reasoning_content`、推理token为0；
> `thinking.type="enabled"`：开启思维链，搭配`low/medium/high`控制推理深浅，响应返回独立原始思考文本`reasoning_content`。

## 1. 完整请求
### ① HTTP 请求载荷（关闭思考 thinking=disabled）
```json
{
  "model": "hy3",
  "messages": [
    {
      "role": "user",
      "content": "水池进水每小时5吨，出水每小时3吨，初始水量10吨，多久到达30吨？"
    }
  ],
  "temperature": 0.1,
  "thinking": {"type": "disabled"}
}
```

### ② HTTP 请求载荷（开启思考 high档位）
```json
{
  "model": "hy3",
  "messages": [
    {
      "role": "user",
      "content": "水池进水每小时5吨，出水每小时3吨，初始水量10吨，多久到达30吨？"
    }
  ],
  "temperature": 0.1,
  "thinking": {"type": "enabled"},
  "reasoning_effort": "high"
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
prompt = "水池进水每小时5吨，出水每小时3吨，初始水量10吨，多久到达30吨？"

result_map = {}

# 1. 关闭深度思考对照组
print("\n=====【thinking=disabled 关闭深度思考】=====")
resp_disable = client.chat.completions.create(
    model=model_name,
    messages=[{"role": "user", "content": prompt}],
    temperature=0.1,
    extra_body={
        "thinking": {"type": "disabled"}
    }
)
content_disable = resp_disable.choices[0].message.content
print(content_disable)
result_map["disabled"] = resp_disable

# 2. 开启思考，遍历 low / medium / high 三档
for mode in ["low", "medium", "high"]:
    print(f"\n=====【thinking=enabled，reasoning_effort = {mode}】=====")
    resp = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1,
        extra_body={
            "thinking": {"type": "enabled"},
            "reasoning_effort": mode
        }
    )
    content = resp.choices[0].message.content
    print(content)
    result_map[mode] = resp

# 输出 high 档位完整原始JSON
print("\n=====【high档位完整原始响应JSON】=====")
full_resp = result_map["high"].model_dump()
print(json.dumps(full_resp, ensure_ascii=False, indent=2))
# 额外输出关闭思考的完整JSON
print("\n=====【thinking=disabled 无思考完整原始响应JSON】=====")
disable_resp = result_map["disabled"].model_dump()
print(json.dumps(disable_resp, ensure_ascii=False, indent=2))
```

> 开发重点提示：
> 1. 参数层级规则：`thinking` 是总开关，只有`type="enabled"`时，`reasoning_effort`才生效；`disabled`状态下档位参数无效；
> 2. SDK适配规则：`thinking`、`reasoning_effort`不属于OpenAI标准入参，必须封装在`extra_body`内下发，直接传参将触发类型异常；
> 3. 档位业务区分：
>    - `thinking=disabled`：关闭思维链，无`reasoning_content`字段，推理token为0，适合简单问答、摘要；
>    - `reasoning_effort=low`：轻度精简推导，步骤简短，平衡速度；
>    - `reasoning_effort=medium`：通用平衡模式，绝大多数业务场景推荐；
>    - `reasoning_effort=high`：完整分步思维链，返回独立`reasoning_content`原始思考文本，数学、逻辑、代码难题首选；
> 4. 响应专属字段：开启思考后`message.reasoning_content`存储模型内部完整推导过程，关闭思考该字段不存在；
> 5. Token统计：`usage.completion_tokens_details.reasoning_tokens`仅开启思考时有数值，关闭思考固定为0。

## 2. 完整原始响应 JSON
### 2.1 thinking=disabled 无思考完整JSON
```json
{
  "id": "5c6ee52a-8638-43ec-9095-5ef12951e0d2",
  "choices": [
    {
      "finish_reason": "stop",
      "index": 0,
      "logprobs": null,
      "message": {
        "content": "我们来分析一下：\n\n- 进水速度：5 吨/小时  \n- 出水速度：3 吨/小时  \n- 净进水速度：5 - 3 = **2 吨/小时**  \n- 初始水量：10 吨  \n- 目标水量：30 吨  \n\n需要增加的水量：  \n30 - 10 = **20 吨**\n\n所需时间：  \n20 ÷ 2 = **10 小时**\n\n**答案：10小时后水池水量到达30吨。**",
        "refusal": null,
        "role": "assistant",
        "annotations": null,
        "audio": null,
        "function_call": null,
        "tool_calls": null
      }
    }
  ],
  "created": 1785500984,
  "model": "hy3",
  "object": "chat.completion",
  "moderation": null,
  "service_tier": null,
  "system_fingerprint": null,
  "usage": {
    "completion_tokens": 109,
    "prompt_tokens": 36,
    "total_tokens": 145,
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

### 2.2 thinking=enabled reasoning_effort=high 完整JSON
```json
{
  "id": "e08e79fa-c2c1-47ae-9408-f6cd4b5d7738",
  "choices": [
    {
      "finish_reason": "stop",
      "index": 0,
      "logprobs": null,
      "message": {
        "content": "我们可以这样来计算：\n\n1. **计算净进水速度**：\n   进水每小时 5 吨，出水每小时 3 吨，所以水池每小时实际增加的水量为：\n   $5 - 3 = 2$ 吨/小时\n\n2. **计算需要增加的水量**：\n   初始水量是 10 吨，目标水量是 30 吨，还需要增加：\n   $30 - 10 = 20$ 吨\n\n3. **计算所需时间**：\n   需要增加的水量 ÷ 净进水速度 = 所需时间\n   $20 \\div 2 = 10$ 小时\n\n**答：需要 10 小时水池的水量会到达 30 吨。**",
        "refusal": null,
        "role": "assistant",
        "annotations": null,
        "audio": null,
        "function_call": null,
        "tool_calls": null,
        "reasoning_content": "用户问：水池进水每小时5吨，出水每小时3吨，初始水量10吨，多久到达30吨？\n\n分析：\n- 进水速度：5 吨/小时\n- 出水速度：3 吨/小时\n- 净进水速度：5 - 3 = 2 吨/小时\n- 初始水量：10 吨\n- 目标水量：30 吨\n- 需要增加的水量：30 - 10 = 20 吨\n- 所需时间：需要增加的水量 / 净进水速度 = 20 / 2 = 10 小时\n\n验证：\n10小时后，进水 5*10 = 50吨，出水 3*10 = 30吨，净增加 20吨。\n初始10吨 + 20吨 = 30吨。正确。\n\n回答应该清晰明了，给出计算步骤。"
      }
    }
  ],
  "created": 1785500994,
  "model": "hy3",
  "object": "chat.completion",
  "moderation": null,
  "service_tier": null,
  "system_fingerprint": null,
  "usage": {
    "completion_tokens": 329,
    "prompt_tokens": 33,
    "total_tokens": 362,
    "completion_tokens_details": {
      "accepted_prediction_tokens": null,
      "audio_tokens": null,
      "reasoning_tokens": 183,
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
- `id`：单次请求唯一标识，接口异常排查可用于检索后端日志；
- `object`：非流式完整响应固定值`chat.completion`，流式分片为`chat.completion.chunk`；
- `model`：当前调用模型标识；
- `created`：请求生成Unix时间戳；
- `choices[0].message` 核心消息结构：
  - `content`：对外展示的最终回答文本；
  - `reasoning_content`：Hy3专属扩展字段，**仅`thinking=enabled`存在**；`disabled`无该字段；
  - `finish_reason`：`stop`代表模型正常生成结束；
> 备注：`logprobs、refusal、annotations、audio、tool_calls` 普通推理场景均为null，业务开发无需关注；
- `usage` Token消耗统计模块：
  - `prompt_tokens`：输入对话总token；
  - `completion_tokens`：模型输出全部token（推理文本+回答）；
  - `total_tokens`：本次请求总消耗token；
  - `completion_tokens_details.reasoning_tokens`：思维链消耗token，关闭思考固定为0，开启思考档位越高数值越大。

## 4. 示例运行输出（完整原样）
```
=====【thinking=disabled 关闭深度思考】=====
我们来分析一下：

- 进水速度：5 吨/小时  
- 出水速度：3 吨/小时  
- 净进水速度：5 - 3 = **2 吨/小时**  
- 初始水量：10 吨  
- 目标水量：30 吨  

需要增加的水量：  
30 - 10 = **20 吨**

所需时间：  
20 ÷ 2 = **10 小时**

**答案：10小时后水池水量到达30吨。**

=====【thinking=enabled，reasoning_effort = low】=====
水池每小时净进水量为 \(5 - 3 = 2\) 吨。  
初始水量为 10 吨，目标水量为 30 吨，需要增加的水量为 \(30 - 10 = 20\) 吨。  
所需时间为 \(20 \div 2 = 10\) 小时。  

**答案：10 小时**

=====【thinking=enabled，reasoning_effort = medium】=====
水池每小时净进水量为：  
5吨（进水） - 3吨（出水） = 2吨/小时  

初始水量为10吨，需要达到30吨，即需要增加：  
30吨 - 10吨 = 20吨  

所需时间为：  
20吨 ÷ 2吨/小时 = 10小时  

**答：10小时后水池水量到达30吨。**

=====【thinking=enabled，reasoning_effort = high】=====
我们可以这样来计算：

1. **计算净进水速度**：
   进水每小时 5 吨，出水每小时 3 吨，所以水池每小时实际增加的水量为：
   $5 - 3 = 2$ 吨/小时

2. **计算需要增加的水量**：
   初始水量是 10 吨，目标水量是 30 吨，还需要增加：
   $30 - 10 = 20$ 吨

3. **计算所需时间**：
   需要增加的水量 ÷ 净进水速度 = 所需时间
   $20 \div 2 = 10$ 小时

**答：需要 10 小时水池的水量会到达 30 吨。**

=====【high档位完整原始响应JSON】=====
{
  "id": "e08e79fa-c2c1-47ae-9408-f6cd4b5d7738",
  "choices": [
    {
      "finish_reason": "stop",
      "index": 0,
      "logprobs": null,
      "message": {
        "content": "我们可以这样来计算：\n\n1. **计算净进水速度**：\n   进水每小时 5 吨，出水每小时 3 吨，所以水池每小时实际增加的水量为：\n   $5 - 3 = 2$ 吨/小时\n\n2. **计算需要增加的水量**：\n   初始水量是 10 吨，目标水量是 30 吨，还需要增加：\n   $30 - 10 = 20$ 吨\n\n3. **计算所需时间**：\n   需要增加的水量 ÷ 净进水速度 = 所需时间\n   $20 \\div 2 = 10$ 小时\n\n**答：需要 10 小时水池的水量会到达 30 吨。**",
        "refusal": null,
        "role": "assistant",
        "annotations": null,
        "audio": null,
        "function_call": null,
        "tool_calls": null,
        "reasoning_content": "用户问：水池进水每小时5吨，出水每小时3吨，初始水量10吨，多久到达30吨？\n\n分析：\n- 进水速度：5 吨/小时\n- 出水速度：3 吨/小时\n- 净进水速度：5 - 3 = 2 吨/小时\n- 初始水量：10 吨\n- 目标水量：30 吨\n- 需要增加的水量：30 - 10 = 20 吨\n- 所需时间：需要增加的水量 / 净进水速度 = 20 / 2 = 10 小时\n\n验证：\n10小时后，进水 5*10 = 50吨，出水 3*10 = 30吨，净增加 20吨。\n初始10吨 + 20吨 = 30吨。正确。\n\n回答应该清晰明了，给出计算步骤。"
      }
    }
  ],
  "created": 1785500994,
  "model": "hy3",
  "object": "chat.completion",
  "moderation": null,
  "service_tier": null,
  "system_fingerprint": null,
  "usage": {
    "completion_tokens": 329,
    "prompt_tokens": 33,
    "total_tokens": 362,
    "completion_tokens_details": {
      "accepted_prediction_tokens": null,
      "audio_tokens": null,
      "reasoning_tokens": 183,
      "rejected_prediction_tokens": null
    },
    "prompt_tokens_details": {
      "audio_tokens": null,
      "cache_write_tokens": null,
      "cached_tokens": 0
    }
  }
}

=====【thinking=disabled 无思考完整原始响应JSON】=====
{
  "id": "5c6ee52a-8638-43ec-9095-5ef12951e0d2",
  "choices": [
    {
      "finish_reason": "stop",
      "index": 0,
      "logprobs": null,
      "message": {
        "content": "我们来分析一下：\n\n- 进水速度：5 吨/小时  \n- 出水速度：3 吨/小时  \n- 净进水速度：5 - 3 = **2 吨/小时**  \n- 初始水量：10 吨  \n- 目标水量：30 吨  \n\n需要增加的水量：  \n30 - 10 = **20 吨**\n\n所需时间：  \n20 ÷ 2 = **10 小时**\n\n**答案：10小时后水池水量到达30吨。**",
        "refusal": null,
        "role": "assistant",
        "annotations": null,
        "audio": null,
        "function_call": null,
        "tool_calls": null
      }
    }
  ],
  "created": 1785500984,
  "model": "hy3",
  "object": "chat.completion",
  "moderation": null,
  "service_tier": null,
  "system_fingerprint": null,
  "usage": {
    "completion_tokens": 109,
    "prompt_tokens": 36,
    "total_tokens": 145,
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
