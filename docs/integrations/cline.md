# Cline 接入 Hy3

**验证基线**：VS Code Marketplace `4.0.12`、Cline CLI `3.0.47`，2026-07-29。
**协议**：OpenAI-compatible Chat Completions。
**状态**：CLI 在线已验证，完整任务 `2/2 passed`；VS Code 配置字段已核对。

## 安装

在 VS Code 扩展商店搜索 **Cline**，确认发布者和扩展标识后安装。也可执行：

```bash
code --install-extension saoudrizwan.claude-dev
code --list-extensions --show-versions | grep -i cline
```

扩展升级后，先确认 `OpenAI Compatible` 配置页仍包含 Base URL、API Key 和 Model ID。

CLI 可独立安装：

```bash
npm install -g cline@3.0.47
cline --version
```

## 配置

打开 Cline 设置，依次填写：

| 字段 | 值 |
|---|---|
| API Provider | `OpenAI Compatible` |
| Base URL | `https://tokenhub.tencentmaas.com/v1` |
| API Key | TokenHub API Key |
| Model ID | `hy3` |

API Key 只填入扩展设置，不写进工作区文件。新加坡地域替换 Base URL。
本文把该凭据统一记作 `HY3_API_KEY`，GUI 中应粘贴它的值，而不是变量名。

CLI 使用同一组字段：

```bash
cline auth \
  --provider openai-compatible \
  --apikey "$HY3_API_KEY" \
  --modelid hy3 \
  --baseurl "${HY3_BASE_URL:-https://tokenhub.tencentmaas.com/v1}"
```

CLI 会把 provider 配置写入 `~/.cline/data/settings/providers.json`。实测文件权限为
`0600`，但其中仍含明文 Key；不得提交、同步或截图。多用户主机优先使用交互式
`cline auth`，避免 Key 在短时间内出现在进程参数中。

## 第一次对话

新建一个空白任务，关闭自动批准，输入：

```text
只读取当前项目的 README.md，不执行命令、不修改文件。
用两句话概括项目，并以 HY3_CLINE_OK 结尾。
```

验收：

- Cline 显示模型 `hy3`；
- 读取文件前出现审批；
- 没有生成 diff；
- TokenHub 端有真实请求记录。

## 跑通真实任务

在可公开的临时仓库中输入：

```text
阅读 src/stats.py 和 tests/test_stats.py。
先运行目标测试，解释失败原因；得到批准后做最小修改并复测。
不要修改测试，也不要安装新依赖。
最后列出证据、改动和风险。
```

首次演示逐项批准文件读取、终端命令和写入。测试通过后在 VS Code Source Control 中
检查 diff，不让 Agent 自动推送远程。

CLI 可在一次性演示仓库中输出 JSONL：

```bash
cline --json --auto-approve true --timeout 180 \
  "执行统一演示任务；只改 src/stats.py，运行目标测试。"
```

自动批准只适合公开、可丢弃的 fixture；真实项目应关闭并逐项审批。

## 常见问题

| 现象 | 处理 |
|---|---|
| Provider 下没有自定义字段 | 确认选择的是 `OpenAI Compatible`，不是 `OpenAI` |
| 401 | 重新粘贴 Key，检查是否包含空格；不要把 `Bearer ` 前缀一并填入 |
| 404 | Base URL 保留一个 `/v1`；Model ID 使用 `hy3` |
| 能聊天但不能用工具 | 更新 Cline；检查流式 tool call 是否被代理截断 |
| 重复请求或费用异常 | 关闭自动批准，缩小上下文，避免让失败命令无限重试 |
| 读取了不应上传的文件 | 用工作区忽略规则排除 `.env`、私有数据与大文件 |
| CLI Key 落盘 | 检查 `providers.json` 为 `0600`，放在用户私有目录且不纳入备份 |

## 证据采集

建议保留三张脱敏截图：

1. OpenAI Compatible 配置页：Base URL 和 `hy3` 可见，Key 完全遮挡；
2. Cline 请求读取文件和运行测试的审批卡；
3. 修改 diff 与测试通过结果。

![Cline CLI Hy3 在线验证](./assets/live-cline-cli.png)

上图验证 CLI 与扩展共享 Agent 核心的文件、编辑和命令链路，不替代 VS Code 面板截图。

## 官方资料

- [Cline：OpenAI Compatible 配置](https://docs.cline.bot/provider-config/openai-compatible)
- [Cline CLI 概览](https://docs.cline.bot/usage/cli-overview)
- [TokenHub OpenAI 兼容接口](https://cloud.tencent.com/document/product/1823/130078)
