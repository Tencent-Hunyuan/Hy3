<p align="left">
   <a href="codebuddy_code_cn.md">中文</a>&nbsp;｜&nbsp;English
</p>

# Using Hy3 with CodeBuddy Code

CodeBuddy Code is an AI coding tool provided by Tencent Cloud. It supports code Q&A, code generation, code modification, and project analysis during development.

## Integration

For the Hy3 configuration and workflow, refer to the Tencent Cloud documentation:

- [TokenHub CodeBuddy Code](https://cloud.tencent.com/document/product/1823/131901)

Follow the official guide to:

1. Open or install CodeBuddy Code.
2. Open the model or service configuration page.
3. Select Tencent TokenHub and enter your Hy3 API key.
4. Select an available Hy3 model.
5. Start a simple conversation and verify that the model returns a result.

## Usage Notes

After the connection succeeds, try a real project task such as code analysis, feature implementation, or test generation to verify both model calls and tool execution.

Never expose a real API key in screenshots, logs, or repositories. The UI, configuration fields, and available models may change between CodeBuddy Code releases; always follow the latest Tencent Cloud documentation.

## First Conversation and Demo

Use the following prompt to verify the connection:

```text
Hello. Introduce yourself in one sentence and state which model is currently being used.
```

For the complete end-to-end demo, including screenshots, prompts, source code, and tests, see:

- [Hy3 Agent Configs: CodeBuddy Code Demo](https://github.com/luyb177/hy3-agent-configs/tree/main/codebuddy-code)
