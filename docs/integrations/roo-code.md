# Roo Code 接入 Hy3

**验证基线**：VS Code Marketplace `3.54.0`，官方页面更新于 2026-05-15。
**协议**：OpenAI-compatible Chat Completions + 原生 tool calling。
**状态**：历史配置路径已核对；未计入在线验证工具。

> Roo Code 扩展已于 2026-05-15 停止维护，官方仓库现为只读归档。新项目优先使用仍在
> 维护的 Cline、Continue 或 OpenCode；本页仅帮助已有 Roo Code 安装迁移和复现旧配置。

## 安装

仅需复现历史环境时，在 VS Code 扩展商店搜索 **Roo Code**，或执行：

```bash
code --install-extension RooVeterinaryInc.roo-cline
code --list-extensions --show-versions | grep -i roo
```

## 配置

打开 Roo Code 的 **Settings -> Providers**，新建名为 `Hy3 TokenHub` 的配置：

| 字段 | 值 |
|---|---|
| API Provider | `OpenAI Compatible` |
| Base URL | `https://tokenhub.tencentmaas.com/v1` |
| API Key | TokenHub API Key |
| Model | `hy3` |
| Context Window | `262144` |
| Image Support | 关闭 |

Hy3 的 API Key 保存在 VS Code Secret Storage，不写入仓库。Roo Code 只使用原生
OpenAI tools 协议，没有 XML 工具调用回退，因此端点和代理必须完整支持流式 tool call。
本文把该凭据统一记作 `HY3_API_KEY`，GUI 中应粘贴它的值，而不是变量名。

## 第一次对话

选择 `Hy3 TokenHub` profile 和 Ask 模式，输入：

```text
只读取 README.md，说明项目用途，不执行 shell、不修改文件。
最后输出 HY3_ROO_OK。
```

确认任务始终使用同一个 profile。Roo Code 会按任务保留其起始 profile，恢复历史任务时也应
检查显示的模型。

## 跑通真实任务

切换到 Code 模式，保持自动批准关闭：

```text
阅读 src/stats.py 和 tests/test_stats.py。
先运行失败测试并定位根因，得到确认后做最小修复，再运行同一测试。
不要改测试、不要新增依赖、不要执行 git push。
```

对读取、编辑和 shell 分别审批。完成后用 Checkpoint 或 Git diff 回看改动。

## 常见问题

| 现象 | 处理 |
|---|---|
| 没有 `OpenAI Compatible` | 升级 Roo Code 并确认打开 Providers 页面 |
| 401 | Key 字段只填原始 Key，不加 `Bearer ` |
| 404 | Base URL 以 `/v1` 结尾，Model 是 `hy3` |
| 普通回答成功、工具始终失败 | Roo 依赖原生 tool calling；检查代理的 SSE 与 tool call 转发 |
| 恢复任务后模型不符 | 查看任务绑定的配置 profile，不只看全局默认项 |
| Agent 执行危险命令 | 关闭自动批准，按命令类别设置权限，演示仓库使用最小权限 |

## 证据采集

建议录制 profile 选择、工具审批、diff 和测试结果。配置页可显示 Base URL、模型与 Secret
Storage 状态，但必须完整遮挡 Key。

本项目未把字段核对当成真实 Hy3 成功证据。Roo CLI 的 OpenAI-compatible 支持在归档前
没有形成稳定发布版，因此也没有用 CLI 结果替代扩展验证。

## 官方资料

- [Roo Code：OpenAI Compatible](https://docs.roocode.com/providers/openai-compatible)
- [Roo Code：API Configuration Profiles](https://docs.roocode.com/features/api-configuration-profiles)
- [Roo Code 归档仓库](https://github.com/RooCodeInc/Roo-Code)
- [TokenHub OpenAI 兼容接口](https://cloud.tencent.com/document/product/1823/130078)
