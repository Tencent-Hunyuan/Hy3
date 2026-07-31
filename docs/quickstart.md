# Hy3 API Quickstart

> 面向开发者的快速上手指南：5 分钟跑通第一次调用，30 分钟掌握核心能力（对话 / 流式 / 工具调用 / 思考模式）。

---

## 前置条件

| 依赖 | 要求 |
|------|------|
| Python | ≥ 3.8 |
| SDK | `pip install openai` |
| 账号 | 腾讯云账号（[注册](https://cloud.tencent.com/)） |
| API Key | 见下方 [获取 API Key](#获取-api-key) |

---

## 1. 基础信息

| 项目 | 值 |
|------|-----|
| Base URL | `https://tokenhub.tencentmaas.com/v1` |
| Model Name | `hy3` |
| 协议 | 兼容 **OpenAI Chat Completions** 及 Anthropic 协议，可直接使用 `openai` SDK 接入 |
| 计费 | 输入 ¥1 / 百万 token · 输出 ¥4 / 百万 token · 缓存命中 ¥0.25 / 百万 token |
| 免费额度 | 新用户可领取 **100 万 token 免费体验包**（覆盖 Hy3 及平台内所有模型，有效期 1 年） |
| 速率限制 | 按 RPM（每分钟请求数）和 TPM（每分钟 Token 数）双维度限流，超限返回 HTTP 429。具体配额因套餐而异，可在控制台「模型详情」页查看 |

### 获取 API Key

1. 注册 / 登录 [腾讯云](https://cloud.tencent.com/)
2. 打开 [TokenHub API Key 管理页](https://console.cloud.tencent.com/tokenhub/apikey)
3. 点击「创建 API Key」，复制并妥善保存


---

## 2. 最小可运行示例

原理：向 Base URL 发送一个 POST 请求，Header 带上 API Key 做身份认证，Body 里放模型名 + 消息列表，服务器返回 JSON 回复。把下面的 `sk-xxxxxxxx` 换成你自己的 Key 即可运行。

### 2.1 cURL

> 来源：[TokenHub 官方文档](https://cloud.tencent.com/document/product/1823/132252)

```bash
curl -X POST 'https://tokenhub.tencentmaas.com/v1/chat/completions' \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer YOUR_API_KEY' \
  -d '{
    "model": "hy3",
    "messages": [
      {"role": "user", "content": "你好，请简单介绍一下你自己。"}
    ],
    "stream": false,
    "temperature": 0.9
  }'
```

将 `YOUR_API_KEY` 替换为你在 TokenHub 创建的 Key 即可运行。

### 2.2 Python（openai SDK）

> 来源：[TokenHub 官方文档](https://cloud.tencent.com/document/product/1823/132252)

```python
from openai import OpenAI

client = OpenAI(
    api_key="YOUR_API_KEY",
    base_url="https://tokenhub.tencentmaas.com/v1",
)

response = client.chat.completions.create(
    model="hy3",
    messages=[
        {"role": "user", "content": "你好，请简单介绍一下你自己。"},
    ],
    temperature=0.9,
)
print(response.choices[0].message.content)
```

将 `YOUR_API_KEY` 替换为你的 Key，然后运行 `python your_script.py` 即可。

---

## 3. 参数说明

> 以下参数均通过请求 Body 传入，兼容 OpenAI Chat Completions 接口规范。来源：[TokenHub 官方文档](https://cloud.tencent.com/document/product/1823/132252)

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `temperature` | float | 1.0 | 控制输出随机性。值越低回答越确定，值越高越发散。建议范围 0～1 |
| `top_p` | float | 1.0 | 核采样截断。只从累计概率达到 top_p 的候选 token 中采样。与 temperature 二选一调整即可 |
| `max_tokens` | int | 无限制 | 限制模型最大输出 token 数。达到上限后强制截断 |
| `stop` | string / list | 无 | 停止序列。模型生成到该字符串时立即结束输出 |
| `tools` | list | 无 | 工具定义列表。传入后模型可返回工具调用请求，实现 agent 工具循环 |
| `stream` | bool | false | 是否流式输出。true 时服务器逐 chunk 返回，false 时一次性返回完整结果 |

### 思考模式（Hy3 特有）

> 来源：[Hy3 GitHub README](https://github.com/Tencent-Hunyuan/Hy3)

通过 `extra_body` 中的 `reasoning_effort` 参数控制：

| 值 | 效果 |
|------|------|
| `"high"` | 慢思考（默认）。模型先输出思维链（reasoning_content），再给出最终答案 |
| `"no_think"` | 快思考。跳过思维链，直接输出答案，响应更快、token 消耗更少 |

Python 传参方式：

```python
response = client.chat.completions.create(
    model="hy3",
    messages=[...],
    extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}},
)
```

---

## 4. 常见报错排查

> 来源：[TokenHub API 错误码说明](https://cloud.tencent.com/document/product/1823/131595)

| HTTP 状态码 | 原因 | 解决方法 |
|------------|------|----------|
| **401** | API Key 错误、过期或未传入 | 检查 `Authorization: Bearer <key>` 是否正确，前往 [API Key 管理页](https://console.cloud.tencent.com/tokenhub/apikey) 核对 |
| **400** | 参数错误（model 名拼写错、messages 缺失等） | 对照上方示例检查请求体字段 |
| **429** | 请求频率超过限额（RPM / TPM） | 等待几秒后重试，或降低调用频率 |
| **500 / 502 / 503** | 服务端临时异常 | 等待片刻后重试，持续失败则携带 `request_id` 提交工单 |

完整错误码列表见 [TokenHub API 错误码说明](https://cloud.tencent.com/document/product/1823/131595)。

---

## 5. Examples 索引

| # | 文件 | 内容 |
|---|------|------|
| 01 | [basic_chat.md](examples/01_basic_chat.md) | 单轮 / 多轮对话 |
| 02 | [streaming.md](examples/02_streaming.md) | 流式请求 + 逐 chunk 解析 |
| 03 | [streaming_vs_non_streaming.md](examples/03_streaming_vs_non_streaming.md) | 首 token 时延 / 总耗时对比 |
| 04 | [tool_calling.md](examples/04_tool_calling.md) | 工具调用（一次 + 多轮循环） |
| 05 | [reasoning_mode.md](examples/05_reasoning_mode.md) | 思考模式开 / 关对比 |
| 06 | [error_handling_and_retry.md](examples/06_error_handling_and_retry.md) | 超时 / 限流 / 网络错误的重试与退避 |
