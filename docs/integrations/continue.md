# Continue 接入 Hy3

**验证基线**：VS Code 扩展 `2.1.0`、Continue CLI `1.5.47`，2026-07-29。
**协议**：OpenAI-compatible Chat Completions。
**状态**：配置已核对、离线已验证；真实 Hy3 截图待 API Key。

## 安装

VS Code：

```bash
code --install-extension Continue.continue
code --list-extensions --show-versions | grep -i continue
```

可选 CLI：

```bash
npm install -g @continuedev/cli
cn --version
```

## 配置

把 [示例配置](./configs/continue-config.yaml) 合并到
`~/.continue/config.yaml`：

```yaml
name: Hy3 TokenHub
version: 0.0.1
schema: v1

models:
  - name: Hy3
    provider: openai
    model: hy3
    apiBase: https://tokenhub.tencentmaas.com/v1
    apiKey: ${{ secrets.HY3_API_KEY }}
    useResponsesApi: false
    roles:
      - chat
      - edit
      - apply
    capabilities:
      - tool_use
```

IDE 扩展通常不能读取启动终端的 shell 环境。把 Key 写入以下任一未跟踪文件：

```dotenv
# <workspace>/.continue/.env 或 ~/.continue/.env
HY3_API_KEY=replace-with-your-tokenhub-key
```

`useResponsesApi: false` 明确让此配置走 Chat Completions。更改 `.env` 后重启 IDE。

## 第一次对话

在 Continue 模型选择器中选 **Hy3**，输入：

```text
只读取 README.md，用两句话概括项目，不修改任何文件。
最后单独一行输出 HY3_CONTINUE_OK。
```

确认模型选择器没有静默回退到其他模型。

## 跑通真实任务

把 `src/stats.py` 和 `tests/test_stats.py` 加入上下文，输入：

```text
先解释这个失败测试对应的行为契约，再给出最小补丁。
不要修改测试，不引入依赖。应用补丁后运行目标测试并报告结果。
```

检查 Edit/Apply 预览后再应用。若使用 CLI：

```bash
cn --config ~/.continue/config.yaml
```

在 TUI 中执行同一任务，并保留测试日志。

## 常见问题

| 现象 | 处理 |
|---|---|
| `HY3_API_KEY` 未解析 | IDE 使用 `.continue/.env` 或 `~/.continue/.env`，然后重启 |
| 模型配置无效 | 检查顶层 `schema: v1`、缩进和 `models` 列表 |
| 请求走 Responses | 保持 `useResponsesApi: false` |
| 401 | `.env` 不加引号；变量名必须与 secrets 引用一致 |
| 404 | `apiBase` 包含 `/v1`，不要写完整 `/chat/completions` |
| 选择 Hy3 后又变回默认模型 | 查看当前 workspace 的配置优先级和模型选择器 |

## 证据采集

截图应包含模型选择器中的 Hy3、一次上下文文件引用、Apply diff 和测试结果。API Key
只通过 Secret 解析，配置截图中不应出现其值。

## 官方资料

- [Continue OpenAI provider](https://docs.continue.dev/customize/model-providers/top-level/openai)
- [Continue 本地 Secrets](https://docs.continue.dev/faqs)
- [Continue config.yaml 参考](https://docs.continue.dev/reference)
