# Streaming

演示流式请求、逐 chunk 解析和最终文本重建：

```bash
python -m pip install --upgrade openai
python examples/streaming.py
```

请求在普通 Chat Completions 参数上增加 `stream: true` 和可选的 `stream_options.include_usage`：

```json
{"model":"hy3","messages":[{"role":"user","content":"用三点说明流式输出的好处。"}],"temperature":0.9,"top_p":1.0,"max_tokens":256,"stream":true,"stream_options":{"include_usage":true}}
```

每个 chunk 先判断 `chunk.choices` 是否为空，再读取 `chunk.choices[0].delta.content`；末尾 chunk 可能没有 choices，不能直接索引。把非空文本片段追加后，用 `"".join(parts)` 得到完整回答，并从 `finish_reason`、`usage` 读取结束状态和用量。

示例输出：

```text
1. 更快看到首字。
2. 适合实时展示。
3. 长回答无需等待全部生成。
full text: 1. 更快看到首字。2. 适合实时展示。3. 长回答无需等待全部生成。
finish_reason: stop
usage: CompletionUsage(completion_tokens=..., prompt_tokens=..., total_tokens=...)
```
