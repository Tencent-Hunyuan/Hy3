<p align="left">
   <a href="pi.md">English</a>&nbsp;｜&nbsp;中文
</p>

# 在 Pi 中使用 Hy3

> Pi（pi-mono）是由第三方提供的终端编码 Agent。本文介绍如何通过 OpenAI 兼容接口在 Pi 中接入 Hy3，具体功能和配置格式请以 [Pi 官方仓库](https://github.com/earendil-works/pi-mono)为准。

## 1. 安装 Pi

请先安装 Node.js，然后执行：

```shell
npm install -g @mariozechner/pi-coding-agent
```

安装完成后，可以通过以下命令确认是否安装成功：

```shell
pi --version
```

Linux/macOS 用户也可以参考 Pi 官方安装方式：

```shell
curl -fsSL https://pi.dev/install.sh | sh
```

## 2. 配置 Hy3

Pi 通过 `models.json` 支持自定义 Provider。配置文件位置：

- Linux/macOS：`~/.pi/agent/models.json`
- Windows：`%USERPROFILE%\.pi\agent\models.json`

先在当前终端会话中设置 API Key：

### macOS / Linux

```shell
export HY3_API_KEY="<你的 Hy3 API Key>"
```

### Windows PowerShell

```powershell
$env:HY3_API_KEY = "<你的 Hy3 API Key>"
```

然后将 Hy3 添加到 `models.json`：

```json
{
  "providers": {
    "TencentTokenHub": {
      "baseUrl": "https://tokenhub.tencentmaas.com/v1",
      "api": "openai-completions",
      "apiKey": "$HY3_API_KEY",
      "models": [
        {
          "id": "hy3",
          "name": "Hy3",
          "contextWindow": 256000,
          "maxTokens": 128000,
          "input": ["text"],
          "reasoning": true,
          "thinkingLevelMap": {
            "off": null,
            "minimal": null,
            "low": "low",
            "medium": "medium",
            "high": "high",
            "xhigh": null,
            "max": null
          },
          "compat": {
            "supportsDeveloperRole": false,
            "supportsReasoningEffort": true,
            "maxTokensField": "max_tokens",
            "supportsToolChoice": false,
            "requiresReasoningContentOnAssistantMessages": true,
            "thinkingFormat": "hy3"
          }
        }
      ]
    }
  }
}
```

如果使用新加坡地域，将 `baseUrl` 改为：

```text
https://tokenhub-intl.tencentmaas.com/v1
```

请确保 API Key 与服务地域一致。`apiKey: "$HY3_API_KEY"` 表示读取环境变量，不要将真实 API Key 写入配置文件或提交到代码仓库。

## 3. 配置要点

- `api: "openai-completions"`：通过 OpenAI-compatible Chat Completions 接口调用 Hy3；
- `baseUrl` 必须包含 `/v1`，否则可能请求到错误路径；
- `contextWindow: 256000`：对应模型广场显示的 256k 上下文窗口；
- `maxTokens: 128000`：对应模型广场显示的 128k 最大输出 Token；
- `reasoning: true`：启用模型的推理能力；
- `thinkingLevelMap`：将 Pi 的推理等级映射为 Hy3 支持的 `low`、`medium` 和 `high` 三档，并隐藏不支持的等级；
- `supportsDeveloperRole: false`：让 Pi 使用 `system` 消息，而不是 Hy3 当前不接受的 `developer` 消息；
- `supportsReasoningEffort: true`：允许 Pi 发送 `reasoning_effort` 参数；
- `maxTokensField: "max_tokens"`：使用 TokenHub 兼容接口支持的输出长度字段；
- `supportsToolChoice: false`：避免发送当前兼容接口不支持的 `tool_choice` 参数；
- `thinkingFormat: "hy3"`：使用 Hy3 的推理内容格式。

推理强度越高，通常回答会更充分，但延迟和 Token 消耗也会增加：

| 值 | 说明 |
| --- | --- |
| `low` | 轻量推理，速度较快，适合简单任务。 |
| `medium` | 平衡模式，适合大多数日常任务。 |
| `high` | 深度推理，适合高难度数学、编程和复杂逻辑任务。 |

## 4. 启动和验证

进入项目目录并启动 Pi：

```shell
cd /path/to/your-project
pi
```

输入 `/model` 打开模型切换器，选择 `TencentTokenHub` 下的 `Hy3`。

进入交互界面后，可以发送以下提示词验证连接：

```text
你好，请用一句话介绍你自己，并说明当前使用的模型。
```

如果能够正常返回结果，说明 Pi 已通过 TokenHub 成功调用 Hy3。

## 5. Demo 展示

完整的端到端 Demo（包括实际调用截图、提示词、项目源码和测试文件）请参见：

- [Hy3 Agent Configs：Pi Demo](https://github.com/luyb177/hy3-agent-configs/tree/main/pi)

该 Demo 使用 Pi + Hy3 创建一个文本文件统计工具，并完成项目文档补充、测试编写、代码审查和运行验证。

## 6. 常见问题

### API Key 无效

确认当前终端会话中已经设置 `HY3_API_KEY`，并检查 `models.json` 中的 `apiKey` 是否为 `"$HY3_API_KEY"`。

### 请求地址错误

确认 `baseUrl` 以 `/v1` 结尾，并检查 API Key 与 TokenHub 服务地域是否一致。

### 推理强度不生效

确认 `reasoning` 已设置为 `true`，且 `thinkingLevelMap` 只将 `low`、`medium` 和 `high` 映射为可发送的推理强度；`minimal`、`xhigh` 和 `max` 应设置为 `null`。

### `messages[0].role` 无效

确认 `compat.supportsDeveloperRole` 已设置为 `false`。如果 Pi 将系统提示词发送为 `developer` 角色，而接口不支持该角色，TokenHub 会返回 `messages[0].role is invalid or missing`。

## 7. 参考链接

- [Pi 官方仓库](https://github.com/earendil-works/pi-mono)
- [腾讯云 TokenHub API Key 管理页面](https://console.cloud.tencent.com/tokenhub/apikey)
