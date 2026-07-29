# Using Hy3 with mainstream AI tools

English | [简体中文](README.md)

This page explains how to use Hy3 through five common AI products: [OpenRouter](https://openrouter.ai/), Aider, Cline, Continue, and Roo Code. The detailed per-tool walkthroughs are currently available in Chinese; the setup values and verified evidence are summarized here in English.

## Shared configuration

| Setting | OpenRouter-hosted Hy3 | Self-hosted Hy3 |
| --- | --- | --- |
| Base URL | `https://openrouter.ai/api/v1` | `http://127.0.0.1:8000/v1` |
| Model | `tencent/hy3` (usage-based pricing) | `hy3` |
| API key | Key created in the OpenRouter dashboard | `EMPTY` or a gateway key |
| Protocol | OpenAI Chat Completions | OpenAI Chat Completions |

Keep API keys in environment variables or the tool's secret storage. Never put a real key in screenshots, logs, source files, or Git history.

As of 2026-07-29, the [OpenRouter model page](https://openrouter.ai/tencent/hy3) lists `tencent/hy3`. The `tencent/hy3:free` variant shown in the 2026-07-12 screenshots has been retired; those images remain historical evidence and the commands below use the current model ID.

## Tool setup at a glance

| Tool | Provider and model | Detailed walkthrough | Verified evidence |
| --- | --- | --- | --- |
| OpenRouter | OpenAI-compatible API, `tencent/hy3` | [openrouter.md](openrouter.md) | [2026-07-12 terminal response](assets/openrouter-hy3-terminal.png) |
| Aider | `openrouter/tencent/hy3` | [aider.md](aider.md) | [2026-07-12 terminal response](assets/aider-hy3-terminal.png) |
| Cline | OpenRouter, `tencent/hy3` | [cline.md](cline.md) | [2026-07-12 Cline response](assets/cline-hy3-response.png) |
| Continue | OpenAI Compatible or OpenRouter, `tencent/hy3` | [continue.md](continue.md) | [2026-07-12 Continue response](assets/continue-hy3-response.png) |
| Roo Code | OpenRouter or OpenAI Compatible, `tencent/hy3` | [roo-code.md](roo-code.md) | [2026-07-12 configuration](assets/roo-code-hy3-config.png) / [response](assets/roo-code-hy3-response.png) |

For Aider, the minimal OpenRouter setup is:

```bash
export OPENROUTER_API_KEY="your-openrouter-key"
aider --model openrouter/tencent/hy3
```

For Cline, Continue, and Roo Code, select the OpenRouter provider when available. Otherwise select OpenAI Compatible, use `https://openrouter.ai/api/v1` as the base URL, and enter `tencent/hy3` as the model ID.

## Companion showcase: Hy3 Issue Copilot

[Hy3 Issue Copilot](https://github.com/shsaihdsaiudh/hy3-issue-copilot) is a standalone open-source GitHub issue analysis workbench. It uses Hy3 high reasoning and a strict JSON Schema to turn an issue into scope, acceptance-ready deliverables, an implementation plan, risks, and a PR checklist.

![Hy3 Issue Copilot demo](assets/hy3-issue-copilot.gif)

- Source: <https://github.com/shsaihdsaiudh/hy3-issue-copilot>
- Model observed during the 2026-07-12 demo: `tencent/hy3-20260706:free`
- Core capabilities: deep reasoning, strict JSON Schema, and structured output
- Demo length: 48 seconds
- Security boundary: the API key exists only in the Python server environment

## Troubleshooting

- A base URL normally ends at `/v1`; do not append `/chat/completions` in a tool's provider settings.
- A `401` or `403` usually indicates a missing or rejected API key.
- A `404` usually indicates the wrong base URL or model ID.
- OpenRouter may return `429` while capacity is constrained; retry with bounded backoff.
- Review every proposed file change and command before allowing an agent tool to execute it.
