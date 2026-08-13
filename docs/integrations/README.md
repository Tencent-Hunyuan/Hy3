# Hy3 接入指南（Integrating Hy3）

> 本目录由 **2026 腾讯犀牛鸟开源人才培养计划 · Issue #4「Build a vibe-coded application powered by Hy3」** 贡献。
> 关联应用仓库：[hy3-gomoku](https://github.com/L-85/hy3-gomoku) —— 基于 Hy3 驱动的水墨风五子棋网页应用（含 ≤1min 演示视频 `assets/demo.mp4`，README 已写明 Hy3 在系统中的角色）。

## 这是什么

[Hy3](https://github.com/Tencent-Hunyuan/Hy3) 是腾讯混元开源的 MoE 大模型（295B 总参数 / 21B 激活 / 256K 上下文，Apache 2.0）。它提供 **OpenAI 兼容的 Chat Completions API**，因此可以零改造成本地接进绝大多数支持 OpenAI 协议的开源工具与产品。

本目录汇总如何把 Hy3 接进 6 个主流 AI 工具 / 产品（均为 OpenAI 兼容接入）：

- 聚合 API：OpenRouter
- AI IDE：Cursor
- AI 工具：WorkBuddy
- VS Code 编码插件：Cline、Continue
- 低代码 / Agent 平台：Dify

每篇指南都含**安装与版本要求、配置项、端到端 demo、常见注意事项**四部分。

## Hy3 API 速览

### 方式一：腾讯云 TokenHub（国内首选，官方 + 免费额度）

- **Base URL**：`https://tokenhub.tencentmaas.com/v1`
- **Model**：`hy3`
- **API Key**：在 [腾讯云 TokenHub 控制台](https://console.cloud.tencent.com/tokenhub/apikey) 创建
- 新账号赠送 50–100 万 tokens 免费额度（90 天有效），OpenAI 兼容协议

### 方式二：SiliconFlow（国际站）

> ⚠️ 注意：Hy3 上架的是 SiliconFlow **国际站**（siliconflow.com），**国内站**（siliconflow.cn）模型广场暂无此模型，两边账号与模型不同步。

- **Base URL**：`https://api.siliconflow.com/v1`
- **Model**：`tencent/Hy3`
- **API Key**：在 [SiliconFlow 国际站](https://siliconflow.com) 获取

### 方式三：Novita

- **Base URL**：`https://api.novita.ai/openai`
- **Model**：`tencent/hy3`
- **API Key**：在 [Novita 控制台](https://novita.ai) 获取

### 方式四：自建（vLLM / SGLang）

- **Base URL**：`http://127.0.0.1:8000/v1`
- **Model**：`hy3`
- 参见上游仓库 README 的 [Deployment](https://github.com/Tencent-Hunyuan/Hy3/tree/rhinobird2026#deployment) 章节。

### 关键能力与参数

- **协议**：OpenAI Chat Completions（`/v1/chat/completions`），支持 `stream: true`。
- **思考模式**：通过 `extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think | low | high"}}` 控制 —— `no_think` 直接回答（最快），`high` 深度思考链。
- **工具调用**：支持 function calling。vLLM 部署时使用 `--tool-call-parser hy_v3`，SGLang 部署时使用 `--tool-call-parser hunyuan`。
- **长上下文**：256K（262,144 tokens）。
- **思考链**：vLLM 推理引擎在流式返回中通过额外字段携带中间思考过程（可在前端展示）；云端 API（腾讯云 TokenHub / SiliconFlow / Novita）通常由平台自动处理，无需手动解析。
- **推荐参数**（来自官方 README）：`temperature=0.9`，`top_p=1.0`。

### 最小可运行示例

Python：

```python
from openai import OpenAI

client = OpenAI(base_url="https://tokenhub.tencentmaas.com/v1", api_key="YOUR_KEY")

stream = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "用一句话介绍五子棋的必胜策略"}],
    stream=True,
)
for chunk in stream:
    delta = chunk.choices[0].delta.content
    if delta:
        print(delta, end="")
```

curl：

```bash
curl https://tokenhub.tencentmaas.com/v1/chat/completions \
  -H "Authorization: Bearer $HY3_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"hy3","messages":[{"role":"user","content":"你好"}],"stream":true}'
```

## 接入指南索引

| 工具 | 类型 | 指南 |
| --- | --- | --- |
| OpenRouter | 聚合 API 平台 | [openrouter.md](./openrouter.md) |
| Cursor | AI IDE | [cursor.md](./cursor.md) |
| WorkBuddy | AI 办公工作台 | [workbuddy.md](./workbuddy.md) |
| Cline | VS Code 编码插件 | [cline.md](./cline.md) |
| Continue | VS Code / JetBrains 编码插件 | [continue.md](./continue.md) |
| Dify | LLMOps / 工作流 | [dify.md](./dify.md) |

## 说明

- 各指南中的「配置示意图」为示意，实际界面以各工具最新版本为准；部署成功后可替换为真实截图。
- 所有示例使用 `reasoning_effort` 默认（`no_think`）以获得最快响应；数学 / 编码 / 推理类复杂任务可设 `high`。
- 本目录内容为社区贡献，不隶属于各工具官方文档。
