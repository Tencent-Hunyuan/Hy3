# 在 Codex CLI 中使用 Hy3

Codex CLI 适合在终端中处理代码阅读、文件修改、测试运行和提交前检查。Hy3 通过 OpenAI 兼容接口接入后，可以直接用于本地仓库协作。

## 准备工作

1. 安装 Node.js LTS。
2. 安装 Codex CLI。
3. 从腾讯云 TokenHub 创建 API Key。

## 配置

将 TokenHub API Key 放到环境变量中：

```bash
export TOKENHUB_API_KEY="你的 TokenHub API Key"
```

在支持自定义 OpenAI 兼容服务的配置中填写：

```text
Base URL: https://tokenhub.tencentmaas.com/v1
Model: hy3
API Key: $TOKENHUB_API_KEY
```

如果本地客户端使用 OpenAI SDK 兼容环境变量，可配置：

```bash
export OPENAI_API_KEY="$TOKENHUB_API_KEY"
export OPENAI_BASE_URL="https://tokenhub.tencentmaas.com/v1"
```

## 第一次对话

进入一个测试项目目录，向 Codex CLI 提问：

```text
请阅读当前项目结构，并告诉我 README 还缺少哪些运行说明。
```

检查结果：

- Codex CLI 能读取当前目录。
- Hy3 能返回项目结构分析。
- 不需要把 API Key 暴露在提示词中。

## 任务验证

输入：

```text
请为这个 Node.js 项目补充一个 /health 接口，并给出最小验证命令。
```

验收标准：

- 模型能定位入口文件。
- 生成或修改代码。
- 给出可执行的验证命令。
- 运行后能得到健康检查返回。

## 截图/GIF

- `assets/codex-config.png`：配置 Base URL 和模型名，Key 需打码。
- `assets/codex-first-chat.gif`：询问项目结构并得到回答。
- `assets/codex-edit.gif`：让 Hy3 修改代码并运行验证。

## 常见问题

- 如果客户端默认只连 OpenAI 官方服务，确认是否支持 `OPENAI_BASE_URL` 或自定义 provider。
- 如果模型请求 401，检查 TokenHub API Key 是否配置到当前 shell。
- 如果模型能回答但不能改文件，检查 Codex CLI 的工作目录和文件权限。
