<p align="left">
   <a href="aider_cn.md">中文</a>&nbsp;｜&nbsp;English
</p>

# Using Hy3 with Aider

> Aider is an AI coding tool that runs in the terminal. This guide explains how to connect Aider to Hy3 through an OpenAI-compatible API.

## 1. Install Aider

Follow the [official Aider OpenAI-compatible setup guide](https://aider.chat/docs/llms/openai-compat.html):

```shell
python -m pip install aider-install
aider-install
```

Verify the installation:

```shell
aider --version
```

## 2. Configure TokenHub

Aider uses OpenAI-compatible environment variables for custom APIs. The Guangzhou endpoint is:

### macOS / Linux

```shell
export OPENAI_API_BASE="https://tokenhub.tencentmaas.com/v1"
export OPENAI_API_KEY="<your Tencent Cloud TokenHub API key>"
```

### Windows PowerShell

```powershell
$env:OPENAI_API_BASE = "https://tokenhub.tencentmaas.com/v1"
$env:OPENAI_API_KEY = "<your Tencent Cloud TokenHub API key>"
```

For the Singapore region, use:

```text
https://tokenhub-intl.tencentmaas.com/v1
```

The API key and endpoint must belong to the same region. Create an API key in the [Tencent Cloud TokenHub API key console](https://console.cloud.tencent.com/tokenhub/apikey).

> `OPENAI_API_BASE` must end with `/v1`. Never write a real API key into a project file, screenshot, or Git repository.

## 3. Start Aider and Select Hy3

From your project directory, run:

```shell
cd /path/to/your-project
aider --model openai/hy3
```

The `openai/` prefix tells Aider to use its OpenAI-compatible API integration. It does not mean that the official OpenAI model is being used; the request is sent to Hy3 through TokenHub.

Use this prompt to verify the connection:

```text
Hello. Introduce yourself in one sentence and state which model is currently being used.
```

If Aider returns a response, it has successfully called Hy3 through TokenHub.

## 4. Context Limits and Unknown-Model Warnings

The current model marketplace information for Hy3 lists a 256k context window and a maximum output of 128k tokens. Because `openai/hy3` may not be included in Aider's built-in model catalog, Aider can show a message such as:

```text
Model hy3: Unknown context window size and costs, using sane defaults.
```

This only means that Aider cannot read context and pricing metadata from its built-in catalog. It does not indicate that the API call failed. A successful first conversation confirms that the integration works.

To provide custom context-window or pricing metadata, see [Aider advanced model settings](https://aider.chat/docs/config/adv-model-settings.html).

## 5. Demo

The complete end-to-end demo, including screenshots, prompts, and project files, is available in the [Hy3 Agent Configs Aider demo](https://github.com/luyb177/hy3-agent-configs/tree/main/aider).

The demo uses Aider + Hy3 to create a text-file word-count utility, then adds documentation, tests, code review, and runtime verification.

## 6. Troubleshooting

### Invalid API key

Make sure `OPENAI_API_KEY` is set in the current terminal session. Check that the key is complete, active, and associated with the selected TokenHub region.

### Incorrect endpoint

Use the OpenAI-compatible endpoint and make sure `OPENAI_API_BASE` ends with `/v1`. Do not mix Guangzhou and Singapore endpoints with keys from different regions.

### Incorrect model name

Use:

```shell
aider --model openai/hy3
```

Do not use `aider --model hy3`; Aider needs the `openai/` prefix to identify the model as an OpenAI-compatible model.

## 7. References

- [Aider OpenAI-compatible API](https://aider.chat/docs/llms/openai-compat.html)
- [Aider support for other models](https://aider.chat/docs/llms/other.html)
- [Aider advanced model settings](https://aider.chat/docs/config/adv-model-settings.html)
- [Tencent Cloud TokenHub API key console](https://console.cloud.tencent.com/tokenhub/apikey)
