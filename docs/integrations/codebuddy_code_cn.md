<p align="left">
   <a href="codebuddy_code.md">English</a>&nbsp;｜&nbsp;中文
</p>

# 在 CodeBuddy Code 中使用 Hy3

CodeBuddy Code 是腾讯云提供的 AI 编程工具，支持在开发过程中进行代码问答、代码生成、代码修改和项目分析。

## 接入方式

CodeBuddy Code 的 Hy3 接入配置和操作流程请参考腾讯云官方文档：

- [大模型服务平台 TokenHub CodeBuddy Code](https://cloud.tencent.com/document/product/1823/131901)

请按照官方文档完成以下操作：

1. 打开或安装 CodeBuddy Code；
2. 进入模型或服务配置页面；
3. 选择 Tencent TokenHub，并填写 Hy3 API Key；
4. 选择可用的 Hy3 模型；
5. 发起一次简单对话，确认模型能够正常返回结果。

## 使用建议

接入成功后，建议在一个实际项目中尝试代码分析、功能实现或测试编写等任务，以验证模型调用和工具执行是否正常。

请勿在截图、日志或代码仓库中公开真实 API Key。具体的界面、配置项和可用模型可能随 CodeBuddy Code 版本更新，请以腾讯云官方文档的最新内容为准。

## 首次对话与 Demo

连接完成后，可以发送以下提示词验证 Hy3 是否能够正常返回结果：

```text
你好，请用一句话介绍你自己，并说明当前使用的模型。
```

完整的端到端 Demo（包括实际调用截图、提示词、项目源码和测试文件）请参见：

- [Hy3 Agent Configs：CodeBuddy Code Demo](https://github.com/luyb177/hy3-agent-configs/tree/main/codebuddy-code)

该 Demo 使用 CodeBuddy Code + Hy3 创建一个文本文件统计工具，并完成项目文档补充、测试编写、代码审查和运行验证。
