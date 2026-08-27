# Hy3 API Quickstart

本指南面向第一次接入 Hy3 API 的开发者：5 分钟跑通第一次调用，半小时了解多轮对话、流式输出、工具调用和思考模式。

> 本文使用腾讯云 TokenHub 的 OpenAI Chat Completions 兼容接口。接口、模型能力和配额可能随账号套餐变化；以 TokenHub 控制台和官方文档为准。

## 1. 准备工作

1. 在 TokenHub 控制台开通服务并创建 API Key。
2. 将 Key 保存到环境变量，不要写入代码或提交到 Git：

```bash
# macOS / Linux
export HY3_API_KEY="your-api-key"

# Windows PowerShell
$env:HY3_API_KEY = "your-api-key"
```

默认配置：

| 项目 | 值 |
| --- | --- |
| Base URL | `https://tokenhub.tencentmaas.com/v1` |
| Chat endpoint | `POST /chat/completions` |
| Model | `hy3` |
| 鉴权 | `Authorization: Bearer $HY3_API_KEY` |
| 上下文窗口 | 256K tokens |
| 最大输入 | 192K tokens |
| 最大输出 | 128K tokens |
| 速率限制 | 按 TokenHub 账号/套餐的 QPM、TPM 配额执行；没有适用于所有账号的固定值，请在控制台查看 |

安装 Python SDK：

```bash
python -m pip install --upgrade openai
```

## 2. 5 分钟完成第一次调用

### cURL

```bash
curl -sS "https://tokenhub.tencentmaas.com/v1/chat/completions" \
  -H "Authorization: Bearer ${HY3_API_KEY}" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "hy3",
    "messages": [{"role": "user", "content": "用一句话介绍你自己。"}],
    "temperature": 0.9,
    "stream": false
  }'
```

典型响应（内容会变化）：

```json
{
  "id": "chatcmpl-example",
  "object": "chat.completion",
  "model": "hy3",
  "choices": [{
    "index": 0,
    "message": {"role": "assistant", "content": "你好，我是腾讯混元 Hy3。"},
    "finish_reason": "stop"
  }],
  "usage": {"prompt_tokens": 18, "completion_tokens": 12, "total_tokens": 30}
}
```

### Python（OpenAI SDK）

保存为 `hello_hy3.py` 后运行 `python hello_hy3.py`：

```python
import os
from openai import OpenAI

client = OpenAI(
    api_key=os.environ["HY3_API_KEY"],
    base_url="https://tokenhub.tencentmaas.com/v1",
)

response = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "用一句话介绍你自己。"}],
    temperature=0.9,
)

message = response.choices[0].message
print(message.content)
print("usage:", response.usage)
```

## 3. 常用参数

| 参数 | 作用 | 建议 |
| --- | --- | --- |
| `temperature` | 随机性；越高越发散 | 通用任务从 `0.9` 开始；需要稳定时调低 |
| `top_p` | nucleus sampling，与 temperature 二选一调优更容易 | 默认/推荐 `1.0` |
| `max_tokens` | 本次最多生成的 token 数 | 按任务设置，过小会截断 |
| `stop` | 一个字符串或字符串数组，命中后停止 | 仅在有明确分隔符时使用 |
| `tools` | 声明可调用的函数工具 | 需要服务端支持 Function Calling；见工具示例 |
| `thinking` | 控制保留式思考 | `{"type":"enabled"}` 开启；`{"type":"disabled"}` 关闭（Hy3 默认关闭） |

例如开启思考并限制输出：

```python
response = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "解释 0.1 + 0.2 为什么不总是精确等于 0.3。"}],
    temperature=0.9,
    top_p=1.0,
    max_tokens=800,
    extra_body={"thinking": {"type": "enabled"}},
)
```

`message.reasoning_content` 可能出现在开启思考的响应中；生产应用通常只展示 `message.content`，不要依赖思考内容的格式或是否返回。

## 4. 半小时上手路线

- 单轮与多轮：把历史消息按顺序放入 `messages`，并保留 assistant 的完整消息。
- 流式：设置 `stream=True`，逐个读取 `chunk.choices[0].delta.content`；不要把 chunk 当成完整 JSON 响应。
- 工具：模型返回 `tool_calls` 后执行本地函数，把 `role=tool` 的结果追加回 `messages`，再次请求直到得到最终文本。
- 思考：复杂推理开启 `thinking`，普通问答关闭；对比时记录首 token 时延和总耗时。

完整脚本见 [`examples/`](examples/)。每个脚本都包含请求构造、响应解析和示例输出。

## 5. 常见报错排查

| 状态/现象 | 常见原因 | 处理方式 |
| --- | --- | --- |
| `401` / `Unauthorized` | Key 缺失、过期或 Bearer 格式错误 | 检查 `HY3_API_KEY`，请求头必须是 `Authorization: Bearer <key>` |
| `403` | 账号未开通 Hy3 或 Key 没有模型权限 | 在 TokenHub 控制台开通服务并检查 Key 的可访问范围 |
| `404` | Base URL 或路径多/少了 `/v1` | 使用 `https://tokenhub.tencentmaas.com/v1/chat/completions` |
| `400` | JSON、model、messages 或参数类型错误 | 先用本文最小请求，再逐项加参数；检查 `stop`、`tools` 格式 |
| `429` / `tpm rate limit exceeded` | 触发账号的 QPM/TPM 配额或系统限流 | 遵守 `Retry-After`（如有），指数退避并加随机抖动；降低并发/输出长度，必要时查看或升级套餐 |
| `408` / `504` / `Timeout` | 请求或上游生成超时 | 设置合理 timeout；只对未完成请求重试，避免无幂等副作用 |
| 网络连接错误 | DNS、代理、TLS 或临时网络故障 | 检查网络和代理；对连接错误做有限次数指数退避 |
| 流式输出末尾缺内容 | 只读取了 delta，未处理空 delta 或停止标记 | 只拼接非空 `delta.content`，并记录 `finish_reason` |

重试建议：仅重试 429、408、5xx 和连接超时；默认 3 次，等待 `min(30, 2**attempt + random jitter)` 秒。不要把 API Key 打入日志。

## 6. 相关官方资料

- [TokenHub 混元调用指南](https://cloud.tencent.cn/document/product/1823/132252)
- [TokenHub 语言模型调用概览](https://cloud.tencent.cn/document/product/1823/130079)
- [TokenHub 深度思考](https://cloud.tencent.cn/document/product/1823/131208)
- [Hy3 模型仓库](https://github.com/Tencent-Hunyuan/Hy3)
