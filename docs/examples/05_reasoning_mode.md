# Example 05：Reasoning Mode（思考过程开 / 关对比）

> 来源：[TokenHub 官方文档](https://cloud.tencent.com/document/product/1823/132252)

---

## 说明

Hy3 支持深度思考模式，开启后响应中会附带 `reasoning_content` 字段（思维链）。

| 配置 | 效果 |
|------|------|
| `reasoning_effort: "low"` | 默认。轻度思考 |
| `reasoning_effort: "high"` | 深度思考，推理链更详细 |
| `thinking: {"type": "enabled"}` | 开启深度思考（等效写法） |

> hy3、hy3-preview 默认为 low。
> 在 tool call 场景下，设置 low 会被 API 自动映射为 high。

---

## 深度思考（cURL）

```bash
curl -X POST 'https://tokenhub.tencentmaas.com/v1/chat/completions' \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer YOUR_API_KEY' \
  -d '{
    "model": "hy3",
    "messages": [
      {"role": "user", "content": "小明有5个苹果，给了小红2个，又买了3个，最后还剩几个？"}
    ],
    "thinking": {"type": "enabled"},
    "stream": false
  }'
```

### 响应示例

```json
{
  "id": "REPLACED_ID",
  "object": "chat.completion",
  "created": 1775146546,
  "model": "hy3",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "小明最初有5个苹果，给了小红2个后剩下3个，又买了3个，所以最后剩下 **6个** 苹果。",
        "reasoning_content": "我们被问到：\"小明有5个苹果，给了小红2个，又买了3个，最后还剩几个？\" 这是一个简单的算术问题。让我们一步步来：\n\n1. 小明一开始有5个苹果。\n2. 他给了小红2个，所以剩下：5 - 2 = 3个苹果。\n3. 然后他又买了3个苹果，所以现在有：3 + 3 = 6个苹果。\n\n所以最后还剩6个苹果。\n\n答案：6。"
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 31,
    "completion_tokens": 132,
    "total_tokens": 163
  }
}
```

### 响应解析

```json
{
  "choices": [{
    "message": {
      "role": "assistant",
      "content": "...最后剩下 **6个** 苹果。",       // ← 最终答案
      "reasoning_content": "让我们一步步来：\n1. ..."  // ← 思维链（草稿纸）
    },
    "finish_reason": "stop"
  }],
  "usage": {
    "prompt_tokens": 31,
    "completion_tokens": 132,   // 包含思维链的 token
    "total_tokens": 163
  }
}
```

关键字段：
- 最终答案：`choices[0].message.content`
- 思维链：`choices[0].message.reasoning_content`（仅开启思考时有）
- 注意：`completion_tokens` 包含思维链的 token，所以慢思考费用更高

---

## 推理深度配置（cURL）

```bash
curl -X POST 'https://tokenhub.tencentmaas.com/v1/chat/completions' \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer YOUR_API_KEY' \
  -d '{
    "model": "hy3",
    "messages": [
      {"role": "user", "content": "小明有5个苹果，给了小红2个，又买了3个，最后还剩几个？"}
    ],
    "stream": false,
    "temperature": 0.9,
    "reasoning_effort": "high"
  }'
```

### 响应示例

```json
{
  "id": "c95dc87ecce440678c3bb08f5868fee6",
  "object": "chat.completion",
  "created": 1775146546,
  "model": "hy3",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "小明原本有5个苹果，给了小红2个后剩下：  \n5 - 2 = 3（个）  \n然后又买了3个，现在共有：  \n3 + 3 = 6（个）  \n\n所以最后还剩 **6个** 苹果。",
        "reasoning_content": "我们被问到：\"小明有5个苹果，给了小红2个，又买了3个，最后还剩几个？\" 我们需要逐步计算。\n\n初始：5个苹果。\n给了小红2个：5 - 2 = 3个苹果。\n又买了3个：3 + 3 = 6个苹果。\n所以最后还剩6个苹果。\n\n答案：6。"
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 3,
    "completion_tokens": 136,
    "total_tokens": 167
  }
}
```

---

## 对比说明

| | 关闭思考（no_think） | 开启思考（high） |
|--|---------------------|-----------------|
| 响应字段 | 仅 `content` | `content` + `reasoning_content` |
| 速度 | 快 | 慢（多生成思维链） |
| Token 消耗 | 低 | 高（思维链计入输出 token） |
| 适用场景 | 简单问答、工具调用响应速度优先 | 复杂推理、数学、代码 debug |

---

## 注意

- 在 `reasoning_effort=low/high` 的慢思考模式下进行工具调用，每一轮请求都需要回填历史 `reasoning_content`，以获取最佳效果。
- Hy3 正式版在 tool call 场景下，设置 `reasoning_effort` 为 low 时，API 会自动将 low 映射为 high。

---

## 示例输出

**深度思考（reasoning_effort=high）：**

```
思维链: 用户问了一个简单的算术问题：
小明有5个苹果。
给了小红2个：5 - 2 = 3个。
又买了3个：3 + 3 = 6个。
最后还剩几个？答案是6个。
我需要用中文清晰地回答。

最终答案: 我们来一步步算一下：
1. 小明一开始有 5个 苹果。
2. 给了小红 2 个后，还剩：5 - 2 = 3个。
3. 又买了 3 个，现在有：3 + 3 = 6个。
所以，小明最后还剩 6个 苹果。

token 消耗: 164
```

**快思考（thinking disabled）：**

```
思维链: None

最终答案: 我们一步步来算：
1. 小明一开始有 5个苹果
2. 给了小红2个：5 - 2 = 3 个
3. 又买了3个：3 + 3 = 6 个
最后还剩：6个苹果 ✅

token 消耗: 105
```
