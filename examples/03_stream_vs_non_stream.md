# 03_non_stream_vs_stream：非流式 VS 流式时延对比
## 1. 完整请求
### ① 非流式 HTTP JSON 请求载荷
```json
{
  "model": "hy3",
  "messages": [
    {"role": "user", "content": "写一段简短人工智能科普文案"}
  ],
  "stream": false
}
```
### ② 流式 HTTP JSON 请求载荷
```json
{
  "model": "hy3",
  "messages": [
    {"role": "user", "content": "写一段简短人工智能科普文案"}
  ],
  "stream": true
}
```

### Python OpenAI SDK
```python
import os
import json
import time
import asyncio
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()

client = AsyncOpenAI(
    api_key=os.getenv("HY3_API_KEY"),
    base_url=os.getenv("HY3_BASE_URL")
)
model_name = os.getenv("HY3_MODEL")
prompt = "写一段简短人工智能科普文案"

async def run_non_stream():
    start = time.time()
    resp = await client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        stream=False
    )
    cost = time.time() - start
    text = resp.choices[0].message.content
    return cost, text, resp

async def run_stream():
    start = time.time()
    first_chunk_time = None
    full_text = ""
    final_chunk = None
    stream = await client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.9,
        stream=True,
        stream_options={"include_usage": True}
    )
    print("=====【流式实时打字效果】=====\n", end="", flush=True)
    async for chunk in stream:
        final_chunk = chunk
        if first_chunk_time is None:
            first_chunk_time = time.time()
        # 分层判空，规避delta=None报错
        if chunk.choices and len(chunk.choices) > 0:
            delta = chunk.choices[0].delta
            if delta and delta.content is not None:
                full_text += delta.content
                print(delta.content, end="", flush=True)
    print("\n")
    total_cost = time.time() - start
    ttft = first_chunk_time - start if first_chunk_time else -1
    return total_cost, ttft, full_text, final_chunk

async def main():
    # 并发同时发起流式、非流式请求
    task1 = run_non_stream()
    task2 = run_stream()
    res_non, res_stream = await asyncio.gather(task1, task2)
    non_cost, non_text, non_resp = res_non
    stream_cost, ttft_content, stream_text, last_chunk = res_stream

    print("=====【非流式完整回复文本】=====")
    print(non_text)

    print("\n=====【非流式完整原始响应JSON】=====")
    print(json.dumps(non_resp.model_dump(), ensure_ascii=False, indent=2))
    print("\n=====【流式末尾usage分片完整JSON】=====")
    print(json.dumps(last_chunk.model_dump(), ensure_ascii=False, indent=2))

    print("\n=====【时延对比指标】=====")
    print(f"非流式总耗时：{non_cost:.3f}s")
    print(f"流式首内容TTFT时延：{ttft_content:.3f}s")
    print(f"流式完整接收总耗时：{stream_cost:.3f}s")

if __name__ == "__main__":
    asyncio.run(main())
```

> 开发重点提示：
> 1. TTFT（Time To First Token）：从发起到收到第一段有效文本的时延，是流式交互核心指标；
> 2. 代码中已开启 `stream_options={"include_usage"}`，流式最后一块分片会携带完整Token用量统计。

