# Hy3 API Quickstart

> 面向开发者，目标：**5 分钟跑通第一次调用，半小时上手主要能力**。
> Hy3 提供 **OpenAI 兼容** 接口，你可以直接用 `curl` 或官方 `openai` Python SDK 调用，无需学习新 API。

---

## 1. 基础信息

| 项目 | 值 | 说明 |
|---|---|---|
| **协议** | OpenAI Chat Completions 兼容 | 端点 `/v1/chat/completions` |
| **Base URL** | `http://127.0.0.1:8000/v1`（本地自部署）<br>或云端 `https://tokenhub.tencentmaas.com/v1`（腾讯云 TokenHub 平台，活动发放） | 见下方「配置 Base URL」 |
| **API Key** | 本地自部署：`EMPTY`<br>云端：服务商下发的密钥 | 通过环境变量传入，勿硬编码 |
| **Model 名** | `hy3` | `served-model-name` 由部署方指定，默认 `hy3` |
| **上下文长度** | 256K | —— |
| **速率限制** | 本地自部署：无限制（受显存/并发约束）<br>云端：以服务方套餐为准 | 云端超限会返回 `429`，见第 5 节重试 |

### 推荐参数（来自官方 README）

```text
temperature = 0.9
top_p       = 1.0
```

### 思考模式开关（Hy3 特有）

Hy3 通过 `chat_template_kwargs.reasoning_effort` 控制是否进行深度思考：

| 取值 | 行为 |
|---|---|
| `no_think` | 默认，**直接回答**，不输出推理过程（最快） |
| `low` | 轻度思考 |
| `high` | 深度链式推理，适合数学 / 代码 / 复杂逻辑（TokenHub 托管端点将思考融入最终 `content`，不单独回传 `reasoning_content`） |

```python
# 关闭思考（默认）
extra_body = {"chat_template_kwargs": {"reasoning_effort": "no_think"}}

# 开启深度思考
extra_body = {"chat_template_kwargs": {"reasoning_effort": "high"}}
```

---

## 2. 5 分钟跑通第一次调用

### 前置条件

```bash
pip install openai requests   # Python SDK + curl 不需要额外安装
```

配置环境变量（把下面三行写进你的 shell 或 `.env`）：

```bash
# 本地自部署
export HY3_BASE_URL="http://127.0.0.1:8000/v1"
export HY3_API_KEY="EMPTY"
# 云端（腾讯云 TokenHub，活动发放）
export HY3_BASE_URL="https://tokenhub.tencentmaas.com/v1"
export HY3_API_KEY="<你的密钥>"
export HY3_MODEL="hy3"
```

> **云端注意（腾讯云 TokenHub）**：在 `模型广场 → 语言模型 → hy3` 页面点击 **`开启后付费`** 激活服务（hy3 自带 100 万 tokens 免费体验额度，到期 2027-07-26，本任务用量远小于此，等同免费）。未激活时调用会返回 `401006 endpoint is inactive: INSUFFICIENT_BALANCE`；**首次成功调用后平台会自动创建同名在线推理服务**，之后即可正常调用。密钥请勿硬编码进代码。

> 还没有本地服务？用 vLLM 一行起服务（需 8×GPU，详见仓库 README 的 Deployment 章节）：
> `vllm serve tencent/Hy3 --tensor-parallel-size 8 --tool-call-parser hy_v3 --reasoning-parser hy_v3 --enable-auto-tool-choice --port 8000 --served-model-name hy3`

### 方式 A：curl

```bash
curl -s "$HY3_BASE_URL/chat/completions" \
  -H "Authorization: Bearer $HY3_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "'"$HY3_MODEL"'",
    "messages": [{"role": "user", "content": "用一句话介绍你自己。"}],
    "temperature": 0.9,
    "top_p": 1.0,
    "chat_template_kwargs": {"reasoning_effort": "no_think"}
  }'
```

### 方式 B：Python（openai SDK）

