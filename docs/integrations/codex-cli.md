# Codex CLI 接入 Hy3

**验证基线**：Codex CLI `0.142.5`，2026-07-29。
**协议**：OpenAI Responses API。
**状态**：在线已验证；Hy3 完成文件读取、最小修改与测试，`2/2 passed`。

Codex 自定义模型提供方目前通过 `wire_api = "responses"` 工作。TokenHub 已提供 Hy3
的 Responses API，因此不要把这一项改成 `chat`。

## 安装

需要 Node.js 18+：

```bash
npm install -g @openai/codex
codex --version
```

版本过旧时先升级，再检查当前配置字段是否仍受支持。

## 配置

先设置 Key：

```bash
export HY3_API_KEY="replace-with-your-tokenhub-key"
```

把 [示例配置](./configs/codex-config.toml) 合并到
`~/.codex/config.toml`：

```toml
model = "hy3"
model_provider = "tokenhub"

[model_providers.tokenhub]
name = "Tencent TokenHub Hy3"
base_url = "https://tokenhub.tencentmaas.com/v1"
env_key = "HY3_API_KEY"
wire_api = "responses"
```

配置文件只保存环境变量名，不保存 Key。新加坡地域替换 `base_url`。

## 第一次对话

在任意 Git 仓库中运行只读任务：

```bash
codex exec \
  --sandbox read-only \
  --ephemeral \
  "只检查当前仓库根目录，只回复：HY3_CODEX_OK 和文件数量。不要修改文件。"
```

验收：

- 启动日志中的模型是 `hy3`；
- 返回文件数量；
- `git status --short` 没有新增修改；
- TokenHub 后台能看到对应请求。

## 跑通真实任务

建议先审查，再允许写入：

```bash
codex exec \
  --sandbox read-only \
  "审查当前 diff，按严重程度列出缺陷、文件位置和缺失测试，不修改文件。"
```

确认计划后再执行：

```bash
codex exec \
  --sandbox workspace-write \
  "修复 tests/test_stats.py 暴露的问题。只做最小修改，运行相关测试，并总结变更与风险。"
```

这里验证的不只是文本问答，还包括 Hy3 规划、文件读取、补丁生成、shell 工具调用和测试反馈。
首次演示不要启用 `danger-full-access`。

## 常见问题

| 现象 | 处理 |
|---|---|
| `HY3_API_KEY` 未设置 | 在启动 Codex 的同一个 shell 中导出环境变量 |
| 请求发往 OpenAI | 检查顶层 `model_provider = "tokenhub"` |
| 404 | `base_url` 应以 `/v1` 结束；不要手工追加 `/responses` |
| 配置字段被忽略 | 执行 `codex exec --strict-config --help` 检查未知字段 |
| `bubblewrap is unavailable` | Linux 安装 `bubblewrap` 后使用 `read-only` / `workspace-write`；不要在私人仓库直接放宽沙箱 |
| 工具修改范围过大 | 首轮使用 `--sandbox read-only`，明确最小改动和测试范围 |
| 录屏泄露路径 | 使用临时公开仓库，并裁掉 home 目录和 shell 历史 |

## 证据采集

录制一段不超过 20 秒的终端片段，依次展示：

1. `codex --version`；
2. 配置中的 `model = "hy3"`，Key 不入镜；
3. Hy3 读取失败测试并修改实现；
4. 测试通过与 `git diff --stat`。

在真实调用完成前，不应把 `--dry-run` 或其他模型输出当作 Hy3 证据。

![Codex CLI Hy3 在线验证](./assets/live-codex-cli.png)

本机首次 `read-only` 运行因缺少 `bubblewrap` 被本地沙箱拒绝，但 Hy3 API 调用本身
成功。随后仅在一次性公开 fixture 中完成受控复测；完整边界见
[在线验证记录](./LIVE_VALIDATION.md)。

## 官方资料

- [Codex 高级配置](https://developers.openai.com/codex/config-advanced)
- [Codex 配置参考](https://developers.openai.com/codex/config-reference)
- [TokenHub Responses API](https://cloud.tencent.com/document/product/1823/131595)
