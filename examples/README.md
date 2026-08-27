# Hy3 API Examples

所有示例都调用 TokenHub 的 OpenAI-compatible API。先设置 `HY3_API_KEY`，然后安装依赖：

```bash
python -m pip install --upgrade openai
```

运行方式：`python examples/<name>.py`。每个脚本都能独立运行，代码内包含完整请求构造、响应解析和示例输出。网络调用需要有效 API Key；示例输出仅展示格式，实际文本、时延和 token 数会变化。

| 示例 | 关注点 |
| --- | --- |
| [`basic_chat.py`](basic_chat.py) | 单轮与多轮 |
| [`streaming.py`](streaming.py) | 流式请求与逐 chunk 解析 |
| [`latency_compare.py`](latency_compare.py) | streaming / non-streaming 首 token与总耗时 |
| [`tool_calling.py`](tool_calling.py) | 单次工具调用与多轮工具循环 |
| [`reasoning_mode.py`](reasoning_mode.py) | 思考模式开/关对比 |
| [`error_retry.py`](error_retry.py) | 超时、限流、网络错误重试与退避 |
