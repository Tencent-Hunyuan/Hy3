# 01 – Basic Chat（单轮 / 多轮）

## 运行

```bash
export HY3_API_KEY=sk-xxxx
python basic_chat.py
# 或打开 basic_chat.ipynb
```

## 完整请求

### 单轮

```json
{
  "model": "hy3",
  "messages": [
    {"role": "user", "content": "你好！请用一句话介绍你自己。"}
  ],
  "temperature": 0.9,
  "top_p": 1.0
}
```

### 多轮

消息顺序：`system`（可选）→ `user` → `assistant` → `user` → …，且以 `user` 收尾。

```json
{
  "model": "hy3",
  "messages": [
    {"role": "system", "content": "你是一名简洁的 Python 编程助手。"},
    {"role": "user", "content": "如何用 Python 读取 JSON 文件？"},
    {"role": "assistant", "content": "使用内置 json 模块：..."},
    {"role": "user", "content": "如果文件很大该怎么办？"}
  ],
  "temperature": 0.9,
  "top_p": 1.0
}
```

## 响应解析

| 字段 | 含义 |
|:---|:---|
| `choices[0].message.role` | 固定为 `assistant` |
| `choices[0].message.content` | 模型回复正文 |
| `choices[0].finish_reason` | 通常为 `stop` |
| `usage.prompt_tokens` / `completion_tokens` / `total_tokens` | Token 统计 |

Python：

```python
text = response.choices[0].message.content
usage = response.usage
```

## 示例输出

```text
=== Single-turn request ===
...
content:
你好！我是腾讯混元团队研发的大语言模型 Hy，擅长推理、编程与多轮任务协作。

usage: CompletionUsage(prompt_tokens=18, completion_tokens=42, total_tokens=60, ...)

=== Multi-turn request ===
...
content:
大文件不要一次性 json.load。可以：
1) 若是 JSON Lines，按行迭代解析；
2) 使用 ijson 等流式解析库；
3) 拆成多个小文件再分批处理。
```
