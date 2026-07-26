<p align="left">
   <a href="github_copilot_cli_cn.md">中文</a>&nbsp;｜&nbsp;English
</p>

# Using Hy3 with GitHub Copilot CLI

> This guide uses BYOK (Bring Your Own Key) to configure and use Hy3 in GitHub Copilot CLI.

GitHub Copilot CLI is a terminal-based AI coding tool for code Q&A, analysis, file modification, and other coding tasks. This guide uses an Anthropic-compatible provider to call Hy3.

## 1. Overview

Copilot CLI features and configuration fields may change between releases. Follow the official documentation linked at the end of this guide when the local UI or command behavior differs.

## 2. Installation and Requirements

Prepare:

- Node.js 22 or later;
- GitHub Copilot CLI;
- a valid Hy3 API key;
- network access to the TokenHub API.

Install Copilot CLI:

```shell
npm install -g @github/copilot
```

See the [official getting-started guide](https://docs.github.com/en/copilot/how-tos/copilot-cli/cli-getting-started).

## 3. Create a Hy3 API Key

Create a key in the [Tencent Cloud TokenHub API key console](https://console.cloud.tencent.com/tokenhub/apikey). The following value is only a placeholder:

```text
sk-your-hy3-api-key
```

## 4. Configure Hy3

The following example uses the Guangzhou TokenHub Anthropic-compatible endpoint. For Singapore, replace the base URL with `https://tokenhub-intl.tencentmaas.com` and use a key from the same region.

### macOS / Linux

```shell
export COPILOT_PROVIDER_TYPE=anthropic
export COPILOT_PROVIDER_BASE_URL="https://tokenhub.tencentmaas.com"
export COPILOT_PROVIDER_API_KEY="sk-your-hy3-api-key"
export COPILOT_MODEL=hy3
```

### Windows PowerShell

```powershell
$env:COPILOT_PROVIDER_TYPE = "anthropic"
$env:COPILOT_PROVIDER_BASE_URL = "https://tokenhub.tencentmaas.com"
$env:COPILOT_PROVIDER_API_KEY = "sk-your-hy3-api-key"
$env:COPILOT_MODEL = "hy3"
```

Set environment variables only in the current terminal session when possible. Do not put a real key in a script or repository.

Because `hy3` is not in Copilot CLI's built-in model catalog, startup may show:

```text
Model "hy3" is not in the built-in catalog. Using defaults for:
prompt tokens (COPILOT_PROVIDER_MAX_PROMPT_TOKENS),
output tokens (COPILOT_PROVIDER_MAX_OUTPUT_TOKENS).
```

This means Copilot CLI cannot read Hy3's token limits from its catalog; it does not mean that the integration failed. The current marketplace values are 192k maximum input, 128k maximum output, and a 256k context window. Set the provider prompt and output limits explicitly:

```shell
export COPILOT_PROVIDER_MAX_PROMPT_TOKENS=192000
export COPILOT_PROVIDER_MAX_OUTPUT_TOKENS=128000
```

For PowerShell:

```powershell
$env:COPILOT_PROVIDER_MAX_PROMPT_TOKENS = "192000"
$env:COPILOT_PROVIDER_MAX_OUTPUT_TOKENS = "128000"
```

The context window is also affected by system instructions, conversation history, and tool-call content. To see the environment variables supported by the installed version, run:

```shell
copilot help providers
```

## 5. Start and Verify

```shell
copilot
```

Send:

```text
Hello. Introduce yourself in one sentence and state which model is currently being used.
```

A successful response confirms that Copilot CLI is calling Hy3 through TokenHub.

## 6. Demo

See the [GitHub Copilot CLI demo](https://github.com/luyb177/hy3-agent-configs/tree/main/copilot-cli), which uses Hy3 to create a text-file word-count utility and complete documentation, tests, code review, and runtime verification.

## 7. MCP Notice

You may see:

```text
Third-party MCP servers are disabled by your organization's Copilot policy.
Only built-in servers are available.
```

This means an organization or enterprise policy allows only built-in MCP servers. MCP servers provide additional tools or external data; they are separate from the Hy3 model service.

- Normal conversations, code generation, and tasks that do not require third-party MCP are usually unaffected.
- Tasks that depend on a custom MCP server may not work.
- The notice does not indicate an invalid Hy3 key or model configuration.
- Contact an organization administrator if third-party MCP access is required.

## 8. Troubleshooting

### Model is not in the built-in catalog

This is expected for a custom provider. Check `COPILOT_MODEL=hy3` and configure the prompt/output token limits as described above.

### Invalid API key

Check that the key is complete and active, and that the variables are set in the same terminal session used to start Copilot CLI.

### MCP server cannot be used

If the policy message appears, the restriction is organization-level and cannot be bypassed through local model settings.

## 9. References

- [Copilot CLI getting started](https://docs.github.com/en/copilot/how-tos/copilot-cli/cli-getting-started)
- [Copilot CLI provider configuration](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-config-dir-reference)
- [Copilot CLI MCP configuration](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-mcp-servers)
- [Copilot CLI BYOK models](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/use-byok-models)
