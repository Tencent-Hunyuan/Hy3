# 在 OpenRouter 中使用 Hy3

OpenRouter 适合快速试用 Hy3，也适合连接已经支持 OpenRouter 的第三方客户端。

## 准备工作

1. 注册并登录 OpenRouter。
2. 在 OpenRouter 控制台创建 API Key。
3. 确认模型列表中可搜索到 `tencent/hy3`。

## 配置

常用配置如下：

```text
Base URL: https://openrouter.ai/api/v1
Model: tencent/hy3
Authorization: Bearer <OPENROUTER_API_KEY>
```

如果客户端支持额外请求头，可补充站点信息：

```text
HTTP-Referer: https://your-site.example
X-Title: Hy3 Integration Demo
```

## 第一次对话

在 Playground 或任意兼容 OpenAI Chat Completions 的客户端中输入：

```text
请用三句话介绍 Hy3 适合做哪些开发者任务。
```

如果模型正常返回中文说明，代表基础调用已成功。

## 任务验证

输入：

```text
你是项目助理。请把“完成 Hy3 工具接入文档和一个 demo 应用”拆成 5 个里程碑，每个里程碑给出交付物、风险和验收标准。
```

检查结果：

- 返回结果能按里程碑组织。
- 内容包含交付物、风险、验收标准。
- 可以继续追问并让模型改写成 Markdown 表格。

## 截图/GIF

- `assets/openrouter-config.png`：模型选择为 `tencent/hy3` 的配置界面。
- `assets/openrouter-first-chat.gif`：首次对话成功返回。
- `assets/openrouter-task.gif`：真实任务输出里程碑表格。

## 常见问题

- 如果提示模型不存在，先确认模型名是否为 `tencent/hy3`。
- 如果请求失败，检查 API Key 是否可用、账户余额是否充足。
- 如果输出为空，降低并发或重试，排除网络和限流问题。
