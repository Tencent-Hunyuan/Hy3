# OpenCode 接入 Hy3

**验证基线**：OpenCode 1 `1.18.9`；OpenCode 2 beta 文档核对于 2026-07-29。
**协议**：OpenAI-compatible Chat Completions。
**状态**：V1 在线已验证，V2 beta 配置离线已验证；V1 完整任务 `2/2 passed`。

OpenCode 2 仍处于 beta，命令和配置格式与稳定版不同。本文以稳定版 OpenCode 1 为主，
同时给出 V2 配置，避免把两套字段混用。

## 安装稳定版

需要 Node.js 18+：

```bash
npm install -g opencode-ai@1.18.9
opencode --version
```

也可使用 OpenCode 官方安装方式，但演示时应记录实际版本。

## 配置 OpenCode 1

```bash
export HY3_API_KEY="replace-with-your-tokenhub-key"
export HY3_BASE_URL="https://tokenhub.tencentmaas.com/v1"
```

把 [V1 示例](./configs/opencode-v1.json) 保存为项目根目录
`opencode.json`。关键字段为：

```json
{
  "model": "tokenhub/hy3",
  "provider": {
    "tokenhub": {
      "npm": "@ai-sdk/openai-compatible",
      "options": {
        "baseURL": "{env:HY3_BASE_URL}",
        "apiKey": "{env:HY3_API_KEY}"
      },
      "models": {
        "hy3": {
          "name": "Hy3"
        }
      }
    }
  }
}
```

`provider` 是单数，运行包字段是 `npm`。这两个字段只适用于 V1。

## 第一次对话

交互方式：

```bash
opencode
```

进入后执行 `/models`，选择 `tokenhub/hy3`，再输入：

```text
只回复 HY3_OPENCODE_OK，然后说明当前仓库的主要语言。
```

非交互方式：

```bash
opencode run --model tokenhub/hy3 \
  "只读取 README，概括项目目标，不修改文件。"
```

## 跑通真实任务

在临时仓库中输入：

```text
阅读 src/stats.py 和 tests/test_stats.py。
先运行相关测试定位问题，再做最小修改。
测试通过后列出修改文件、命令和剩余风险。
```

逐项审批首次出现的 shell 与写文件操作。完成后检查：

```bash
git diff --check
git diff --stat
```

## OpenCode 2 beta

V2 与 V1 可并存，安装与命令为：

```bash
npm install -g @opencode-ai/cli@next
opencode2 --version
```

使用 [V2 示例](./configs/opencode-v2.json)。V2 的关键变化：

| V1 | V2 beta |
|---|---|
| `provider` | `providers` |
| `npm` | `package` |
| `options.baseURL` | `settings.baseURL` |
| `opencode` | `opencode2` |

V2 配置使用原生 OpenAI-compatible provider package，并通过 `env` 声明
`HY3_API_KEY`。beta 可能发生破坏性变更，参赛录屏建议固定版本。

## 常见问题

| 现象 | 处理 |
|---|---|
| schema 提示 `provider` 未知 | 正在用 V2 schema，却粘贴了 V1 配置 |
| schema 提示 `providers` 未知 | 正在用 V1，却粘贴了 V2 配置 |
| 模型选择器没有 Hy3 | Provider ID、模型 ID 与 `tokenhub/hy3` 是否一致 |
| 401 | 确认 OpenCode 进程能读取 `HY3_API_KEY` |
| 404 | V1 用 `options.baseURL`；V2 用 `settings.baseURL`，且保留 `/v1` |
| 工具调用中断 | 检查中间网关是否完整转发流式 tool call |
| 意外共享会话 | V1 设置 `share: "disabled"`；不要主动执行分享命令 |

## 证据采集

截图应包含版本、`tokenhub/hy3`、一次真实文件工具调用和测试通过结果。配置截图只展示
环境变量引用，不能展示真实 Key。V1 和 V2 的截图需注明版本，避免读者照抄错配置。

![OpenCode Hy3 在线验证](./assets/live-opencode.png)

## 官方资料

- [OpenCode 1 Providers](https://opencode.ai/docs/providers/)
- [OpenCode 1 CLI](https://opencode.ai/docs/cli/)
- [OpenCode 2 beta 入门](https://opencode.ai/v2/docs)
- [OpenCode 2 Providers](https://opencode.ai/v2/docs/providers)