```python
import os
from openai import OpenAI

client = OpenAI(
    base_url=os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1"),
    api_key=os.getenv("HY3_API_KEY", "EMPTY"),
)
MODEL = os.getenv("HY3_MODEL", "hy3")

resp = client.chat.completions.create(
    model=MODEL,
    messages=[{"role": "user", "content": "用一句话介绍你自己。"}],
    temperature=0.9,
    top_p=1.0,
    extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}},
)
print(resp.choices[0].message.content)
```

运行：`python quickstart_demo.py` → 输出模型自我介绍文本。

---

## 3. 参数说明

| 参数 | 类型 | 默认值 | 作用 | 建议 |
|---|---|---|---|---|
| `temperature` | float | `1.0` | 采样随机度，越低越确定 | 官方推荐 `0.9` |
| `top_p` | float | `1.0` | 核采样，与 temperature 二选一控随机 | 官方推荐 `1.0` |
| `max_tokens` | int | 模型上限 | 单次回复最大 token 数 | 长文/推理任务调大 |
| `stop` | string[] | `[]` | 遇到这些字符串立即停止生成 | 多段生成时可控截断 |
| `tools` | object[] | `[]` | 提供给模型的外部函数声明 | 配合 `tool_calls` 使用 |
| `stream` | bool | `false` | 是否流式返回 | 聊天 UI 建议 `true` |
| `chat_template_kwargs.reasoning_effort` | string | `no_think` | **思考模式开关**（Hy3 特有） | 复杂任务用 `high` |

> 注意：Hy3 的思考模式通过 `extra_body`（或 curl 中的 `chat_template_kwargs`）传递，不是 OpenAI 标准字段。

---

## 4. 常见报错排查

| 现象 | 可能原因 | 解决 |
|---|---|---|
| `Connection refused` / `APIConnectionError` | Base URL 不可达，服务没起 | 确认服务在跑：`curl $HY3_BASE_URL/models` |
| `401 Unauthorized` | API Key 错误 | 本地填 `EMPTY`；云端核对密钥 |
| `404 Not Found` | 路径或 model 名错 | 确认端点含 `/v1`，model 为 `hy3`（或部署方指定名） |
| `429 Too Many Requests` | 触发速率限制 | 降并发 + 指数退避重试，见 `examples/error_handling` |
| `401006 endpoint is inactive` | TokenHub 上 hy3 服务未激活（多为未「开启后付费」） | 在模型页点「开启后付费」激活，首次调用会自动创建在线推理服务 |
| `504001 upstream response timed out` | 端点冷启动或过载 | 等待后重试；若持续出现联系平台售后 |
| `timeout` / `APITimeoutError` | 网络慢或推理久 | 调大 `timeout`，开启 `stream` 拿首 token |
| `reasoning_content` 为空 | 思考模式关着 | 设 `reasoning_effort: "high"` |
| 工具调用不触发 | 缺 `--enable-auto-tool-choice` / parser | 部署加 `--tool-call-parser hy_v3 --enable-auto-tool-choice` |

---

## 5. 下一步：Examples 索引

进入 [`examples/`](./examples/) 查看 6 个独立示例，每个都含**完整请求 + 响应解析 + 示例输出**：

| 示例 | 覆盖能力 |
|---|---|
| [basic_chat](./examples/basic_chat.md) | 单轮 / 多轮对话 |
| [streaming](./examples/streaming.md) | 流式 + 逐 chunk 解析 |
| [latency_compare](./examples/latency_compare.md) | 首 token 时延 / 总耗时对比 |
| [tool_calling](./examples/tool_calling.md) | 一次调用 + 多轮工具循环 |
| [reasoning_mode](./examples/reasoning_mode.md) | 思考开 / 关对比 |
| [error_handling](./examples/error_handling.md) | 超时 / 限流 / 网络错误重试退避 |

所有示例统一读取环境变量 `HY3_BASE_URL` / `HY3_API_KEY` / `HY3_MODEL`，无需改代码即可在本地与云端之间切换。
