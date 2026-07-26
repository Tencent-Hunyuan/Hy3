<p align="left">
   <a href="github_copilot_cli.md">English</a>&nbsp;｜&nbsp;中文
</p>

# 在 GitHub Copilot CLI 中使用 Hy3

> 本文介绍如何通过 BYOK（Bring Your Own Key，自带密钥）方式，在 GitHub Copilot CLI 中配置并使用 Hy3。

GitHub Copilot CLI 是一个运行在终端中的 AI 编程工具，可用于代码问答、代码分析、文件修改以及其他编码任务。本文介绍通过 Anthropic 兼容 Provider 在 Copilot CLI 中调用 Hy3 的方法。

## 1. 工具简介

Copilot CLI 的具体功能和配置项可能随版本更新而变化，相关内容以文末官方文档为准。

## 2. 安装与版本要求

需要准备：

- Node.js 22 或更高版本；
- GitHub Copilot CLI；
- 可用的 Hy3 API Key；
- 能够访问 TokenHub API 的网络环境。

安装 Copilot CLI：

```shell
npm install -g @github/copilot
```

详细安装说明参见 [GitHub Copilot CLI 官方入门指南](https://docs.github.com/en/copilot/how-tos/copilot-cli/cli-getting-started)。

## 3. 获取 Hy3 API Key

可通过[腾讯云 TokenHub API Key 管理页面](https://console.cloud.tencent.com/tokenhub/apikey)创建 API Key，并妥善保存。以下示例中的 Key 为占位符：

```text
sk-your-hy3-api-key
```

## 4. 配置 Hy3

> **注意：** 以下 `BASE_URL` 为广州地域的 TokenHub Anthropic 兼容接口地址。使用新加坡地域时，应改为 `https://tokenhub-intl.tencentmaas.com`，并确保 API Key 与 `BASE_URL` 属于同一地域。

### macOS / Linux

```shell
export COPILOT_PROVIDER_TYPE=anthropic
export COPILOT_PROVIDER_BASE_URL="https://tokenhub.tencentmaas.com"
export COPILOT_PROVIDER_API_KEY="sk-your-hy3-api-key"
export COPILOT_MODEL=hy3
```

### Windows PowerShell

```powershell
$env:COPILOT_PROVIDER_TYPE = "anthropic"
$env:COPILOT_PROVIDER_BASE_URL = "https://tokenhub.tencentmaas.com"
$env:COPILOT_PROVIDER_API_KEY = "sk-your-hy3-api-key"
$env:COPILOT_MODEL = "hy3"
```

环境变量宜仅在当前终端会话中设置，避免将 API Key 直接写入脚本或提交到代码仓库。

由于 `hy3` 不在 Copilot CLI 的内置模型目录中，启动时可能出现以下提示：

```text
Model "hy3" is not in the built-in catalog. Using defaults for:
prompt tokens (COPILOT_PROVIDER_MAX_PROMPT_TOKENS),
output tokens (COPILOT_PROVIDER_MAX_OUTPUT_TOKENS).
```

这表示 Copilot CLI 无法从内置目录读取 Hy3 的 Token 限制，并不代表 Hy3 接入失败。为了明确指定 Hy3 的限制，可以配置：

根据模型广场信息，Hy3 当前最大输入为 192k、最大输出为 128k，上下文窗口为 256k。Copilot CLI 的这两个环境变量分别对应提示词和输出 Token 上限；上下文窗口还会受到系统提示词、历史消息和工具调用内容的影响，实际可用长度可能低于模型标称上限。

### macOS / Linux

```shell
export COPILOT_PROVIDER_MAX_PROMPT_TOKENS=192000
export COPILOT_PROVIDER_MAX_OUTPUT_TOKENS=128000
```

### Windows PowerShell

```powershell
$env:COPILOT_PROVIDER_MAX_PROMPT_TOKENS = "192000"
$env:COPILOT_PROVIDER_MAX_OUTPUT_TOKENS = "128000"
```

运行以下命令可以查看当前版本支持的 Provider 环境变量：

```shell
copilot help providers
```

## 5. 启动并验证连接

启动 Copilot CLI：

```shell
copilot
```

进入交互界面后，可以发送一条简单消息验证连接：

```text
你好，请用一句话介绍你自己，并说明当前使用的模型。
```

如果能够正常返回结果，说明 Copilot CLI 已成功通过 TokenHub 调用 Hy3。

## 6. Demo 展示

完整的端到端 Demo（包括实际调用截图、提示词、项目源码和测试文件）请参见：

- [Hy3 Agent Configs：GitHub Copilot CLI Demo](https://github.com/luyb177/hy3-agent-configs/tree/main/copilot-cli)

该 Demo 使用 Hy3 驱动 Copilot CLI 创建一个文本文件统计工具，并完成文档补充、测试编写、代码审查和运行验证。

## 7. MCP 提示说明

启动时可能看到：

```text
Third-party MCP servers are disabled by your organization's Copilot policy.
Only built-in servers are available.
```

这表示当前 GitHub 组织或企业策略禁止使用第三方 MCP Server，只允许使用 Copilot 内置的 MCP Server。MCP Server 是为 Copilot 提供额外工具或外部数据访问能力的服务，与 Hy3 模型服务不是同一个概念。

因此：

- 普通对话、代码生成和不依赖第三方 MCP 的任务通常不受影响；
- 依赖自定义 MCP Server 的任务可能无法运行；
- 该提示不代表 Hy3 API Key 或模型配置失败；
- 如确实需要使用第三方 MCP Server，需要联系组织或企业管理员调整相关策略。

## 8. 常见问题

### 模型不在内置目录中

这是因为 `hy3` 是通过自定义 Provider 接入的模型。可以检查 `COPILOT_MODEL=hy3` 是否正确，并按本文配置 Token 限制。

### API Key 无效

检查 API Key 是否完整、是否已过期，以及环境变量是否在启动 Copilot CLI 的同一个终端会话中生效。不要在文档、截图或代码仓库中公开真实 Key。

### MCP Server 无法使用

检查是否出现 `Third-party MCP servers are disabled...` 提示。如果是组织策略限制，个人用户无法在本地配置中绕过，需要联系管理员。

## 9. 参考链接

- [GitHub Copilot CLI 官方入门指南](https://docs.github.com/en/copilot/how-tos/copilot-cli/cli-getting-started)
- [GitHub Copilot CLI Provider 配置说明](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-config-dir-reference)
- [GitHub Copilot CLI MCP 配置说明](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-mcp-servers)
- [GitHub Copilot CLI BYOK 文档](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/use-byok-models)
