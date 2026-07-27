# WorkBuddy 接入 Hy3 指南

## 安装与版本要求

- **WorkBuddy 版本**：桌面客户端最新版（从 [官网](https://www.codebuddy.cn/work/) 下载安装）
- **操作系统**：Windows 10+ / macOS 12+
- **TokenHub API Key**：需提前在 TokenHub 控制台创建，并确保勾选了 `hy3`

## 配置步骤

### 1. 获取 TokenHub API Key

1. 访问 [TokenHub API Key 管理页面](https://console.cloud.tencent.com/tokenhub/apikey)
2. 点击“创建 API Key”
3. 如果选择“限定范围”，**必须勾选 `hy3`**
4. 创建后复制并妥善保存

### 2. 在 WorkBuddy 中添加自定义模型

1. 打开 WorkBuddy，点击左下角账户头像 → **「设置」**
2. 在左侧导航栏选择 **「模型」**
3. 在「自定义模型」区域，点击 **「添加模型」**

填写以下配置信息：

| 配置项 | 填写内容 |
|--------|----------|
| 提供商 | 自定义 / Custom |
| 接口地址 | `https://tokenhub.tencentmaas.com/v1` |
| API Key | 填入第 1 步获取的 TokenHub API Key |
| 模型名称 | `hy3` |
| 输入 | 256K |
| 输出 | 64K |

4. 点击保存，模型即添加完成

## 第一次对话

在 WorkBuddy 对话界面选择 `hy3` 模型，发送测试消息：

> 你好，请介绍一下你自己

成功收到回复，说明模型已正常工作。

## 端到端使用 Demo

### 任务背景

模拟内容创作者，使用 Hy3 生成一份《AI漫剧小白资料包》的小红书推广文案，验证 Hy3 的内容创作能力。

### 任务输入

向 Hy3 发送以下提示词：

> 帮我生成一份小红书推广文案，推广一份名为《AI漫剧小白资料包》的虚拟资料。
>
> 目标人群：对 AI 漫剧感兴趣但零基础的小白，想通过 AI 工具快速制作短剧/漫画。
>
> 请按以下要求生成：
> 1. 标题：3 个备选，要吸睛，带 emoji
> 2. 正文：200-300 字，包含痛点引入、资料包价值、紧迫感引导
> 3. 评论区引导：设计 3 条引导话术

![任务输入](screenshots/workbuddy_renwu.png)

### 任务输出

Hy3 生成了完整的小红书推广文案，包含标题备选、正文内容和评论区引导话术。

![任务交付](screenshots/workbuddy_jiaofu.png)

### Demo 结论

Hy3 在 WorkBuddy 中成功完成了内容生成任务，验证了其跨领域内容创作能力。

## 常见注意事项

| 问题 | 解决方案 |
|------|----------|
| 模型列表找不到 `hy3` | 保存配置后，在对话界面手动切换模型即可 |
| 接口地址错误 | 确认填写的是 `https://tokenhub.tencentmaas.com/v1`，不要加 `/chat/completions` |
| 401 Unauthorized | API Key 无效或未勾选 `hy3` 权限，重新生成 Key |

## 总结

WorkBuddy 接入 Hy3 的完整流程：

1. 在 TokenHub 创建 API Key
2. 在 WorkBuddy 设置中添加自定义模型
3. 填入接口地址（`/v1`）、API Key 和模型名称（`hy3`）
4. 验证对话，通过真实任务验证 Hy3 能力