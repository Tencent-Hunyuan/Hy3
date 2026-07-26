# Hy3 API Examples

这组示例与根目录的 [quickstart.md](../../quickstart.md) 配套，可分别独立运行。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r examples/api/requirements.txt

export HY3_BASE_URL="https://tokenhub.tencentmaas.com/v1"
export HY3_API_KEY="替换为你的 API Key"
export HY3_MODEL="hy3"
```

| 脚本 | 内容 |
|---|---|
| `01_basic_chat.py` | 单轮、多轮对话 |
| `02_streaming.py` | 流式请求和逐 chunk 解析 |
| `03_latency_comparison.py` | TTFT 和总耗时对比 |
| `04_tool_calling.py` | 一次调用和多轮工具循环 |
| `05_reasoning_mode.py` | 思考模式开/关 |
| `06_error_handling_retry.py` | 超时、限流、网络错误重试 |

所有输出均可能因模型、负载和服务端版本不同而变化。Markdown 中展示的是响应形状和示意输出，不是固定结果。
