<p align="left">
   <a href="pi_cn.md">中文</a>&nbsp;｜&nbsp;English
</p>

# Using Hy3 with Pi

> Pi (pi-mono) is a third-party terminal coding agent. This guide connects Pi to Hy3 through an OpenAI-compatible interface. Refer to the [Pi repository](https://github.com/earendil-works/pi-mono) for the latest syntax.

## 1. Install Pi

```shell
npm install -g @mariozechner/pi-coding-agent
pi --version
```

Linux/macOS users may also use:

```shell
curl -fsSL https://pi.dev/install.sh | sh
```

## 2. Configure Hy3

Pi reads custom providers from `~/.pi/agent/models.json` on Linux/macOS and `%USERPROFILE%\.pi\agent\models.json` on Windows.

Set the API key in the current terminal session:

```shell
export HY3_API_KEY="<your Hy3 API key>"
```

On Windows PowerShell:

```powershell
$env:HY3_API_KEY = "<your Hy3 API key>"
```

Add Hy3 to `models.json`:

```json
{
  "providers": {
    "TencentTokenHub": {
      "baseUrl": "https://tokenhub.tencentmaas.com/v1",
      "api": "openai-completions",
      "apiKey": "$HY3_API_KEY",
      "models": [
        {
          "id": "hy3",
          "name": "Hy3",
          "contextWindow": 256000,
          "maxTokens": 128000,
          "input": ["text"],
          "reasoning": true,
          "thinkingLevelMap": {
            "off": null,
            "minimal": null,
            "low": "low",
            "medium": "medium",
            "high": "high",
            "xhigh": null,
            "max": null
          },
          "compat": {
            "supportsDeveloperRole": false,
            "supportsReasoningEffort": true,
            "maxTokensField": "max_tokens",
            "supportsToolChoice": false,
            "requiresReasoningContentOnAssistantMessages": true,
            "thinkingFormat": "hy3"
          }
        }
      ]
    }
  }
}
```

For Singapore, change `baseUrl` to `https://tokenhub-intl.tencentmaas.com/v1`. The API key and endpoint must belong to the same region. `apiKey: "$HY3_API_KEY"` reads the environment variable; never commit a real key.

## 3. Configuration Notes

- `api: "openai-completions"` selects the OpenAI-compatible Chat Completions API.
- `baseUrl` must include `/v1`.
- `contextWindow: 256000` and `maxTokens: 128000` match the current model limits.
- `reasoning: true` enables reasoning.
- `thinkingLevelMap` maps Pi levels to Hy3's supported `low`, `medium`, and `high` values; unsupported levels remain `null`.
- `supportsDeveloperRole: false` prevents Pi from sending an unsupported `developer` role.
- `supportsReasoningEffort: true` enables the `reasoning_effort` parameter.
- `maxTokensField: "max_tokens"` selects the compatible output-length field.
- `supportsToolChoice: false` avoids an unsupported `tool_choice` field.
- `thinkingFormat: "hy3"` uses Hy3's reasoning-content format.

| Value | Meaning |
| --- | --- |
| `low` | Lightweight reasoning for simple tasks. |
| `medium` | Balanced reasoning for most everyday tasks. |
| `high` | Deep reasoning for difficult mathematics, programming, or logic. |

Higher reasoning effort generally produces more thorough answers but increases latency and token usage.

## 4. Start and Verify

```shell
cd /path/to/your-project
pi
```

Enter `/model`, then select `Hy3` under `TencentTokenHub`. Verify the connection with:

```text
Hello. Introduce yourself in one sentence and state which model is currently being used.
```

## 5. Demo

See the [Pi demo](https://github.com/luyb177/hy3-agent-configs/tree/main/pi), which creates a text-file word-count utility and adds documentation, tests, code review, and runtime verification.

## 6. Troubleshooting

### Invalid API key

Confirm that `HY3_API_KEY` is set and that `apiKey` is exactly `"$HY3_API_KEY"`.

### Incorrect endpoint

Confirm that `baseUrl` ends with `/v1` and that the key matches the TokenHub region.

### Reasoning level has no effect

Check `reasoning: true` and ensure only `low`, `medium`, and `high` are mapped to request values.

### `messages[0].role` is invalid

Set `compat.supportsDeveloperRole` to `false`. Otherwise Pi may send the system prompt as `developer`, which the endpoint rejects.

## 7. References

- [Pi repository](https://github.com/earendil-works/pi-mono)
- [Tencent Cloud TokenHub API key console](https://console.cloud.tencent.com/tokenhub/apikey)
<p align="left">
   <a href="pi_cn.md">中文</a>&nbsp;｜&nbsp;English
</p>
