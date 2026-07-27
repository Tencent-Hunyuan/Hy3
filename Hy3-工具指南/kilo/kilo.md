# Kilo Code 接入 Hy3 指南

## 安装与版本要求

- **Kilo Code 版本**：VS Code 插件最新版（从 VS Code 扩展市场搜索安装）
- **操作系统**：Windows 10+ / macOS 12+
- **Node.js**：v18.0+（Kilo Code 运行依赖）
- **TokenHub API Key**：需提前在 TokenHub 控制台创建，并确保勾选了 `hy3`

## 配置步骤

### 1. 获取 TokenHub API Key

1. 访问 [TokenHub API Key 管理页面](https://console.cloud.tencent.com/tokenhub/apikey)
2. 点击“创建 API Key”
3. 如果选择“限定范围”，**必须勾选 `hy3`**
4. 创建后复制并妥善保存

### 2. 在 Kilo Code 中添加自定义提供商

1. 打开 VS Code，点击左侧活动栏的 Kilo Code 图标
2. 点击右上角齿轮图标，进入 **「Kilo Settings」**
3. 在左侧选择 **「提供商」** → **「自定义提供商」** 
4. 填写以下配置信息：

| 配置项 | 填写内容 |
|--------|----------|
| 提供商 ID | `tencent` |
| 提供商显示名称 | `腾讯混元 / Hy3` |
| Provider API | `OpenAI Compatible` |
| 基础 URL | `https://tokenhub.tencentmaas.com/v1` |
| API 密钥 | 填入第 1 步获取的 TokenHub API Key |
| 模型 ID | `hy3` |
| 模型显示名称 | `Hy3` |

5. 点击保存，**完全关闭 VS Code 并重新打开**

## 第一次对话

配置完成后，在 Kilo Code 对话界面顶部的模型下拉列表中，选择刚添加的 `腾讯混元 / Hy3` 模型，发送测试消息：

> 你现在使用的是什么模型？

成功收到回复，确认当前使用的模型为 hy3。

![第一次对话](screenshots/kilo_first_chat.png)

## 端到端使用 Demo

### 任务背景

模拟教育行业场景，使用 Hy3 生成一份面向零基础大学生的“AI 工具入门”课程大纲，验证 Hy3 在跨领域内容生成方面的能力。

### 任务输入

向 Hy3 发送以下提示词：

> 请帮我生成一份面向零基础大学生的“AI 工具入门”课程大纲，课时为 2 小时，内容需包含：
> 1. AI 的基本概念
> 2. 常用 AI 工具介绍与实操
> 3. AI 使用的伦理与局限
>
> 格式要求：结构清晰，适合打印。

![任务输入](screenshots/kilo_task_input.png)

### 任务输出

Hy3 生成了完整的课程大纲，包含课程目标、内容结构、实操环节和学习建议。

![任务输出](screenshots/kilo_task_output.png)

### 大纲预览

生成的大纲在文档中格式化展示，结构清晰，包含三级标题和完整内容。

![大纲预览](screenshots/kilo_preview.png)

### Demo 结论

Hy3 在 Kilo Code 中成功完成了跨领域内容生成任务，验证了其在教育行业场景下的内容组织和结构化输出能力。

## 常见注意事项

| 问题 | 解决方案 |
|------|----------|
| 提示 "Not Connected to CLI Backend" | 检查 Node.js 是否已安装（v18.0+），安装后在终端执行 `npm install -g @kilocode/cli` |
| 模型列表找不到配置的提供商 | 保存配置后，完全关闭 VS Code 再重新打开 |
| 对话仍使用默认模型 | 确认对话界面顶部的模型下拉列表已手动切换到 `Hy3` |
| 接口地址错误 | 确认填写的是 `https://tokenhub.tencentmaas.com/v1`，不要多加 `/chat/completions` |
| 401 Unauthorized | API Key 无效或未勾选 `hy3` 权限，在 TokenHub 重新生成 |

## 总结

Kilo Code 接入 Hy3 的完整流程：

1. 在 TokenHub 创建 API Key，确保勾选 `hy3`
2. 在 Kilo Code 设置中添加自定义提供商
3. 选择 `OpenAI Compatible` 作为 Provider API
4. 填入接口地址（`/v1`）、API Key 和模型名称（`hy3`）
5. 在对话界面手动切换到 Hy3 模型
6. 验证对话，通过真实任务验证 Hy3 能力