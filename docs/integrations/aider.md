# 在 Aider 中使用 Hy3

Aider 是终端内的结对编程工具，适合让 Hy3 直接阅读 Git 仓库、修改文件并生成提交。

## 准备工作

1. 安装 Python 3.10 或更高版本。
2. 安装 Aider：

```bash
python -m pip install aider-chat
```

3. 准备腾讯云 TokenHub API Key。

## 配置

Aider 可通过 OpenAI 兼容接口连接 Hy3：

```bash
export OPENAI_API_KEY="你的 TokenHub API Key"
export OPENAI_API_BASE="https://tokenhub.tencentmaas.com/v1"
aider --model openai/hy3
```

如果当前版本使用 `OPENAI_BASE_URL`，可改为：

```bash
export OPENAI_BASE_URL="https://tokenhub.tencentmaas.com/v1"
aider --model openai/hy3
```

## 第一次对话

在一个 Git 仓库中启动 Aider 后输入：

```text
请阅读 README.md，并告诉我还缺少哪些安装和运行步骤。
```

检查结果：

- Aider 能读取仓库文件。
- Hy3 能返回针对 README 的改进点。

## 任务验证

输入：

```text
请新增一个 scripts/check-config.js，用来检查 TOKENHUB_API_KEY 是否存在，并在 README 中补充使用方式。
```

验收标准：

- Aider 创建了脚本文件。
- README 说明了如何运行检查。
- Git diff 清楚展示修改内容。

## 截图/GIF

- `assets/aider-start.png`：启动命令和模型名，Key 不出镜。
- `assets/aider-first-chat.gif`：分析 README。
- `assets/aider-diff.gif`：生成文件并展示 diff。

## 常见问题

- 如果报 unknown model，尝试使用 `--model openai/hy3` 并确认 Base URL 环境变量名称。
- 如果 401，检查当前终端是否真的加载了 API Key。
- 如果 Aider 自动提交不符合预期，可使用 `--no-auto-commits` 手动检查后再提交。
