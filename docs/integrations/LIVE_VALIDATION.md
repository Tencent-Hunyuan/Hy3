# Hy3 在线验证记录

验证日期：2026-07-29。所有请求均使用 TokenHub 中国地域的 `hy3`；API Key 仅从
进程环境或工具 Secret 读取，未写入本仓库。

## 端点

共用检查器实际列出 69 个模型，并分别得到：

```text
chat=ok (HY3_CHAT_OK)
responses=ok (HY3_RESPONSES_OK)
```

这一步先证明两个协议端点可用，再区分工具自身配置问题。

## 统一任务结果

五个仍在维护且可从命令行复现的工具，都在
[统一演示仓库](./demo/README.md)上执行了同一任务。原始日志不提交，因为其中含本机临时
路径；[结构化证据](./evidence/2026-07-29.json)保留其 SHA-256、版本、工具调用、耗时、
唯一修改文件、独立复测结果和凭据扫描结果。

| 工具 | 版本 | 工具链 | 耗时 | 结果 | 证据图 |
|---|---:|---|---:|---|---|
| Codex CLI | 0.142.5 | read → shell edit → test | 27.03s | 2/2 passed | [PNG](./assets/live-codex-cli.png) |
| OpenCode | 1.18.9 | read ×2 → edit → bash | 20.77s | 2/2 passed | [PNG](./assets/live-opencode.png) |
| Aider | 0.86.2 | read → diff edit → auto-test | 12.29s | 2/2 passed | [PNG](./assets/live-aider.png) |
| Continue CLI | 1.5.47 | Read ×2 → Edit → Bash | 15.24s | 2/2 passed | [PNG](./assets/live-continue-cli.png) |
| Cline CLI | 3.0.47 | read_files → editor → run_commands | 21.56s | 2/2 passed | [PNG](./assets/live-cline-cli.png) |

证据图是由上述真实运行记录生成的脱敏终端摘要，不是伪造的产品 UI 截图。图中只保留
公开 fixture 路径、模型、工具轨迹、diff 和测试结果。

## 失败与修复

1. Codex `read-only` 首次调用已到达 Hy3，但主机缺少 `bubblewrap`，本地读取命令被
   沙箱拒绝。仅在一次性公开 fixture 中改用 `danger-full-access`，并核对运行前后 Git
   范围；日常项目仍推荐安装 `bubblewrap` 后使用 `workspace-write`。
2. Aider 把未知模型默认映射为 `whole` 编辑格式，首次将 Hy3 的解释性 Markdown
   误解析成文件名。配置固定 `edit-format: diff` 后，在全新仓库复测通过且无多余文件。
3. Cline CLI 会把 OpenAI-compatible 凭据写入权限为 `0600` 的
   `providers.json`。该权限能降低同机泄露风险，但文件仍含明文 Key，必须位于用户私有
   数据目录且不得备份到仓库。
4. Roo Code 扩展已于 2026-05-15 停止维护并归档，因此保留历史接入说明，但不计入五个
   在线验证工具，也不把字段核对写成在线成功。

## 证据边界

- `2/2 passed` 是统一最小 fixture 的工具闭环验证，不代表复杂仓库基准；
- 耗时是单次端到端诊断值，不是 SLA 或性能排名；
- Continue 的在线证据来自与扩展共用配置的 CLI；Cline 同时验证了共享 Agent 核心的 CLI，
  不能替代两款 VS Code 面板的界面截图；
- MitoScope Guest 截图只证明前端和本地确定性分析可运行，其 Hy3 双流程另行验收。
