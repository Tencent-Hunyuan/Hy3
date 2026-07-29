# 在主流 AI 工具中使用 Hy3

本目录从终端用户视角说明如何把腾讯云 TokenHub 提供的 Hy3 API 接入常见 AI
编码工具，并给出一个可公开复现的小作品
[Hy3 MitoScope](./showcase-hy3-mitoscope.md)。

> 文档核对日期：2026-07-29。工具与插件更新较快，版本范围和官方文档链接均写在各指南中。

## 先选工具

| 工具 | 形态 | Hy3 协议 | 适合任务 | 指南 |
|---|---|---|---|---|
| Codex CLI | CLI | Responses API | 非交互代码审查、自动化任务 | [打开](./codex-cli.md) |
| OpenCode | CLI / TUI | Chat Completions | 交互式编码与会话恢复 | [打开](./opencode.md) |
| Aider | CLI | Chat Completions | Git 仓库内结对编辑 | [打开](./aider.md) |
| Cline | VS Code / CLI | Chat Completions | 带审批的文件与终端工具调用 | [打开](./cline.md) |
| Continue | VS Code / CLI | Chat Completions | 对话、编辑与代码库上下文 | [打开](./continue.md) |
| Roo Code（历史） | VS Code | Chat Completions | 已归档版本的迁移参考 | [打开](./roo-code.md) |

六个工具统一使用：

```dotenv
HY3_API_KEY=replace-with-your-tokenhub-key
HY3_BASE_URL=https://tokenhub.tencentmaas.com/v1
HY3_MODEL=hy3
```

新加坡地域把 `HY3_BASE_URL` 改为
`https://tokenhub-intl.tencentmaas.com/v1`。不要在仓库、录屏或截图中出现真实
API Key。

## 五分钟共用检查

1. 完成 [公共准备与端点检查](./prerequisites.md)。
2. 运行 `python docs/integrations/scripts/check_hy3_endpoint.py --protocol both`。
3. 再按所选工具的“第一次对话”和“真实任务”小节操作。

检查脚本只读取环境变量，日志会隐藏凭据。它分别验证 `/v1/models`、
`/v1/chat/completions` 与 `/v1/responses`，便于区分“TokenHub 连接失败”和
“某个工具配置失败”。

## 示例作品

[Hy3 MitoScope](./showcase-hy3-mitoscope.md) 是一个面向显微 TIFF 与科研文献的
轻量 Web 应用：

- Hy3 负责计划、工具调用、证据充分性判断、引用回答、报告和自反思；
- 图像分割、形态指标、预计算寿命图统计、检索排序和引用白名单由本地确定性代码完成；
- 提供合成样本、Guest 模式、一键启动、Docker 和 20 项自动化测试。

项目地址：<https://github.com/blues-kun/hy3-mitoscope>

## 验证状态

本目录区分三类证据，不把离线配置检查写成 Hy3 在线实测：

| 标记 | 含义 |
|---|---|
| `配置已核对` | 字段、协议与命令已按工具官方文档检查 |
| `离线已验证` | 配置文件可解析，文档结构与敏感信息扫描通过 |
| `在线已验证` | 使用真实 Hy3 API 完成任务并保留脱敏截图或 GIF |

真实 Key 验证已覆盖 Chat Completions、Responses，以及 Codex CLI、OpenCode、
Aider、Continue CLI、Cline CLI 五个工具的“读文件 → 最小修改 → 运行测试”闭环。
版本、工具轨迹、失败复盘、日志摘要哈希和脱敏证据图见
[在线验证记录](./LIVE_VALIDATION.md)。

Roo Code 已于 2026-05-15 停止维护并归档，故只保留历史兼容说明，不计入五个在线
验证工具。MitoScope 页面截图来自本地 Guest 演示模式，图注会明确说明其证据边界。

## 维护者检查

```bash
python docs/integrations/scripts/validate_integrations.py
python -m unittest discover -s docs/integrations/tests -v
```

相关官方资料：

- [腾讯云 TokenHub：OpenAI 兼容接口](https://cloud.tencent.com/document/product/1823/130078)
- [腾讯云 TokenHub：模型列表与 Hy3](https://cloud.tencent.com/document/product/1823/130079)
- [腾讯云 TokenHub：Responses API](https://cloud.tencent.com/document/product/1823/131595)
