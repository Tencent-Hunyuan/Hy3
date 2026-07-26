<p align="left">
   <a href="workbuddy_cn.md">中文</a>&nbsp;｜&nbsp;English
</p>

# Using Hy3 with WorkBuddy

WorkBuddy is an AI work assistant provided by Tencent Cloud. It supports information processing, content generation, and selected workflow tasks through natural language.

## Integration

For the Hy3 configuration and workflow, refer to the Tencent Cloud documentation:

- [TokenHub WorkBuddy](https://cloud.tencent.com/document/product/1823/131902)

Follow the official guide to:

1. Open or install WorkBuddy.
2. Open the model or service configuration page.
3. Select Tencent TokenHub and enter your Hy3 API key.
4. Select an available Hy3 model.
5. Start a simple conversation and verify that the model returns a result.

## Usage Notes

After the connection succeeds, try text generation, content organization, or another practical task to verify Hy3 in WorkBuddy.

Never expose a real API key in screenshots, logs, or repositories. The UI, configuration fields, and available models may change between WorkBuddy releases; always follow the latest Tencent Cloud documentation.

## First Conversation and Demo

Use the following prompt to verify the connection:

```text
Hello. Introduce yourself in one sentence and state which model is currently being used.
```

For the complete end-to-end demo, including screenshots, prompts, source code, and tests, see:

- [Hy3 Agent Configs: WorkBuddy Demo](https://github.com/luyb177/hy3-agent-configs/tree/main/workbuddy)
