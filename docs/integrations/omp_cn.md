<p align="left">
   <a href="omp.md">English</a>&nbsp;｜&nbsp;中文
</p>

# 在 Oh My Pi 中使用 Hy3

> Oh My Pi 是由第三方提供的终端 AI 编程 Agent。本文仅介绍 Hy3 的接入方式，具体功能和配置格式请以 [Oh My Pi 官方仓库](https://github.com/can1357/oh-my-pi)为准。


## 1. 前置条件

- 已安装 Oh My Pi，安装方法请参考[官方安装说明](https://github.com/can1357/oh-my-pi#installation)；
- 已创建可用的 Hy3 API Key；
- 当前网络环境可以访问腾讯云 TokenHub API。

可前往[腾讯云 TokenHub API Key 管理页面](https://console.cloud.tencent.com/tokenhub/apikey)创建 API Key：

```shell
export HY3_API_KEY="sk-your-hy3-api-key"
```

## 2. 配置模型

创建或编辑 `~/.omp/agent/models.yml`：

```yaml
providers:
  TencentTokenHub:
    baseUrl: https://tokenhub.tencentmaas.com/v1
    api: openai-completions
    apiKey: HY3_API_KEY
    authHeader: true
    models:
      - id: hy3
        name: Hy3
        reasoning: true
        thinking:
          minLevel: low
          maxLevel: high
          mode: effort
        input: [text]
        contextWindow: 256000
        maxTokens: 128000
        compat:
          supportsDeveloperRole: false
          supportsReasoningEffort: true
          maxTokensField: max_tokens
          reasoningEffortMap:
            low: low
            medium: medium
            high: high
          supportsToolChoice: false
          requiresReasoningContentForToolCalls: true
          requiresAssistantContentForToolCalls: true
          extraBody:
            thinking:
              type: enabled
```

> `apiKey: HY3_API_KEY` 表示读取名为 `HY3_API_KEY` 的环境变量，不要将示例中的占位符替换为真实密钥后提交到代码仓库。

## 3. 配置要点

### Provider 和接口地址

- `baseUrl` 使用腾讯云 TokenHub 的广州地域 OpenAI 兼容接口地址：`https://tokenhub.tencentmaas.com/v1`；
- 如果使用新加坡地域，应改为 `https://tokenhub-intl.tencentmaas.com/v1`，并确保 API Key 与服务地域一致；
- 这里必须保留路径后缀 `/v1`，否则 Oh My Pi 可能请求到 TokenHub 根路径，返回 `404` 或腾讯云 WAF 的 `501` HTML 页面；
- `api: openai-completions` 表示通过 OpenAI-compatible Chat Completions 接口调用 Hy3；
- `authHeader: true` 表示通过 HTTP `Authorization` 请求头发送 API Key。

### 模型和上下文限制

- `id: hy3` 是启动命令中使用的模型 ID，必须与 `omp --model TencentTokenHub/hy3` 中的名称一致；
- `reasoning: true` 和 `thinking` 配置用于启用 Hy3 的思考能力；
- `contextWindow` 和 `maxTokens` 应与模型实际支持的限制保持一致。当前模型广场显示：最大输入为 192k、最大输出为 128k、上下文窗口为 256k，因此配置中使用 `contextWindow: 256000` 和 `maxTokens: 128000`；这里按十进制 Token 数量填写，避免客户端声明的限制超过服务端限制。如果服务端限制发生变化，请以模型广场的最新信息为准。
- 最大输入和最大输出并不一定可以同时取到上限。由于上下文窗口为 256k，实际可用输出长度还会受到当前提示词、历史消息和工具调用内容占用空间的影响。
- 最大 TPM（1,000,000）和最大 RPM（60）属于服务端的限流参数，不需要写入 `models.yml`；它们只影响单位时间内可发送的 Token 数量和请求次数。

### `compat` 兼容性配置

这些字段用于让 Oh My Pi 的请求格式适配 Hy3 的 OpenAI 兼容接口：

- `supportsDeveloperRole: false`：不使用 `developer` 角色，改用兼容的消息角色；
- `maxTokensField: max_tokens`：使用 `max_tokens` 作为输出长度字段；
- `supportsReasoningEffort: true`：允许 Oh My Pi 发送 `reasoning_effort` 参数；
- `reasoningEffortMap`：将 Oh My Pi 的推理等级映射为 Hy3 支持的 `low`、`medium` 和 `high`；
- `supportsToolChoice: false`：不主动发送 `tool_choice` 参数；
- `requiresReasoningContentForToolCalls` 和 `requiresAssistantContentForToolCalls`：保留工具调用历史消息所需的推理内容和 Assistant 内容，降低思考模式下多轮工具调用出现请求错误的概率；
- `extraBody.thinking.type: enabled`：在请求体中显式开启思考模式。

`compat` 通常需要作为完整配置块提供。不要只复制其中一两个字段后期待 Oh My Pi 自动与内置模型配置合并，否则可能遗漏工具调用所需的兼容性选项。

## 4. 启动和验证

进入项目目录后执行：

```shell
cd /path/to/your-project
omp --model TencentTokenHub/hy3
```

进入 Oh My Pi 后，可以先发送一个简单请求验证连接：

```text
你好，请用一句话介绍你自己，并说明当前使用的模型。
```

如果能够正常返回结果，说明 Oh My Pi 已通过 TokenHub 成功调用 Hy3。随后建议在实际项目中运行一个包含文件修改、测试或工具调用的任务，以验证完整工作流。

在 Oh My Pi 内可以输入 `/model` 或按 `Ctrl+L` 切换模型。

## 5. Demo 展示

完整的端到端 Demo（包括实际调用截图、提示词、项目源码和测试文件）请参见：

- [Hy3 Agent Configs：Oh My Pi Demo](https://github.com/luyb177/hy3-agent-configs/tree/main/omp)

该 Demo 使用 Oh My Pi + Hy3 创建一个文本文件统计工具，并完成项目文档补充、测试编写、代码审查和运行验证。

## 6. 常见问题

### 请求地址错误

检查 `baseUrl` 是否使用了正确地域，并确认其结尾包含且只包含一个 `/v1`。同时确认 API Key 与服务地域一致。

### API Key 无效

确认当前终端会话中已经设置 `HY3_API_KEY`，且 `models.yml` 中的 `apiKey` 填写的是环境变量名 `HY3_API_KEY`，而不是未加引号的真实 Key。

### 工具调用或思考模式请求失败

检查 `thinking` 和 `compat` 是否完整，尤其是 `supportsToolChoice`、`requiresReasoningContentForToolCalls` 和 `requiresAssistantContentForToolCalls`。这些配置用于处理思考模式下的工具调用兼容性。

### 配置未生效

确认文件路径为 `~/.omp/agent/models.yml`，模型启动参数为 `TencentTokenHub/hy3`，并检查 YAML 缩进是否正确。

## 7. 参考链接

- [Oh My Pi 官方仓库](https://github.com/can1357/oh-my-pi)
- [腾讯云 TokenHub API Key 管理页面](https://console.cloud.tencent.com/tokenhub/apikey)
