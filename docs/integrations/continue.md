# Continue 接入 Hy3

## 工具简介

[Continue](https://github.com/continuedev/continue) 是 VS Code / JetBrains 中的开源 AI 编码助手，通过 `config.json` 配置模型。它支持 `openai` / `openai-compatible` 提供方，可直接接 Hy3。

## 适用场景

- 在编辑器侧边栏用 Hy3 做代码补全、解释、重构
- 偏好「配置文件驱动」、可版本化管理模型接入

## 前置条件

- VS Code / JetBrains + 已安装的 Continue 插件
- Hy3 端点（推荐 SiliconFlow：`https://api.siliconflow.com/v1`，Model `tencent/Hy3`，以及 API Key）

## 配置步骤

### 1. 打开配置文件

命令面板（Ctrl/Cmd+Shift+P）→ 运行 **Continue: Open config**（`~/.continue/config.json`）。

### 2. 添加 Hy3 模型

在 `models` 数组中加入（provider 用 `openai` 并指定 `apiBase`，或较新版本用 `openai-compatible`）：

```json
{
  "title": "Hy3 (SiliconFlow)",
  "provider": "openai",
  "model": "tencent/Hy3",
  "apiBase": "https://api.siliconflow.com/v1",
  "apiKey": "YOUR_KEY"
}
```

> 若你的 Continue 版本把第三方端点拆为 `openai-compatible`，可把 `provider` 改为 `"openai-compatible"`，其余字段不变。

### 3. 验证

保存配置并重启 Continue，侧边栏模型选择 `Hy3 (SiliconFlow)`，选中代码问「解释这段逻辑」。

## 配置参数表

| 字段 | 值 |
| --- | --- |
| provider | `openai` 或 `openai-compatible` |
| apiBase | `https://api.siliconflow.com/v1` |
| apiKey | 你的 Hy3 Key |
| model | `tencent/Hy3` |

## 验证对话

```
你（选中一段代码）：这段代码的时间复杂度是多少？
Hy3（Continue）：这段代码为 O(n log n)，因为……
```

## 配置示意图

![Continue 配置示意](./assets/continue.svg)

## 提示

- Continue 的 `config.json` 可提交到仓库做团队共享，方便统一接入 Hy3。
- 多模型环境可同时列多个 provider，按需切换。
