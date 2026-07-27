# 05 · Reasoning mode（思考开 / 关）

[返回索引](./README.md) · [查看脚本](./05_reasoning_mode.py)

## 完整请求

两次请求使用同一问题与生成参数，只改变思考配置。

TokenHub 关闭思考：

```python
{
    "model": config.model,
    "messages": [{"role": "user", "content": QUESTION}],
    "temperature": 0.9,
    "top_p": 1.0,
    "max_tokens": 1024,
    "extra_body": {"thinking": {"type": "disabled"}},
}
```

TokenHub 开启深度思考：

```python
{
    "model": config.model,
    "messages": [{"role": "user", "content": QUESTION}],
    "temperature": 0.9,
    "top_p": 1.0,
    "max_tokens": 1024,
    "extra_body": {
        "thinking": {"type": "enabled"},
        "reasoning_effort": "high",
    },
}
```

自部署时，`common.reasoning_extra_body` 会自动改成 `chat_template_kwargs.reasoning_effort = no_think/high`。

## 完整响应解析

脚本分别记录：

- `message.reasoning_content`：托管/自部署 parser 支持时的思考内容；
- `message.content`：最终答案，任何模式都应以它作为用户可见结果；
- `usage`：输入、输出和总 token；
- `elapsed_seconds`：客户端观察到的端到端耗时。

不要依赖一定存在 `reasoning_content`。SDK 对扩展字段的类型声明也可能不同，示例通过共享解析器安全访问。公开推理内容可能很长，不应默认写入业务日志。

## 运行

```bash
python examples/api/05_reasoning_mode.py
```

## 示例输出

下面仅展示字段结构；真实措辞、token 和时延会变化：

```text
Direct response:
content: 能。因为 A 是 B 的子集，而 B 与 C 不相交，所以 A 与 C 也不相交。
reasoning_content: null
elapsed_seconds: 0.82

Deep reasoning:
reasoning_content: 把集合关系写为 A⊆B，且 B∩C=∅……
content: 可以推出没有 A 是 C。
elapsed_seconds: 2.41

Comparison:
{"deep":{"reasoning_returned_separately":true}}
```

深度思考通常消耗更多 token、延迟更高，适合复杂数学、代码和多步决策；简单问答优先关闭。
