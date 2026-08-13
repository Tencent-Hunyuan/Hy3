# Continue 接入 Hy3

## 工具简介

[Continue](https://github.com/continuedev/continue) 是 VS Code / JetBrains 中的开源 AI 编码助手，通过 `config.json` 配置模型。它支持 `openai` / `openai-compatible` 提供方，可直接接 Hy3。

## 适用场景

- 在编辑器侧边栏用 Hy3 做代码补全、解释、重构
- 偏好「配置文件驱动」、可版本化管理模型接入

## 安装与版本要求

- VS Code 或 JetBrains（IntelliJ / PyCharm 等），在扩展市场搜索 **Continue** 安装
- 较新版本的 Continue 已把第三方端点拆为 `openai-compatible` provider，建议更新到最新版
- Hy3 端点（推荐 腾讯云 TokenHub：`https://tokenhub.tencentmaas.com/v1`，Model `hy3`，以及 API Key）

## 配置步骤

### 1. 打开配置文件

命令面板（Ctrl/Cmd+Shift+P）→ 运行 **Continue: Open config**（`~/.continue/config.json`）。

### 2. 添加 Hy3 模型

在 `models` 数组中加入（provider 用 `openai` 并指定 `apiBase`，或较新版本用 `openai-compatible`）：

```json
{
  "title": "Hy3 (腾讯云 TokenHub)",
  "provider": "openai",
  "model": "hy3",
  "apiBase": "https://tokenhub.tencentmaas.com/v1",
  "apiKey": "YOUR_KEY"
}
```

> 若你的 Continue 版本把第三方端点拆为 `openai-compatible`，可把 `provider` 改为 `"openai-compatible"`，其余字段不变。

### 3. 验证

保存配置并重启 Continue，侧边栏模型选择 `Hy3 (腾讯云 TokenHub)`，选中代码问「解释这段逻辑」。

## 配置参数表

| 字段 | 值 |
| --- | --- |
| provider | `openai` 或 `openai-compatible` |
| apiBase | `https://tokenhub.tencentmaas.com/v1` |
| apiKey | 你的 Hy3 Key |
| model | `hy3` |

## 对话示例（示意）

```
你（选中一段代码）：这段代码的时间复杂度是多少？
Hy3（Continue）：这段代码为 O(n log n)，因为……
```

## 配置示意图

![Continue 配置示意](./assets/continue.png)

## 常见注意事项

- **provider 版本差异**：老版本用 `"provider": "openai"` + `apiBase`；新版本推荐 `"openai-compatible"`。填错 provider 会连不上。
- **Model 名大小写**：腾讯云 TokenHub 是 `hy3`，Novita 是 `tencent/hy3`。
- **apiBase 不带末尾斜杠**：`https://tokenhub.tencentmaas.com/v1`。
- **config.json 可版本化**：Continue 的 `config.json` 可提交到仓库做团队共享，但其中 `apiKey` 明文，提交前务必替换为环境变量占位。
- **多模型共存**：可同时列多个 provider，在侧边栏按需切换 Hy3 与其他模型。
