# Hy3 API Quickstart

This guide takes you from zero to a first Hy3 API call in about five minutes. It uses the OpenAI-compatible Chat Completions API exposed by a Hy3 deployment.

## 1. Connection details

| Setting | Value |
| --- | --- |
| Base URL | Your OpenAI-compatible Hy3 endpoint, for example `http://127.0.0.1:8000/v1` for the local vLLM recipe |
| API key | Set `HY3_API_KEY`; local vLLM commonly accepts `EMPTY` |
| Model | `hy3` when the server is started with `--served-model-name hy3` |
| Rate limits | No public hosted-service limit is defined in this repository. Use the limit communicated by your API provider; local vLLM is bounded by your server capacity. The retry example handles HTTP 429 and `Retry-After`. |

For the local vLLM deployment, start the server as described in the main README, then run:

```bash
export HY3_BASE_URL="http://127.0.0.1:8000/v1"
export HY3_API_KEY="EMPTY"
export HY3_MODEL="hy3"
```

For a hosted gateway, replace `HY3_BASE_URL` and `HY3_API_KEY` with the values supplied by that gateway. Do not commit API keys.

Install the Python client:

```bash
python -m pip install --upgrade openai
```

## 2. First call with curl

```bash
curl "$HY3_BASE_URL/chat/completions" \
  -H "Authorization: Bearer $HY3_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "hy3",
    "messages": [{"role": "user", "content": "用一句话介绍 Hy3。"}],
    "temperature": 0.9,
    "top_p": 1.0,
    "max_tokens": 128,
    "extra_body": {"chat_template_kwargs": {"reasoning_effort": "no_think"}}
  }'
```

The response is JSON. Read the assistant text at `choices[0].message.content`; do not assume that the whole response is a plain string.

## 3. First call with the Python SDK

Save as `hello_hy3.py` and run `python hello_hy3.py`:

```python
import os
from openai import OpenAI

client = OpenAI(
    base_url=os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1"),
    api_key=os.getenv("HY3_API_KEY", "EMPTY"),
)

response = client.chat.completions.create(
    model=os.getenv("HY3_MODEL", "hy3"),
    messages=[{"role": "user", "content": "用一句话介绍 Hy3。"}],
    temperature=0.9,
    top_p=1.0,
    max_tokens=128,
    extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}},
)
print(response.choices[0].message.content)
```

## 4. Parameters you will use most

- `temperature`: sampling randomness. The Hy3 README recommends `0.9`.
- `top_p`: nucleus sampling. The Hy3 README recommends `1.0`. Tune either `temperature` or `top_p` first rather than changing both aggressively.
- `max_tokens`: maximum number of newly generated tokens. It does not include the prompt.
- `stop`: optional string or list of strings that stops generation, for example `stop=["\nObservation:"]`.
- `tools`: OpenAI tool definitions. Hy3 returns a tool call in `choices[0].message.tool_calls`; your application executes it and sends the result back as a `tool` message. See [`examples/tool_calling.py`](examples/tool_calling.py).
- Thinking mode: pass `extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}}` for a direct answer, or use `"low"`/`"high"` for tasks that benefit from reasoning. The exact reasoning field exposed by a gateway may differ; always inspect the returned message object.

A practical starting point:

```python
params = {
    "temperature": 0.9,
    "top_p": 1.0,
    "max_tokens": 1024,
    "extra_body": {"chat_template_kwargs": {"reasoning_effort": "high"}},
}
```

## 5. Run the examples

Each example is a standalone Python file. Set the three environment variables above, then run any file from the repository root:

```bash
python examples/basic_chat.py
python examples/streaming.py
python examples/compare_streaming.py
python examples/tool_calling.py
python examples/reasoning_mode.py
python examples/error_retry.py
```

The examples print a representative output shape. Generated wording, timing, request IDs, and tool arguments vary by deployment.

## 6. Troubleshooting

**401 / 403**

Check that `HY3_API_KEY` is present, the value is accepted by the gateway, and the URL points to the API root ending in `/v1`. A local vLLM server usually uses `EMPTY` and does not perform real key authentication.

**404 or model not found**

Confirm the server route is `/v1/chat/completions` and that the model name matches the server's `--served-model-name` value. This repository's vLLM example uses `hy3`.

**400 invalid parameter**

Remove provider-specific fields one at a time. `reasoning_effort` is sent through `extra_body.chat_template_kwargs`; `tools` must contain valid OpenAI function schemas. Also check that `max_tokens` is positive and that `stop` is not an empty string.

**429 rate limit**

Respect the provider's documented quota. Read `Retry-After` when present, apply exponential backoff with jitter, and avoid unbounded retries. See [`examples/error_retry.py`](examples/error_retry.py).

**408, 5xx, timeout, or network error**

Retry only idempotent application operations, use a finite timeout, and assign an application request ID so a repeated request can be traced. The retry example caps attempts and delays.

**Streaming stops unexpectedly**

Handle the final chunk where `delta.content` is absent. Do not concatenate `None`; inspect `finish_reason` and the optional usage object. See [`examples/streaming.py`](examples/streaming.py).

**No reasoning text appears**

Reasoning output is gateway/model dependent. Compare `no_think` with `low` or `high`, print the complete message object while debugging, and never make production logic depend on an undocumented reasoning field. Keep user-facing output based on `message.content` unless your provider documents a separate reasoning field.

## 7. Production checklist

Use a secret manager for API keys, set finite connect/read timeouts, cap retries, log request IDs rather than prompts or secrets, validate tool arguments before execution, and enforce your own per-user quota in addition to the provider's limit.
