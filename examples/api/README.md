# Hy3 API examples

这 6 个示例按“基础对话 → 流式 → 性能测量 → 工具循环 → 思考模式 → 生产级重试”的顺序组织。每个 `.py` 可独立运行；共享的配置和解析代码在 [`common.py`](./common.py)。

## 准备

```bash
python -m pip install -r examples/api/requirements.txt
```

设置 `HY3_BASE_URL`、`HY3_API_KEY`、`HY3_MODEL` 和 `HY3_API_STYLE`。可复制 [`.env.example`](./.env.example) 查看字段，但示例不会自动读取 `.env`；请把值注入进程环境，避免意外提交密钥。完整步骤见[根目录 quickstart](../../quickstart.md)。

## 索引

| 示例 | 运行命令 | 学习重点 |
|---|---|---|
| [01 Basic chat](./01_basic_chat.md) | `python examples/api/01_basic_chat.py` | 单轮、多轮、usage |
| [02 Streaming](./02_streaming.md) | `python examples/api/02_streaming.py` | 空 chunk、增量文本、流式 usage |
| [03 Latency](./03_latency_compare.md) | `python examples/api/03_latency_compare.py --warmup` | 首输出、首可见 token、总耗时 |
| [04 Tool calling](./04_tool_calling.md) | `python examples/api/04_tool_calling.py` | tool schema、参数校验、有界循环 |
| [05 Reasoning](./05_reasoning_mode.md) | `python examples/api/05_reasoning_mode.py` | 思考开关、深度、reasoning_content |
| [06 Retry](./06_error_handling.md) | `python examples/api/06_error_handling.py` | 超时、429、5xx、退避与抖动 |

## 输出与安全

- 文档里的输出是**结构示例**，不是稳定的逐字断言；实时回答和时延会变化。
- 代码只从环境变量读取 Key，不会打印配置对象或 Authorization header。
- 工具示例只执行白名单中的本地函数，并对 JSON 参数做严格校验。
- 重试示例关闭 SDK 内置重试，避免两层重试叠加，并限制最大尝试次数。
