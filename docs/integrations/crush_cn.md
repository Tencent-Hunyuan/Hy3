<p align="left">
   <a href="crush.md">English</a>&nbsp;｜&nbsp;中文
</p>

# 在 Crush 中使用 Hy3

[Crush](https://github.com/charmbracelet/crush) 是由 Charm 开发的开源终端 AI 编程 Agent，支持多模型切换、LSP 集成、MCP 服务器和代理式编码工作流。本文介绍如何通过 OpenAI 兼容接口在 Crush 中接入 Hy3。

## 1. 安装 Crush

请先安装 [Node.js](https://nodejs.org/zh-cn/download/)，然后执行：

```shell
npm install -g @charmland/crush
```

安装结束后，执行以下命令，若显示版本号则安装成功：
```shell
crush --version
```

如果能够正常输出版本号，说明安装成功。macOS 用户也可以通过 Homebrew 安装：

```shell
brew install charmbracelet/tap/crush
```

## 2. 配置 Hy3

Crush 支持通过 OpenAI 兼容 API 添加自定义供应商。配置前，请先在[腾讯云 TokenHub API Key 管理页面](https://console.cloud.tencent.com/tokenhub/apikey)创建 Hy3 API Key。

配置文件位置：

- Linux / macOS：`~/.config/crush/crush.json`
- Windows：`%USERPROFILE%\.config\crush\crush.json`

在配置文件中添加 Hy3 供应商：

```json
{
  "$schema": "https://charm.land/crush.json",
  "providers": {
    "TencentTokenHub": {
      "type": "openai-compat",
      "base_url": "https://tokenhub.tencentmaas.com/v1",
      "api_key": "$HY3_API_KEY",
      "models": [
        {
          "id": "hy3",
          "name": "Hy3",
          "context_window": 256000,
          "default_max_tokens": 128000,
          "can_reason": true
        }
      ]
    }
  }
}
```

其中 `api_key` 使用 `$HY3_API_KEY` 引用环境变量，不要将真实 API Key 直接写入配置文件。

广州地域使用：

```text
https://tokenhub.tencentmaas.com/v1
```

新加坡地域使用：

```text
https://tokenhub-intl.tencentmaas.com/v1
```

请确保 API Key 与 `base_url` 属于同一地域。

模型限制应与模型广场的最新信息保持一致。当前示例使用 256k 上下文窗口和 128k 最大输出 Token，对应配置中的 `256000` 和 `128000`。

设置环境变量：

### macOS / Linux

```shell
export HY3_API_KEY="<你的 Hy3 API Key>"
```

### Windows PowerShell

```shell
$env:HY3_API_KEY="<你的 Hy3 API Key>"
```

## 3. 运行并选择模型

进入项目目录并启动 Crush：

```shell
cd /path/to/my-project
crush
```

按 `Ctrl+L` 或输入 `/model` 打开模型切换器，选择 `TencentTokenHub` 供应商下的 `Hy3` 模型。

首次进入后，可以发送一条简单消息验证连接：

```text
你好，请用一句话介绍你自己，并说明当前使用的模型。
```

如果能够正常返回结果，说明 Crush 已成功通过 TokenHub 调用 Hy3。

## 4. Demo 展示

完整的端到端 Demo（包括实际调用截图、提示词、项目源码和测试文件）请参见：

- [Hy3 Agent Configs：Crush Demo](https://github.com/luyb177/hy3-agent-configs/tree/main/crush)

该 Demo 使用 Crush + Hy3 创建一个文本文件统计工具，并完成项目文档补充、测试编写、代码审查和运行验证。

## 5. 常见问题

### API Key 无效

检查当前终端会话中是否设置了 `HY3_API_KEY`，并确认 `crush.json` 中使用的是 `$HY3_API_KEY`。不要在截图、日志或代码仓库中公开真实 API Key。

### 请求地址错误

检查 `base_url` 是否以 `/v1` 结尾，并确认广州或新加坡地域与 API Key 一致。
