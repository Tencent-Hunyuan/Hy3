# Hy3 API Examples

These examples target any OpenAI-compatible Hy3 endpoint. They are standalone Python files and use only the official `openai` SDK.

## Setup

```bash
python -m pip install --upgrade openai
export HY3_BASE_URL="http://127.0.0.1:8000/v1"
export HY3_API_KEY="EMPTY"
export HY3_MODEL="hy3"
```

For a hosted gateway, set the base URL, API key, and model name supplied by the provider. Run from the repository root:

| Example | What it demonstrates | Command |
| --- | --- | --- |
| [basic_chat.py](basic_chat.py) ([guide](basic_chat.md)) | Single-turn and multi-turn chat | `python examples/basic_chat.py` |
| [streaming.py](streaming.py) ([guide](streaming.md)) | Stream chunks and reconstruct content | `python examples/streaming.py` |
| [compare_streaming.py](compare_streaming.py) ([guide](compare_streaming.md)) | First-token and total latency | `python examples/compare_streaming.py` |
| [tool_calling.py](tool_calling.py) ([guide](tool_calling.md)) | One tool request and a tool-result loop | `python examples/tool_calling.py` |
| [reasoning_mode.py](reasoning_mode.py) ([guide](reasoning_mode.md)) | `no_think` versus `high` | `python examples/reasoning_mode.py` |
| [error_retry.py](error_retry.py) ([guide](error_retry.md)) | Timeout, network, 429, and 5xx retry policy | `python examples/error_retry.py` |

Generated text, timings, IDs, tool arguments, and usage counts vary by server and request load. See [`quickstart.md`](../quickstart.md) for API parameters and troubleshooting.
