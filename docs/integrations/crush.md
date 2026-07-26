<p align="left">
   <a href="crush_cn.md">中文</a>&nbsp;｜&nbsp;English
</p>

# Using Hy3 with Crush

[Crush](https://github.com/charmbracelet/crush) is an open-source terminal AI coding agent developed by Charm. It supports model switching, LSP integration, MCP servers, and agentic coding workflows. This guide connects Crush to Hy3 through an OpenAI-compatible API.

## 1. Install Crush

Install [Node.js](https://nodejs.org/en/download/), then run:

```shell
npm install -g @charmland/crush
crush --version
```

macOS users can also install Crush with Homebrew:

```shell
brew install charmbracelet/tap/crush
```

## 2. Configure Hy3

Create a Hy3 API key in the [Tencent Cloud TokenHub API key console](https://console.cloud.tencent.com/tokenhub/apikey). Crush reads its configuration from `~/.config/crush/crush.json` on Linux/macOS and `%USERPROFILE%\.config\crush\crush.json` on Windows.

Add a custom provider:

```json
{
  "$schema": "https://charm.land/crush.json",
  "providers": {
    "TencentTokenHub": {
      "type": "openai-compat",
      "base_url": "https://tokenhub.tencentmaas.com/v1",
      "api_key": "$HY3_API_KEY",
      "models": [
        {
          "id": "hy3",
          "name": "Hy3",
          "context_window": 256000,
          "default_max_tokens": 128000,
          "can_reason": true
        }
      ]
    }
  }
}
```

`api_key` references the `HY3_API_KEY` environment variable; do not place a real key directly in this file. Use `https://tokenhub.tencentmaas.com/v1` for Guangzhou or `https://tokenhub-intl.tencentmaas.com/v1` for Singapore. The key and endpoint must belong to the same region.

The example uses a 256k context window and a 128k maximum output, matching the current model marketplace information. Update these values if the service limits change.

Set the environment variable:

```shell
export HY3_API_KEY="<your Hy3 API key>"
```

On Windows PowerShell:

```powershell
$env:HY3_API_KEY="<your Hy3 API key>"
```

## 3. Run Crush and Select the Model

```shell
cd /path/to/my-project
crush
```

Press `Ctrl+L` or enter `/model` to open the model selector, then choose `Hy3` under `TencentTokenHub`.

Verify the connection with:

```text
Hello. Introduce yourself in one sentence and state which model is currently being used.
```

## 4. Demo

The complete end-to-end demo, including screenshots, prompts, source code, and tests, is available in the [Hy3 Agent Configs Crush demo](https://github.com/luyb177/hy3-agent-configs/tree/main/crush). It uses Crush + Hy3 to create a text-file word-count utility and then adds documentation, tests, code review, and runtime verification.

## 5. Troubleshooting

### Invalid API key

Check that `HY3_API_KEY` is set in the current terminal session and that `crush.json` contains `$HY3_API_KEY`. Never expose the key in screenshots, logs, or repositories.

### Incorrect endpoint

Make sure `base_url` ends in `/v1`, and that the endpoint region matches the API key region.