## 2. 完整原始响应 JSON
### 2.1 非流式样例
```json
{
  "id": "bae179f7-b151-4a19-a935-4da39bf66a5a",
  "choices": [
    {
      "finish_reason": "stop",
      "index": 0,
      "logprobs": null,
      "message": {
        "content": "**什么是人工智能？**\n\n人工智能（AI）就像给机器装上了“大脑”。它让计算机通过数据学习规律，从而识别语音、看懂图片、自动翻译，甚至下棋赢过世界冠军。\n\n简单来说：人不写每一步规则，而是让机器自己从例子中“总结经验”。今天你用的刷脸支付、智能音箱，背后都是AI在默默工作。\n\n未来已来，AI不是魔法，只是数学与数据的力量。",
        "refusal": null,
        "role": "assistant",
        "annotations": null,
        "audio": null,
        "function_call": null,
        "tool_calls": null
      }
    }
  ],
  "created": 1785497596,
  "model": "hy3",
  "object": "chat.completion",
  "moderation": null,
  "service_tier": null,
  "system_fingerprint": null,
  "usage": {
    "completion_tokens": 93,
    "prompt_tokens": 21,
    "total_tokens": 114,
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
### 2.2 流式末尾用量分片样例
```json
{
  "id": "d854d7c0-fc26-423f-818a-6110359d7b4d",
  "choices": [],
  "created": 1785497596,
  "model": "hy3",
  "object": "chat.completion.chunk",
  "moderation": null,
  "service_tier": null,
  "system_fingerprint": null,
  "usage": {
    "completion_tokens": 98,
    "prompt_tokens": 21,
    "total_tokens": 119,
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
  - `message`：完整消息主体，包含最终回答文本；
  - `finish_reason`：生成终止原因，`stop` 代表正常结束。
> 备注：`logprobs、refusal、annotations、audio、moderation、service_tier、system_fingerprint` 普通对话场景通常为`null`，常规开发无需关注。
- `usage`：Token消耗统计，用于计费、限流观测：
  - `prompt_tokens`：输入上下文总token；
  - `completion_tokens`：模型输出token；
  - `total_tokens`：总消耗token；
  - `completion_tokens_details.reasoning_tokens`：深度思考token，未开启思考模式为0；
  - `prompt_tokens_details.cached_tokens`：缓存命中token，未命中缓存为0。

## 4. 示例运行输出
```
🌟**什么是人工智能？**

人工智能（AI）就像给机器装上了“大脑”。它通过大量数据和算法，让电脑学会看（识图）、听（语音）、说（对话）和思考（决策）。

从你手机里的语音助手，到短视频的推荐算法，AI早已悄悄融入生活。它不神秘，只是用代码模拟人类智能，帮我们把复杂的事变简单。🚀

想了解更多？关注AI，就是关注未来的生活方式。

=====【非流式完整回复文本】=====
**什么是人工智能？**

人工智能（AI）就像给机器装上了“大脑”。它让计算机通过数据学习规律，从而识别语音、看懂图片、自动翻译，甚至下棋赢过世界冠军。

简单来说：人不写每一步规则，而是让机器自己从例子中“总结经验”。今天你用的刷脸支付、智能音箱，背后都是AI在默默工作。

未来已来，AI不是魔法，只是数学与数据的力量。

=====【非流式完整原始响应JSON】=====
{
  "id": "bae179f7-b151-4a19-a935-4da39bf66a5a",
  "choices": [
    {
      "finish_reason": "stop",
      "index": 0,
      "logprobs": null,
      "message": {
        "content": "**什么是人工智能？**\n\n人工智能（AI）就像给机器装上了“大脑”。它让计算机通过数据学习规律，从而识别语音、看懂图片、自动翻译，甚至下棋赢过世界冠军。\n\n简单来说：人不写每一步规则，而是让机器自己从例子中“总结经验”。今天你用的刷脸支付、智能音箱，背后都是AI在默默工作。\n\n未来已来，AI不是魔法，只是数学与数据的力量。",
        "refusal": null,
        "role": "assistant",
        "annotations": null,
        "audio": null,
        "function_call": null,
        "tool_calls": null
      }
    }
  ],
  "created": 1785497596,
  "model": "hy3",
  "object": "chat.completion",
  "moderation": null,
  "service_tier": null,
  "system_fingerprint": null,
  "usage": {
    "completion_tokens": 93,
    "prompt_tokens": 21,
    "total_tokens": 114,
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

=====【流式末尾usage分片完整JSON】=====
{
  "id": "d854d7c0-fc26-423f-818a-6110359d7b4d",
  "choices": [],
  "created": 1785497596,
  "model": "hy3",
  "object": "chat.completion.chunk",
  "moderation": null,
  "service_tier": null,
  "system_fingerprint": null,
  "usage": {
    "completion_tokens": 98,
    "prompt_tokens": 21,
    "total_tokens": 119,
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

=====【时延对比指标】=====
非流式总耗时：5.053s
流式首内容TTFT时延：0.994s
流式完整接收总耗时：2.904s
```