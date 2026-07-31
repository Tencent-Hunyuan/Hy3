# 05 – Reasoning Mode（思考过程开 / 关对比）

同一问题下对比「直接回答」与「深度思考」的字段差异与耗时。

## 运行

```bash
python reasoning_mode.py
```

脚本会根据 `HY3_BASE_URL` 自动选择：

- **TokenHub**：`thinking` / `reasoning_effort`
- **本地**：`chat_template_kwargs.reasoning_effort`（`no_think` / `high`）

## 完整请求

### TokenHub – 开启思考

```json
{
  "model": "hy3",
  "messages": [
    {"role": "user", "content": "小明有 5 个苹果，给了小红 2 个，又买了 3 个，还剩几个？"}
  ],
  "temperature": 0.9,
  "thinking": {"type": "enabled"}
}
```

或：

```json
{
  "model": "hy3",
  "messages": [{"role": "user", "content": "..."}],
  "reasoning_effort": "high"
}
```

### 本地 vLLM / SGLang – 关闭 / 开启

```json
{
  "model": "hy3",
  "messages": [{"role": "user", "content": "..."}],
  "chat_template_kwargs": {"reasoning_effort": "no_think"}
}
```

`no_think` → 直接答；`low` / `high` → 慢思考。Python SDK 通过 `extra_body=...` 传入。

## 响应解析

| 模式 | `reasoning_content` | `content` | `usage.completion_tokens_details.reasoning_tokens` |
|:---|:---|:---|:---|
| 直接 / 弱思考 | 通常为空或很短 | 最终答案 | 多为 `0` |
| 深度思考 | 逐步推理文本 | 最终答案 | `> 0` |

```python
msg = resp.choices[0].message
reasoning = getattr(msg, "reasoning_content", None)
answer = msg.content
```

## 示例输出

```text
=== TokenHub / default (low) ===
content:
还剩 6 个。
latency_ms: 820.10

=== TokenHub / reasoning_effort=high ===
reasoning_content:
先算 5-2=3，再加 3 得到 6。...
content:
小明最后还剩 **6** 个苹果。
latency_ms: 2105.44
usage: ... reasoning_tokens > 0
```

对比结论：思考模式更适合数学、编码、复杂规划；日常闲聊可用默认 / `no_think` 降低时延与费用。
