# Hy3 API Examples

配套文档：[API Quickstart](../../docs/quickstart.md)

## 准备

```bash
cd examples/api
pip install -r requirements.txt

export HY3_API_KEY="sk-xxxx"
export HY3_BASE_URL="https://tokenhub.tencentmaas.com/v1"   # 国际站用 tokenhub-intl...；本地用 http://127.0.0.1:8000/v1
export HY3_MODEL="hy3"
```

每个示例如下运行：

```bash
# 脚本
python 01_basic_chat/basic_chat.py

# Notebook（可选）
jupyter notebook 01_basic_chat/basic_chat.ipynb
```

请将仓库根目录加入 `PYTHONPATH`，或从 `examples/api` 目录执行（脚本已做 `sys.path` 处理）。

## 目录

| # | 示例 | 内容 |
|:---|:---|:---|
| 01 | [basic_chat](01_basic_chat/) | 单轮 / 多轮对话 |
| 02 | [streaming](02_streaming/) | 流式请求 + 逐 chunk 解析 |
| 03 | [latency_compare](03_latency_compare/) | 非流式 vs 流式（首 token / 总耗时） |
| 04 | [tool_calling](04_tool_calling/) | 一次工具调用 + 多轮工具循环 |
| 05 | [reasoning_mode](05_reasoning_mode/) | 思考过程开 / 关对比 |
| 06 | [error_handling](06_error_handling/) | 超时 / 限流 / 网络错误的重试与退避 |

每个目录包含：`README.md`（完整请求、响应解析、示例输出）+ `.py` + `.ipynb`。
