# Basic chat

演示单轮和多轮 Chat Completions。先安装依赖并配置 `HY3_BASE_URL`、`HY3_API_KEY`、`HY3_MODEL`，再运行：

```bash
python -m pip install --upgrade openai
python examples/basic_chat.py
```

脚本发送的核心请求：

```json
{
  "model": "hy3",
  "messages": [{"role": "user", "content": "用一句话介绍 Hy3。"}],
  "temperature": 0.9,
  "top_p": 1.0,
  "max_tokens": 128,
  "extra_body": {"chat_template_kwargs": {"reasoning_effort": "no_think"}}
}
```

读取 `response.choices[0].message.content` 获取文本，读取 `response.choices[0].finish_reason` 获取结束原因；多轮请求则把历史消息继续放入 `messages`。

响应结构示例：

```json
{"id":"chatcmpl-...","choices":[{"message":{"role":"assistant","content":"Hy3 是腾讯混元团队推出的混合专家模型。"},"finish_reason":"stop"}]}
```

示例输出：

```text
single-turn: Hy3 是腾讯混元团队推出的混合专家模型。
multi-turn: 清爽且果香自然。
```

实际措辞、ID 和 token 数会因模型与部署而变化。
