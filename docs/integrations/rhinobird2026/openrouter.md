# OpenRouter × 腾讯混元 Hy3 接入指南

> 适用版本：OpenRouter Web 控制台 + 任意支持自定义 base URL 的客户端（截至 2026-07）
> 难度：⭐（最省心的一条路，适合先跑通）
> 协议：OpenAI 兼容 / Chat Completions + Tool Calls + Function Calling

---

## 1. 为什么走 OpenRouter

OpenRouter 把各家模型统一成 OpenAI 兼容协议，**一次性配置就能在 Cursor / Cline / Open WebUI / 自研脚本里复用**。腾讯混元（Hy3 系）在 OpenRouter 上有官方通道，鉴权和路由都由 OpenRouter 处理，省去自建代理。

主要好处：

- 一个 API Key，跨 Web Playground、CLI、IDE 插件、Agent 平台通用。
- 模型名是字符串，切换 `hunyuan-a13b` / `tencent/hunyuan-pro` 等不动业务代码。
- 走 OpenRouter 的统一账单，不用单独开腾讯云账号也能用 Hy3（前提是 OpenRouter 已上架对应模型）。

---

## 2. 安装与版本要求

| 项目 | 要求 |
| --- | --- |
| 账号 | OpenRouter 账号（GitHub / Google / 邮箱均可注册） |
| 余额 | ≥ $0.5（Hy3 系按 token 计费，先充值再调用更稳） |
| 浏览器 | Chromium 内核最新版（Edge / Chrome 120+） |
| 可选 | `curl` 或 `openai` Python SDK ≥ 1.30 / `openai-go` ≥ 0.10（用于本地直连验证） |

无需安装任何客户端；OpenRouter 自带 Web Playground 即可对话。

---

## 3. 配置项

OpenRouter 不需要传统意义上的"配置"，只需要在控制台拿到 **API Key** 和确认 **模型 ID**。

### 3.1 申请 API Key

1. 登录 <https://openrouter.ai/> → 右上角 `Keys` → `Create Key`。
2. 命名（如 `hy3-rhinobird2026`），设置调用上限（建议先设 $5 防爆）。
3. 复制 `sk-or-v1-...` 开头的 Key，**不要泄漏到前端代码 / 截图**。

### 3.2 确认 Hy3 模型 ID

在 OpenRouter Models 页面搜索 `hunyuan` 或 `tencent`，常见可用 ID：

| 模型 ID | 定位 |
| --- | --- |
| `tencent/hunyuan-a13b` | A13B 系列（轻量、快） |
| `tencent/hunyuan-pro` | 旗舰长文 / 复杂推理 |
| `tencent/hunyuan-standard` | 通用性价比 |
| `tencent/hunyuan-lite` | 低成本/高并发 |
| `tencent/hunyuan-turbo` | 高速版 |

> 模型 ID 可能随时调整，请以 <https://openrouter.ai/models> 当前展示为准。

### 3.3 鉴权 & 协议

- **鉴权**：`Authorization: Bearer <OPENROUTER_API_KEY>`。
- **协议**：OpenAI Chat Completions（`/chat/completions`），支持 `stream=true`、Function Calling、JSON mode。
- **Base URL**：`https://openrouter.ai/api/v1`。
- **Referer / Title**（可选但推荐）：`HTTP-Referer: <你的项目主页>`、`X-Title: <项目名>`，有助于在 OpenRouter 排行榜展示。

---

## 4. 端到端第一次对话

### 4.1 Web Playground 路线（30 秒跑通）

1. 打开 <https://openrouter.ai/models?search=hunyuan>。
2. 选中一个模型（例如 `tencent/hunyuan-a13b`）。
3. 在右侧 `Chat` 输入框写入：

   ```text
   你好，请用一句话介绍腾讯混元 Hy3。
   ```

4. 点 `Send`，看到流式输出即成功。

### 4.2 命令行 / cURL 路线（验证鉴权）

```bash
curl https://openrouter.ai/api/v1/chat/completions \
  -H "Authorization: Bearer $OPENROUTER_API_KEY" \
  -H "Content-Type: application/json" \
  -H "HTTP-Referer: https://github.com/yourname/hy3-integrations" \
  -H "X-Title: hy3-rhinobird2026" \
  -d '{
    "model": "tencent/hunyuan-a13b",
    "messages": [
      {"role": "user", "content": "用一句中文解释什么是 Function Calling。"}
    ]
  }'
```

