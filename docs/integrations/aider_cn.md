<p align="left">
   <a href="aider.md">English</a>&nbsp;｜&nbsp;中文
</p>

# 在 Aider 中使用 Hy3

> Aider 是一个运行在终端中的 AI 编程工具。本文介绍如何通过 OpenAI-compatible API 在 Aider 中接入 Hy3。

## 1. 安装 Aider

按照 [Aider 官方 OpenAI-compatible 接入说明](https://aider.chat/docs/llms/openai-compat.html)安装：

```shell
python -m pip install aider-install
aider-install
```

安装完成后，可以执行以下命令确认 Aider 是否可用：

```shell
aider --version
```

## 2. 配置 TokenHub

Aider 使用 OpenAI-compatible 环境变量配置自定义 API。广州地域配置如下：

### macOS / Linux

```shell
export OPENAI_API_BASE="https://tokenhub.tencentmaas.com/v1"
export OPENAI_API_KEY="<你的腾讯云 TokenHub API Key>"
```

### Windows PowerShell

```powershell
$env:OPENAI_API_BASE = "https://tokenhub.tencentmaas.com/v1"
$env:OPENAI_API_KEY = "<你的腾讯云 TokenHub API Key>"
```

如果使用新加坡地域，将 `OPENAI_API_BASE` 改为：

```text
https://tokenhub-intl.tencentmaas.com/v1
```

请确保 API Key 与 API 地址属于同一地域。API Key 可前往[腾讯云 TokenHub API Key 管理页面](https://console.cloud.tencent.com/tokenhub/apikey)创建。

> `OPENAI_API_BASE` 必须以 `/v1` 结尾。不要将真实 API Key 写入项目文件、截图或提交到代码仓库。

## 3. 启动并选择 Hy3

进入项目目录后执行：

```shell
cd /path/to/your-project
aider --model openai/hy3
```

这里的 `openai/` 是 Aider 对 OpenAI-compatible API 的模型前缀，实际请求会发送到 TokenHub 的 Hy3 模型，不代表使用 OpenAI 官方模型。

进入 Aider 后，可以先发送以下提示词验证连接：

```text
你好，请用一句话介绍你自己，并说明当前使用的模型。
```

如果能够正常返回结果，说明 Aider 已通过 TokenHub 成功调用 Hy3。

## 4. 模型限制和未知模型提示

Hy3 当前模型广场显示的限制为：上下文窗口 256k、最大输出 128k。Aider 可能因为 `openai/hy3` 不在内置模型目录中，显示类似以下提示：

```text
Model hy3: Unknown context window size and costs, using sane defaults.
```

这表示 Aider 无法从内置目录读取该模型的上下文和价格信息，不等于接口调用失败。只要首次对话能够正常返回结果，就说明接入成功。

如需为自定义模型补充上下文窗口、价格等元数据，可参考 [Aider 高级模型设置](https://aider.chat/docs/config/adv-model-settings.html)。

## 5. Demo 展示

完整的端到端 Demo（包括实际调用截图、提示词和项目文件）请参见：

- [Hy3 Agent Configs：Aider Demo](https://github.com/luyb177/hy3-agent-configs/tree/main/aider)

该 Demo 使用 Aider + Hy3 创建一个文本文件统计工具，并完成项目文档补充、测试编写、代码审查和运行验证。

## 6. 常见问题

### API Key 无效

确认当前终端会话中已经设置 `OPENAI_API_KEY`，并检查 API Key 是否完整、未过期，且与所选 TokenHub 地域一致。

### 请求地址错误

确认使用的是 OpenAI-compatible 接口，并且 `OPENAI_API_BASE` 以 `/v1` 结尾。广州和新加坡地域地址不能混用。

### 模型名称错误

启动参数必须使用：

```shell
aider --model openai/hy3
```

不要直接写成 `aider --model hy3`，因为 Aider 需要通过 `openai/` 前缀识别这是一个 OpenAI-compatible 模型。

## 7. 参考链接

- [Aider OpenAI-compatible API 文档](https://aider.chat/docs/llms/openai-compat.html)
- [Aider 其他模型接入说明](https://aider.chat/docs/llms/other.html)
- [Aider 高级模型设置](https://aider.chat/docs/config/adv-model-settings.html)
- [腾讯云 TokenHub API Key 管理页面](https://console.cloud.tencent.com/tokenhub/apikey)
