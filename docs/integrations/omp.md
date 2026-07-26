<p align="left">
   <a href="omp_cn.md">中文</a>&nbsp;｜&nbsp;English
</p>

# Using Hy3 with Oh My Pi

> Oh My Pi is a third-party terminal AI coding agent. This guide only covers Hy3 integration; see the [Oh My Pi repository](https://github.com/can1357/oh-my-pi) for product behavior and configuration syntax.

## 1. Prerequisites

- Oh My Pi is installed; follow the [official installation guide](https://github.com/can1357/oh-my-pi#installation).
- A valid Hy3 API key is available.
- The current network can access the Tencent Cloud TokenHub API.

Create a key in the [Tencent Cloud TokenHub API key console](https://console.cloud.tencent.com/tokenhub/apikey):

```shell
export HY3_API_KEY="sk-your-hy3-api-key"
```

## 2. Configure the Model

Create or edit `~/.omp/agent/models.yml`:

```yaml
providers:
  TencentTokenHub:
    baseUrl: https://tokenhub.tencentmaas.com/v1
    api: openai-completions
    apiKey: HY3_API_KEY
    authHeader: true
    models:
      - id: hy3
        name: Hy3
        reasoning: true
        thinking:
          minLevel: low
          maxLevel: high
          mode: effort
        input: [text]
        contextWindow: 256000
        maxTokens: 128000
        compat:
          supportsDeveloperRole: false
          supportsReasoningEffort: true
          maxTokensField: max_tokens
          reasoningEffortMap:
            low: low
            medium: medium
            high: high
          supportsToolChoice: false
          requiresReasoningContentForToolCalls: true
          requiresAssistantContentForToolCalls: true
          extraBody:
            thinking:
              type: enabled
```

> `apiKey: HY3_API_KEY` reads the environment variable named `HY3_API_KEY`. Never replace the placeholder with a real key and commit it to a repository.

## 3. Configuration Notes

### Provider and endpoint

- `baseUrl` is the Guangzhou OpenAI-compatible endpoint. For Singapore, use `https://tokenhub-intl.tencentmaas.com/v1` and a Singapore key.
- Keep the `/v1` suffix. Omitting it can make Oh My Pi call the TokenHub root path and receive a `404` or a `501` HTML response from the gateway.
- `api: openai-completions` selects the OpenAI-compatible Chat Completions API.
- `authHeader: true` sends the API key in the HTTP `Authorization` header.

### Model and limits

- `id: hy3` must match `omp --model TencentTokenHub/hy3`.
- `reasoning` and `thinking` enable Hy3 reasoning.
- `contextWindow: 256000` and `maxTokens: 128000` match the current 256k context and 128k maximum-output limits. The actual output also depends on the prompt, history, and tool-call contents.
- Server-side limits such as 1,000,000 TPM and 60 RPM are rate limits and do not belong in `models.yml`.

### `compat`

The compatibility block adapts Oh My Pi's request format to Hy3:

- `supportsDeveloperRole: false` avoids the unsupported `developer` role;
- `maxTokensField: max_tokens` selects the supported output-length field;
- `supportsReasoningEffort` and `reasoningEffortMap` expose the `low`, `medium`, and `high` levels;
- `supportsToolChoice: false` avoids sending an unsupported `tool_choice` field;
- the two `requires...ForToolCalls` fields preserve reasoning and assistant content in tool-call history;
- `extraBody.thinking.type: enabled` explicitly enables thinking mode.

Keep the compatibility block complete. Copying only one or two fields may omit options required for tool calls.

## 4. Start and Verify

```shell
cd /path/to/your-project
omp --model TencentTokenHub/hy3
```

Send:

```text
Hello. Introduce yourself in one sentence and state which model is currently being used.
```

You can enter `/model` or press `Ctrl+L` to switch models. After the first successful response, run a task involving file edits, tests, or tool calls to validate the complete workflow.

## 5. Demo

See the [Oh My Pi demo](https://github.com/luyb177/hy3-agent-configs/tree/main/omp), which creates a text-file word-count utility and adds documentation, tests, code review, and runtime verification.

## 6. Troubleshooting

### Incorrect endpoint

Check the region, make sure the URL ends with exactly one `/v1`, and verify that the API key belongs to the same region.

### Invalid API key

Confirm that `HY3_API_KEY` is set and that `apiKey` contains the variable name rather than a raw secret.

### Tool-call or thinking failures

Check that the complete `thinking` and `compat` blocks are present, especially the tool-call compatibility fields.

### Configuration not applied

Confirm the path `~/.omp/agent/models.yml`, the model name `TencentTokenHub/hy3`, and valid YAML indentation.

## 7. References

- [Oh My Pi repository](https://github.com/can1357/oh-my-pi)
- [Tencent Cloud TokenHub API key console](https://console.cloud.tencent.com/tokenhub/apikey)