预期返回 `choices[0].message.content` 是中文答复。

### 4.3 Python 脚本（推荐作为后续 4 篇指南的"模板"）

```python
# pip install openai>=1.30
from openai import OpenAI

client = OpenAI(
    api_key="sk-or-v1-xxxxxxxxxxxxxxxx",
    base_url="https://openrouter.ai/api/v1",
    default_headers={
        "HTTP-Referer": "https://github.com/yourname/hy3-integrations",
        "X-Title": "hy3-rhinobird2026",
    },
)

resp = client.chat.completions.create(
    model="tencent/hunyuan-a13b",
    messages=[
        {"role": "system", "content": "你是一个严谨的中文技术写作者。"},
        {"role": "user", "content": "把下面这段话改写成更口语的中文：\n\n"
                                   "Hy3 是腾讯混元大模型系列，强调推理、Agent、工具调用与长文生成。"},
    ],
    temperature=0.5,
    max_tokens=512,
)
print(resp.choices[0].message.content)
```

### 4.4 真实任务：让 Hy3 跑通一次"工具调用"

```python
import json
from openai import OpenAI

client = OpenAI(api_key="sk-or-v1-xxx",
                base_url="https://openrouter.ai/api/v1")

tools = [{
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "查询某城市当前天气",
        "parameters": {
            "type": "object",
            "properties": {"city": {"type": "string"}},
            "required": ["city"],
        },
    },
}]

resp = client.chat.completions.create(
    model="tencent/hunyuan-a13b",
    messages=[{"role": "user", "content": "深圳今天会下雨吗？"}],
    tools=tools,
    tool_choice="auto",
)
msg = resp.choices[0].message
if msg.tool_calls:
    args = json.loads(msg.tool_calls[0].function.arguments)
    print("Hy3 决定调用 get_weather，参数：", args)
```

> 成功时 Hy3 会主动发起 `tool_calls`，证明它具备 **Agent / 工具调用** 核心能力。

### 4.5 截图 / GIF 录制建议

- 在 Web Playground 上跑完 4.1 + 4.4，分别截两张图，分别命名：
  - `assets/openrouter-1-first-chat.png`
  - `assets/openrouter-2-tool-call.png`
- 用 `ScreenToGif` / `LICEcap` / `Kap` 录 1 个 10 秒 GIF 展示"输入 → 切换模型 → 流式输出"。

---

## 5. 配置里的常见注意事项

1. **余额不足不会自动续费**：OpenRouter Key 创建后是空的，必须先 `Credits` 充值，模型页面才会从"需要付费"变成可选。
2. **模型名是带前缀的字符串**：一定要写 `tencent/...`，裸写 `hunyuan-a13b` 会落到别的厂商同名模型上。
3. **`HTTP-Referer` 不是必填，但强烈建议写**：写了自己项目主页，能在 OpenRouter 排行榜里被看见，也是给上游一份"礼貌"。
4. **国内访问延迟**：OpenRouter 入口在境外，模型在境内机房。如果做内网产品，建议改走腾讯云官方 API（同 base url 不同鉴权），见本目录下其他指南。
5. **不要把 Key 写进前端 JS**：OpenRouter Key 一旦泄漏，盗刷速度非常快。本地调试用 `.env`，提交前用 `.gitignore` 排除。
6. **Stream + Tool Calls 同时开启时**：先解析 `tool_calls` 字段，再读取后续 delta 内容；不要把工具调用结果当成普通文本。
7. **Function Calling 协议选错会静默失败**：如果模型只支持 `function_call` 字段（旧协议），把它改成 `tools` 字段就能解决；Hy3 全系走 OpenAI 新协议 `tools`。
8. **JSON mode 限制**：`response_format={"type":"json_object"}` 时，`messages` 里必须显式出现 "json" 字样，否则会被服务端拒绝。

---

## 6. 验证清单（Checklist）

- [ ] 已成功充值 ≥ $0.5
- [ ] 4.1 Web Playground 跑通第一句中文对话
- [ ] 4.2 cURL 命令返回 200 + 中文
- [ ] 4.3 Python 脚本本地可执行
- [ ] 4.4 Function Calling 返回 `tool_calls` 字段
- [ ] 已截 2 张图 + 1 段 GIF 存到 `assets/`

完成后即可在 Cursor / Cline / Dify 等下游工具里复用同一个 Key + base URL。

---

> 下一篇：[Cursor × Hy3](./cursor.md)
