# Aider 接入 Hy3

**验证基线**：Aider `0.86.2`，Python 3.10+，2026-07-29。
**协议**：OpenAI-compatible Chat Completions。
**状态**：在线已验证；固定 `diff` 编辑格式后完整任务 `2/2 passed`。

## 安装

官方推荐独立安装，避免污染项目依赖：

```bash
python -m pip install --upgrade aider-install
aider-install
aider --version
```

也可用隔离虚拟环境：

```bash
python -m venv ~/.venvs/aider
~/.venvs/aider/bin/pip install "aider-chat==0.86.2"
```

## 配置

Aider 通过 LiteLLM 的 `openai/<model>` 路径连接任意 OpenAI-compatible API：

```bash
export OPENAI_API_KEY="$HY3_API_KEY"
export OPENAI_API_BASE="${HY3_BASE_URL:-https://tokenhub.tencentmaas.com/v1}"
```

项目根目录可使用 [示例配置](./configs/aider.conf.yml)：

```yaml
model: openai/hy3
edit-format: diff
stream: true
auto-commits: false
attribute-author: false
attribute-committer: false
```

Hy3 尚不在 Aider 内置模型元数据中，因此显式固定 `diff`，避免默认 `whole` 格式把
解释性 Markdown 误解析为文件名。示例关闭自动提交，便于逐项核对 diff。不要把
`OPENAI_API_KEY` 写入 YAML。

## 第一次对话

```bash
aider --model openai/hy3 --no-auto-commits
```

进入后输入：

```text
只读取 README.md，概括项目目标并回复 HY3_AIDER_OK，不修改文件。
```

若只需问答，可用 `/ask` 模式；准备修改时切回 `/code`。

## 跑通真实任务

先显式加入相关文件，缩小上下文：

```text
/add src/stats.py tests/test_stats.py
/run pytest -q tests/test_stats.py
解释失败原因，做最小修复，不要改测试；完成后重新运行同一个测试。
```

检查 Aider 展示的 diff 后，再决定是否保留。示例禁用自动提交，因此最终由用户自己提交。

## 常见问题

| 现象 | 处理 |
|---|---|
| `Unknown model` 警告 | 确认仍使用 `openai/hy3`；这是本地模型元数据提示，不等于 API 不可用 |
| 生成解释文字同名的异常文件 | 配置 `edit-format: diff`；清理后在全新分支复测 |
| 请求发往默认 OpenAI | `OPENAI_API_BASE` 是否在启动 Aider 的同一 shell 中 |
| 401 | Aider 读取的是 `OPENAI_API_KEY`，需从 `HY3_API_KEY` 映射 |
| 404 | Base URL 保留 `/v1`，模型写 `openai/hy3`，而不是把 URL 写进模型名 |
| 修改太多文件 | 使用 `/add` 限定上下文，关闭自动提交，先 `/ask` 再 `/code` |
| Git 身份被改写 | 保持 attribution 选项为 `false`，按项目贡献规范自行提交 |

## 证据采集

演示中保留 `/run pytest` 的失败与修复后成功两段，能更清楚地展示 Hy3 使用代码、编辑和
命令结果完成闭环。录屏前清空包含 Key 的 shell 历史。

![Aider Hy3 在线验证](./assets/live-aider.png)

首次 `whole` 格式失败与 `diff` 格式复测均如实记录在
[在线验证记录](./LIVE_VALIDATION.md)。

## 官方资料

- [Aider：OpenAI-compatible APIs](https://aider.chat/docs/llms/openai-compat.html)
- [Aider 配置选项](https://aider.chat/docs/config/options.html)
- [Aider API Key 管理](https://aider.chat/docs/config/api-keys.html)
