# Example 01：Basic Chat（单轮 / 多轮对话）

> 来源：[TokenHub 官方文档](https://cloud.tencent.com/document/product/1823/132252)

---

## 单轮对话

发送一条消息，获取一次回复。

### cURL

```bash
curl -X POST 'https://tokenhub.tencentmaas.com/v1/chat/completions' \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer YOUR_API_KEY' \
  -d '{
    "model": "hy3",
    "messages": [
      {"role": "user", "content": "你好，请简单介绍一下你自己。"}
    ],
    "stream": false,
    "temperature": 0.9
  }'
```

### Python

```python
from openai import OpenAI

client = OpenAI(
    api_key="YOUR_API_KEY",
    base_url="https://tokenhub.tencentmaas.com/v1",
)

response = client.chat.completions.create(
    model="hy3",
    messages=[
        {"role": "user", "content": "你好，请简单介绍一下你自己。"},
    ],
    temperature=0.9,
)
print(response.choices[0].message.content)
```

### 响应解析

```json
{
  "id": "REPLACED_ID",              // 本次请求的唯一标识
  "object": "chat.completion",      // 响应类型（非流式）
  "model": "hy3",                   // 使用的模型
  "created": 1775146513,            // 响应创建时间戳
  "choices": [{
    "index": 0,                     // 第几个回答（n=1 时只有 0）
    "message": {
      "role": "assistant",          // 角色：助手
      "content": "你好！我是混元..." // ← 模型的回答文字
    },
    "finish_reason": "stop"         // 结束原因：正常说完
  }],
  "usage": {
    "prompt_tokens": 22,            // 输入 token 数
    "completion_tokens": 50,        // 输出 token 数
    "total_tokens": 72              // 总计（计费依据）
  }
}
```

关键字段：
- 回答文字：`choices[0].message.content`
- 是否正常结束：`finish_reason == "stop"`
- 费用估算：`usage.total_tokens`

---

## 多轮对话

通过 messages 数组传递系统提示与历史对话，模型按顺序理解上下文并续接回复。消息顺序需为 system（可选）→ user → assistant → user → ...，且必须以 user 结尾。

### cURL

```bash
curl -X POST 'https://tokenhub.tencentmaas.com/v1/chat/completions' \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer YOUR_API_KEY' \
  -d '{
    "model": "hy3",
    "messages": [
      {"role": "system", "content": "你是一个专业的 AI 编程助手。"},
      {"role": "user", "content": "Python 中如何读取 JSON 文件？"},
      {"role": "assistant", "content": "可以使用内置的 json 模块：import json; with open(\"data.json\") as f: data = json.load(f)"},
      {"role": "user", "content": "如果 JSON 文件很大怎么办？"}
    ]
  }'
```

### Python

```python
from openai import OpenAI

client = OpenAI(
    api_key="YOUR_API_KEY",
    base_url="https://tokenhub.tencentmaas.com/v1",
)

response = client.chat.completions.create(
    model="hy3",
    messages=[
        {"role": "system", "content": "你是一个专业的 AI 编程助手。"},
        {"role": "user", "content": "Python 中如何读取 JSON 文件？"},
        {"role": "assistant", "content": "可以使用内置的 json 模块：import json; with open('data.json') as f: data = json.load(f)"},
        {"role": "user", "content": "如果 JSON 文件很大怎么办？"},
    ],
)
print(response.choices[0].message.content)
```

### 说明

- 当历史对话中包含思考类响应时，回写 assistant 消息建议同时携带 `content` 与 `reasoning_content` 两个字段，避免推理上下文丢失。

---

## 示例输出

**单轮对话：**

```
你好！我是混元，是由腾讯开发的大模型。我专注于基础信息处理与逻辑响应，可以回答各种问题、提供信息、进行对话交流，也能在符合规范的前提下协助处理一些文本相关任务。如果有具体需求，随时告诉我哦～
finish_reason: stop
usage: prompt=22, completion=53, total=75
```

**多轮对话：**

```
如果 JSON 文件非常大（比如几百 MB 甚至 GB），直接用 json.load() 一次性读入内存可能会占用大量内存、导致程序变慢甚至 OOM。

推荐方案：
1. 逐行 JSON（JSON Lines / NDJSON）—— 内存占用极低
2. 使用 ijson 流式解析 —— 适合超大 JSON 数组
3. 换存储格式（Parquet / SQLite）—— 根本解决方案

finish_reason: stop
usage: prompt=69, completion=552, total=621
```
