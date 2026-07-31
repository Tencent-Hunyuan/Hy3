# Reasoning mode

对比关闭思考和开启较高思考强度时的请求与返回：

```bash
python -m pip install --upgrade openai
python examples/reasoning_mode.py
```

两次请求只改变：

```json
{"extra_body":{"chat_template_kwargs":{"reasoning_effort":"no_think"}}}
```

或：

```json
{"extra_body":{"chat_template_kwargs":{"reasoning_effort":"high"}}}
```

正常答案读取 `response.choices[0].message.content`。部分网关会额外提供 `message.reasoning_content`，脚本用 `getattr` 兼容该字段；不要假设所有部署都会返回它，也不要把它当作稳定的业务协议。

示例输出：

```text
[no_think] content: 最终价格是 150 元。
[high] content: 先计算 200×0.8=160，再计算 160-10=150，所以最终价格是 150 元。
[high] reasoning_content: ...
```

字段名和内容取决于 serving stack，实际接入时应打印完整 message 做兼容性确认。
