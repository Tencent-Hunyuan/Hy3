
# 在 Dify 中使用 Hy3

Dify 适合快速搭建基于 Hy3 的聊天应用、Agent 应用和工作流应用。通过 OpenAI API-compatible 供应商即可接入 Hy3。

## 准备工作

1. 准备一个 Dify Cloud 或自托管 Dify 环境。
2. 准备腾讯云 TokenHub API Key。
3. 确认当前 Dify 版本支持添加 OpenAI API-compatible 模型供应商。

## 配置

进入 Dify 的模型供应商设置，选择 OpenAI API-compatible，然后填写：

```text
Provider Name: TokenHub Hy3
API Endpoint URL: https://tokenhub.tencentmaas.com/v1
API Key: <TOKENHUB_API_KEY>
Model Type: LLM
Model Name: hy3
```

保存后，在应用的模型选择器中选择 `TokenHub Hy3 / hy3`。

## 第一次对话

新建一个 Chat App，系统提示词可写：

```text
你是一个项目拆解助手，擅长把模糊目标转成可执行计划。
```

首次输入：

```text
我想完成 Hy3 接入文档和一个 demo，请给我今天的工作计划。
```

如果应用能返回分步计划，说明模型调用成功。

## 任务验证

创建一个 Workflow App：

1. 输入变量：`project_goal`
2. LLM 节点：调用 `hy3`
3. 输出：里程碑、风险、下一步行动

LLM 提示词示例：

```text
请将以下项目目标拆解为 5 个里程碑。每个里程碑包含：任务、交付物、风险、验收标准。

项目目标：{{project_goal}}
```

验收标准：

- 工作流能从输入变量生成结构化结果。
- 结果包含 5 个里程碑。
- 可复制为 Markdown。

## 截图/GIF

![Hy3 六工具接入演示](./assets/hy3-six-tools-demo.gif)

GIF 中的 Dify 片段展示了 OpenAI-API-compatible Provider、`hy3` 模型配置、Chat App 首次对话和 Workflow 输出验证。

## 常见问题

- 如果模型保存失败，检查 Endpoint 是否包含 `/v1`。
- 如果应用看不到模型，确认 Model Type 选择为 LLM。
- 如果输出格式不稳定，在提示词中明确要求 Markdown 表格或 JSON。
