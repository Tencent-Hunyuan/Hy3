# Hy3 API Quickstart

English | [简体中文](quickstart.md)

This guide uses the OpenAI-compatible API exposed by a self-hosted Hy3 service. After completing
[deployment](../README.md#deployment), you can send your first request in about five minutes.

## 1. Connection details

| Setting | Local default | Notes |
|---|---|---|
| Base URL | `http://127.0.0.1:8000/v1` | OpenAI-compatible vLLM or SGLang URL; include `/v1` |
| API key | `EMPTY` | Local services do not authenticate by default; production gateways should use a real key |
| Model | `hy3` | Must match the server's `--served-model-name` value |
| Chat endpoint | `/chat/completions` | Full URL: `${HY3_BASE_URL}/chat/completions` |

The repository does not provide a hosted Hy3 API, so there is no single official rate limit.
Concurrency, queue length, and gateway policy determine the effective limit of a self-hosted
deployment. Confirm production quotas with the service owner and honor `Retry-After` on HTTP 429.

## 2. Prepare the environment

You need Python 3.10 or later and a running Hy3 service.

macOS or Linux:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-api.txt

export HY3_BASE_URL=http://127.0.0.1:8000/v1
export HY3_API_KEY=EMPTY
export HY3_MODEL=hy3
```

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-api.txt

$env:HY3_BASE_URL = "http://127.0.0.1:8000/v1"
$env:HY3_API_KEY = "EMPTY"
$env:HY3_MODEL = "hy3"
```

Never commit a production API key. See [`.env.example`](../.env.example) for the variable names.

## 3. Send the first request

### curl

```bash
curl --fail-with-body "$HY3_BASE_URL/chat/completions" \
  -H "Authorization: Bearer $HY3_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "hy3",
    "messages": [{"role": "user", "content": "Briefly introduce Hy3 in one sentence."}],
    "temperature": 0.9,
    "top_p": 1.0,
    "max_tokens": 256,
    "chat_template_kwargs": {"reasoning_effort": "no_think"}
  }'
```

The response uses the OpenAI Chat Completions shape:

```json
{
  "id": "chatcmpl-8d3f",
  "object": "chat.completion",
  "created": 1783824000,
  "model": "hy3",
  "choices": [{
    "index": 0,
    "message": {"role": "assistant", "content": "Hy3 is Tencent Hunyuan's open-source large language model."},
    "finish_reason": "stop"
  }],
  "usage": {"prompt_tokens": 15, "completion_tokens": 19, "total_tokens": 34}
}
```

Read generated text from `choices[0].message.content`, the stop condition from
`choices[0].finish_reason`, and token counts from `usage`.

### OpenAI Python SDK

```python
import os
from openai import OpenAI

client = OpenAI(
    base_url=os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1"),
    api_key=os.getenv("HY3_API_KEY", "EMPTY"),
)
response = client.chat.completions.create(
    model=os.getenv("HY3_MODEL", "hy3"),
    messages=[{"role": "user", "content": "Briefly introduce Hy3 in one sentence."}],
    temperature=0.9,
    top_p=1.0,
    max_tokens=256,
    extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}},
)

choice = response.choices[0]
print(choice.message.content)
print("finish_reason:", choice.finish_reason)
print("usage:", response.usage)
```

The raw curl body places provider extensions at the JSON top level. The OpenAI Python SDK sends
the same fields through `extra_body`.

## 4. Common parameters

| Parameter | Purpose | Guidance |
|---|---|---|
| `temperature` | Controls sampling randomness | Hy3 recommends `0.9`; lower it for more stable output |
| `top_p` | Samples from tokens within a cumulative probability threshold | Hy3 recommends `1.0`; usually tune either this or `temperature` |
| `max_tokens` | Maximum generated tokens | Set it according to the task, context window, and service limit |
| `stop` | Stops on one string or any string in a list | Set only when the application has an explicit delimiter |
| `tools` | Describes functions with JSON Schema | The application must execute requested tools and return their results |
| `tool_choice` | `auto`, `none`, or a named function | `auto` is the usual default |
| `stream` | Enables an SSE response stream | Use `true` to reduce perceived first-token latency |

### Reasoning modes

Set `chat_template_kwargs.reasoning_effort` to one of:

- `no_think`: direct response for routine conversation;
- `low`: shorter reasoning;
- `high`: deeper reasoning for math, coding, and multi-step analysis.

```python
extra_body={"chat_template_kwargs": {"reasoning_effort": "high"}}
```

When a reasoning parser is enabled, a backend may return reasoning in
`message.reasoning_content` or, while streaming, `delta.reasoning_content`. Backends and versions
differ, so clients must allow the field to be absent. Reasoning can substantially increase output
tokens and latency.

## 5. Run the examples

```bash
python api/examples/01_basic_chat/basic_chat.py
python api/examples/02_streaming/streaming.py
python api/examples/03_latency_comparison/latency_comparison.py
python api/examples/04_tool_calling/tool_calling.py
python api/examples/05_reasoning_mode/reasoning_mode.py
python api/examples/06_error_handling_retry/error_handling_retry.py
```

See the [examples index](examples/README_EN.md) for each script and its detailed guide.

## 6. Troubleshooting

| Status or symptom | Likely cause | What to check |
|---|---|---|
| Connection refused | Service is stopped or the port is wrong | Service logs and `curl "$HY3_BASE_URL/models"` |
| `401` / `403` | Missing key or gateway rejection | `Authorization: Bearer ...`; never print keys in logs |
| `404` | Missing `/v1` or wrong model name | URL and `GET /v1/models` |
| `400` / `422` | Invalid parameter, role, or tool schema | Response `error.message`; restore parameters one at a time |
| `429` | Concurrency or request-rate limit | Honor `Retry-After` and use jittered exponential backoff |
| `500` / `503` | Overload, GPU OOM, or backend failure | Retry a bounded number of times, then inspect server logs and GPU memory |
| Request timeout | Initial load, queueing, or long output | Reduce `max_tokens`, set a client timeout, and inspect the queue |
| No streaming output | Proxy buffers SSE or the client does not iterate chunks | Disable proxy buffering and verify `stream=true` |
| No tool call | Automatic tool choice or the parser is disabled | For vLLM, enable `--enable-auto-tool-choice --tool-call-parser hy_v3` |
| No reasoning field | The reasoning parser is disabled | For vLLM use `--reasoning-parser hy_v3`; for SGLang use `hunyuan` |

Retry only timeouts, network failures, HTTP 429, and transient 5xx responses. HTTP 400, 401,
403, and 404 normally require a request correction rather than an automatic retry.

## 7. Offline verification

Install the pinned development tool and run the checks whenever you change an example:

```bash
pip install -r requirements-api-dev.txt
ruff format --check api tests
ruff check api tests
python -m unittest discover -s tests -v
```

The tests require no API key and do not contact a Hy3 service.
