# Cline 接入 Hy3 指南

## 安装与版本要求

- **Cline 版本**：VS Code 插件最新版（从 VS Code 扩展市场搜索安装）
- **操作系统**：Windows 10+ / macOS 12+
- **Git（可选）**：如需使用 Cline 的 Checkpoints（检查点/版本回退）功能，需安装 Git（[git-scm.com](https://git-scm.com)），否则可跳过
- **TokenHub API Key**：需提前在 TokenHub 控制台创建，并确保勾选了 `hy3`

## 配置步骤

### 1. 获取 TokenHub API Key

1. 访问 [TokenHub API Key 管理页面](https://console.cloud.tencent.com/tokenhub/apikey)
2. 点击“创建 API Key”
3. 如果选择“限定范围”，**必须勾选 `hy3`**
4. 创建后复制并妥善保存

### 2. 在 Cline 中配置 Hy3 模型

1. 打开 VS Code，点击左侧活动栏的 Cline 图标
2. 在欢迎页面选择 **「Bring my own API key」**
3. 填写以下配置信息：

| 配置项 | 填写内容 |
|--------|----------|
| API Provider | 选择 **`OpenAI Compatible`** |
| Base URL | `https://tokenhub.tencentmaas.com/v1` |
| API Key | 填入第 1 步获取的 TokenHub API Key |
| Model ID | `hy3` |

4. 点击 **「Continue」** 完成配置

### 3. （可选）关于 Git 与 Checkpoints

如果 Cline 提示 "Git must be installed to use checkpoints"，有两种处理方式：
- **忽略此提示**：不影响使用 Hy3 对话和代码生成功能
- **安装 Git**（如需使用检查点功能）：访问 [git-scm.com](https://git-scm.com) 下载安装，重启 VS Code 即可

## 第一次对话

配置完成后，在 Cline 对话框中发送测试消息：

> 你是谁，使用的是什么模型？

成功收到回复，确认当前使用的模型为混元（Hunyuan）大模型。

![第一次对话](screenshots/cline_first_chat.png)

## 端到端使用 Demo

### 任务背景

模拟互联网产品经理的工作场景，使用 Hy3 生成一份面向 Z 世代（18-25岁）的碎片化学习 APP 用户画像分析报告，验证 Hy3 在用户研究与结构化内容生成方面的能力。

### 任务输入

向 Hy3 发送以下提示词：

> 我是一名互联网产品经理，正在做一款面向 Z 世代（18-25岁）的碎片化学习 APP 的早期调研。请帮我生成一份用户画像分析报告，包含以下内容：
> 1. 典型用户的基本信息（年龄、职业、使用场景）
> 2. 核心痛点（为什么不愿意用现有的学习 APP）
> 3. 期望的功能（至少 3 个）
> 4. 一份简单的用户画像卡片（Persona Card）
>
> 格式要求：结构清晰，适合产品团队内部讨论使用。

![任务输入](screenshots/cline_task.png)

### 任务输出

Hy3 生成了完整的《Z世代碎片化学习APP用户画像分析报告》，包含用户基本信息、核心痛点分析、期望功能清单和 Persona Card。

![任务输出](screenshots/cline_report.png)

### Demo 结论

Hy3 在 Cline 中成功完成了用户调研报告生成任务，验证了其在互联网产品调研场景下的结构化内容生成能力。

## 常见注意事项

| 问题 | 解决方案 |
|------|----------|
| Git 未安装提示 | 无需处理，不影响核心功能；如需 Checkpoints 功能可安装 Git |
| 对话仍使用默认模型 | 确认 Cline 配置中 Model ID 已填写 `hy3`，重启 VS Code |
| 401 Unauthorized | API Key 无效或未勾选 `hy3` 权限，在 TokenHub 重新生成 |
| 提示需要输入价格 | 输入价格和输出价格都填 `0`，不影响实际调用 |

## 总结

Cline 接入 Hy3 的完整流程：

1. 在 TokenHub 创建 API Key，确保勾选 `hy3`
2. 在 Cline 中选择 "Bring my own API key"
3. 选择 `OpenAI Compatible` 作为 API Provider
4. 填入 Base URL（`/v1`）、API Key 和模型名称（`hy3`）
5. 验证对话，通过真实任务验证 Hy3 能力