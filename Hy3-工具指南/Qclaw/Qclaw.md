# QClaw 接入 Hy3 指南

## 安装与版本要求

- **QClaw 版本**：桌面客户端最新版（从 [官网](https://qclaw.qq.com) 下载安装）
- **操作系统**：Windows 10+ / macOS 10.15+
- **TokenHub API Key**：需提前在 TokenHub 控制台创建，并确保勾选了 `hy3-preview`

## 配置步骤

### 1. 获取 TokenHub API Key

1. 访问 [TokenHub API Key 管理页面](https://console.cloud.tencent.com/tokenhub/apikey)
2. 点击“创建 API Key”
3. 如果选择“限定范围”，**必须勾选 `hy3-preview`**
4. 创建后复制并妥善保存

### 2. 在 QClaw 中添加自定义模型

1. 打开 QClaw，点击对话框下方的模型选择按钮
2. 选择 **「自定义大模型」** 或 **「自定义配置」**
3. 选择 **「模型 API」** 模式
4. 填写以下配置信息：

| 配置项 | 填写内容 |
|--------|----------|
| 模型厂商 | 腾讯云 / 腾讯混元 |
| 模型名称 | `hy3-preview` |
| 接口地址 | `https://tokenhub.tencentmaas.com/plan/v3` |
| API 协议类型 | 选择「OpenAI 兼容协议」 |
| API Key | 填入第 1 步获取的 TokenHub API Key |

5. 点击保存

## 第一次对话

配置完成后，在 QClaw 对话界面选择刚添加的 `hy3-preview` 模型，发送测试消息：

> 你好，请介绍一下你自己

成功收到回复，说明模型已正常工作。

![第一次对话](screenshots/qclaw_first_chat.png)

## 端到端使用 Demo

### 任务背景

模拟医药行业从业者快速查询药品信息的场景，验证 Hy3 的信息检索与整理能力。

### 任务输入

向 Hy3 发送以下提示词：

> 请帮我整理一份阿莫西林和头孢克肟的对比资料，用表格形式输出，包含：
> - 主要适应症
> - 常见不良反应
> - 服用注意事项

![任务输入](screenshots/qclaw_task_input.png)

### 任务输出

Hy3 生成了阿莫西林和头孢克肟的对比表格，包含适应症、不良反应和服用注意事项。

![任务输出](screenshots/qclaw_task_output.png)

### Demo 结论

Hy3 在 QClaw 中成功完成了药品信息整理任务，验证了其信息检索与结构化输出能力。

## 常见注意事项

| 问题 | 解决方案 |
|------|----------|
| 自定义模型灰色不可选 | 保存配置后，完全退出 QClaw 再重新打开 |
| 接口地址错误 | 确认填写的是 `https://tokenhub.tencentmaas.com/plan/v3`，不是 `/v1` |
| 401 Unauthorized | API Key 无效或未勾选 `hy3-preview` 权限，在 TokenHub 重新生成 |
| 模型名称找不到 | 确认选择的是 `hy3-preview`，不要选 `hy3` |

## 总结

QClaw 接入 Hy3 的完整流程：

1. 在 TokenHub 创建 API Key，确保勾选 `hy3-preview`
2. 在 QClaw 自定义大模型配置中，选择「模型 API」模式
3. 填入接口地址（`/plan/v3`）、API Key 和模型名称（`hy3-preview`）
4. 验证对话，通过真实任务验证 Hy3 能力