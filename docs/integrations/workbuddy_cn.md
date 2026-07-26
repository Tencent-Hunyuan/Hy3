<p align="left">
   <a href="workbuddy.md">English</a>&nbsp;｜&nbsp;中文
</p>

# 在 WorkBuddy 中使用 Hy3

WorkBuddy 是腾讯云提供的 AI 工作助手，支持通过自然语言完成信息处理、内容生成和部分工作流任务。

## 接入方式

WorkBuddy 的 Hy3 接入配置和操作流程请参考腾讯云官方文档：

- [大模型服务平台 TokenHub WorkBuddy](https://cloud.tencent.com/document/product/1823/131902)

请按照官方文档完成以下操作：

1. 打开或安装 WorkBuddy；
2. 进入模型或服务配置页面；
3. 选择 Tencent TokenHub，并填写 Hy3 API Key；
4. 选择可用的 Hy3 模型；
5. 发起一次简单对话，确认模型能够正常返回结果。

## 使用建议

接入成功后，可以尝试文本生成、内容整理或其他实际任务，验证 Hy3 在 WorkBuddy 中的调用效果。

请勿在截图、日志或代码仓库中公开真实 API Key。具体的界面、配置项和可用模型可能随 WorkBuddy 版本更新，请以腾讯云官方文档的最新内容为准。

## 首次对话与 Demo

连接完成后，可以发送以下提示词验证 Hy3 是否能够正常返回结果：

```text
你好，请用一句话介绍你自己，并说明当前使用的模型。
```

完整的端到端 Demo（包括实际调用截图、提示词、项目源码和测试文件）请参见：

- [Hy3 Agent Configs：WorkBuddy Demo](https://github.com/luyb177/hy3-agent-configs/tree/main/workbuddy)

该 Demo 使用 WorkBuddy + Hy3 创建一个文本文件统计工具，并完成项目文档补充、测试编写、代码审查和运行验证。
