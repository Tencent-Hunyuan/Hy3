# Hy3 API 在线验证记录

验证日期：2026-07-29。环境为 Python 3.11.5、OpenAI Python SDK 2.50.0，
`HY3_BASE_URL=https://tokenhub.tencentmaas.com/v1`、`HY3_MODEL=hy3`。
API Key、请求头、完整回答与思考内容均未写入仓库。

| 示例 | 在线结果 | 脱敏证据 |
|---|---|---|
| `01_basic_chat.py` | PASS | 单轮与多轮均返回 `finish_reason=stop` 和 usage |
| `02_streaming.py` | PASS | 逐 chunk 拼接完成，返回 finish reason 与 usage |
| `03_latency_compare.py` | PASS | 非流式总耗时 5.660 s；流式 TTFT 1.150 s、总耗时 4.174 s |
| `04_tool_calling.py` | PASS | Hy3 调用一次 `calculate_dilution`，本地工具返回 5.0 µL，第二轮生成答案 |
| `05_reasoning_mode.py` | PASS | 关闭时 reasoning tokens 为 0；高强度模式为 1335，且扩展字段可解析 |
| `06_error_handling_retry.py` | PASS | 在线成功路径一次完成；429/超时/退避分支由离线夹具与单测覆盖 |

这些结果证明请求与解析链路在验证时可用，不构成吞吐、延迟或可用性承诺。模型输出和网络负载会
变化；正式性能测试应固定提示与输出上限，预热后重复多轮并报告分位数。
