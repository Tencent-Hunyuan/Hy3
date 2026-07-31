# Hy3 主流 AI 产品接入指南（Part A）

> 本文档面向**终端用户**，介绍如何在各类主流 AI 网页平台 / 客户端 / IDE / Agent 平台里，把腾讯混元 **Hy3** 大模型用起来。
> 每个工具都给出「安装与版本要求 → 配置项 → 第一次对话 → 跑通一个真实任务」的完整流程，并附常见问题。

## Hy3 接入通用信息（所有工具通用）

Hy3 提供 **OpenAI 兼容** 的 `/v1/chat/completions` 接口，因此绝大多数支持「自定义 OpenAI 兼容端点」的工具都能直接接入。通用配置如下：

| 配置项 | 值 |
|--------|-----|
| 协议 | OpenAI 兼容（`POST /v1/chat/completions`，支持 `stream` / `tools`） |
| Base URL | `https://api.hunyuan.cloud.tencent.com/v1` |
| 模型名（Model） | `hy3` |
| API Key | 腾讯云「混元大模型控制台 → API KEY 管理」生成的密钥，鉴权方式 `Authorization: Bearer <KEY>` |
| 能力 | 对话 / 流式输出 / 工具调用（function calling）/ 深度思考（`reasoning_content`） |

> **模型 ID 说明**：不同账号/区域下模型 ID 可能不同（如 `hy3`、`hy3-preview`、`hunyuan-hy3-preview` 等）。本文统一以 `hy3` 代指，**凡出现 `hy3` 之处均可替换为你控制台中有效的模型 ID**。鉴权密钥也请以腾讯云控制台实际下发为准。

> **网关选择**：Claude Code 系列（Anthropic 协议）外的指南统一使用腾讯云 **TokenHub** 网关 `https://tokenhub.tencentmaas.com`（OpenAI 兼容），与官方端点 `https://api.hunyuan.cloud.tencent.com/v1` 等价。两者皆可，按你账号控制台给出的端点填写即可；若网关要求路径带 `/v1`，请补全为 `https://tokenhub.tencentmaas.com/v1`。

### 快速自检（先确认接口通不通）

在配置任意工具前，建议先用 `curl` 验证密钥与端点可达：

```bash
curl https://api.hunyuan.cloud.tencent.com/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $HY3_API_KEY" \
  -d '{
    "model": "hy3",
    "messages": [{"role": "user", "content": "用一句话介绍你自己"}],
    "stream": false
  }'
```

能正常返回 JSON 即代表配置无误，再去对应工具里填同样的 Base URL / Key / Model。

---

## 工具指南总览

本目录已覆盖 **5** 个工具的完整接入指南，按类别分组如下（满足活动「≥ 5 个」要求）：

| 类别 | 工具 | 指南 |
|------|------|------|
| AI 桌面客户端 | **OpenCode 桌面端** | [opencode-desktop.md](./opencode-desktop.md) |
| AI 命令行工具 | **Claude Code** | [claudecode.md](./claudecode.md) |
| VS Code 插件 | **Claude Code 插件** | [claudecode-plugin.md](./claudecode-plugin.md) |
| VS Code 插件 | **Cline** | [cline.md](./cline.md) |
| VS Code 插件 | **Kilo Code** | [kilocode.md](./kilocode.md) |

### 各工具接入方式速览

- **OpenCode 桌面端**（OpenAI 兼容）：GUI 中 Provider 选 `OpenAI Compatible`，Base URL `https://tokenhub.tencentmaas.com/v1`、Key、Model(`hy3`) 填入即可。
- **Claude Code**（Anthropic 协议）：需经 Anthropic 兼容桥接层（网关或 LiteLLM），再把 `ANTHROPIC_BASE_URL` / `ANTHROPIC_API_KEY` 指向它，模型映射为 `hy3`。
- **Claude Code 插件**（Anthropic 协议）：同 Claude Code，但环境变量为 `ANTHROPIC_BASE_URL` / `ANTHROPIC_AUTH_TOKEN` / `ANTHROPIC_MODEL`，模型 `hy3`。
- **Cline**（OpenAI 兼容）：Provider 选 `OpenAI Compatible`，Base URL `https://tokenhub.tencentmaas.com`、Key、Model ID(`hy3`)。
- **Kilo Code**（OpenAI 兼容）：API 提供商选 `OpenAI 兼容`，基础 URL `https://tokenhub.tencentmaas.com/v1`、密钥、模型(`hy3`)。

---

### 其他可接入工具（一句话提示）

以下工具未单独成文，但接入方式基本一致，可作为补充参考：

- **Aider**：`export OPENAI_API_BASE=https://api.hunyuan.cloud.tencent.com/v1 && export OPENAI_API_KEY=<KEY>`，再以 `--model openai/hy3` 启动。
- **Roo Code**（VS Code 插件）：Provider 选 `OpenAI Compatible`，Base URL / Key / Model(`hy3`) 填入即可，与 Cline 完全一致。
- **WorkBuddy / CodeBuddy**：腾讯系 IDE 默认已内置混元模型，在模型选择器里直接选择 `Hunyuan` / `Hy3` 即可；如需自定义网关，可在设置里填写 OpenAI 兼容端点（同上文通用配置）。
- **Open WebUI**：「设置 → 模型 → 添加模型」填入 Base URL 与 Key，模型名 `hy3`，即可在本地聊天界面使用。

---


