# Hy3 API Quickstart and Examples

This guide shows how to call Hy3 through Tencent Cloud TokenHub with an OpenAI-compatible API. It is designed for a first successful call in about five minutes, then a broader tour of streaming, tool calling, reasoning mode, and retry handling.

## Basic Information

| Item | Value |
| --- | --- |
| Base URL | `https://tokenhub.tencentmaas.com/v1` |
| Chat endpoint | `https://tokenhub.tencentmaas.com/v1/chat/completions` |
| Model name | `hy3` |
| Compatible protocol | OpenAI Chat Completions; Hy3 also supports OpenAI Responses and Anthropic Messages through TokenHub |
| API key | Create a TokenHub API key with access to Hy3 |

### Rate limits

Rate limits are attached to the TokenHub inference service rather than being a single fixed value for every caller. Check the service's RPM (requests per minute), TPM (tokens per minute), and concurrency settings in the TokenHub console. A `429` response indicates that one of these limits was exceeded; inspect the error message for the limiting dimension and honor the `Retry-After` response header before retrying.

Store the API key in an environment variable. Do not commit keys to Git.

```bash
export HY3_API_KEY="your-tokenhub-api-key"
```

PowerShell:

```powershell
$env:HY3_API_KEY="your-tokenhub-api-key"
```

## Install Dependencies

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r examples/api/requirements.txt
```

PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r examples\api\requirements.txt
```

## Minimal cURL Call

Request:

```bash
curl -X POST "https://tokenhub.tencentmaas.com/v1/chat/completions" \
  -H "Authorization: Bearer ${HY3_API_KEY}" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "hy3",
    "messages": [
      {"role": "user", "content": "Introduce Hy3 in one sentence."}
    ],
    "temperature": 0.9,
    "top_p": 1.0,
    "max_tokens": 256
  }'
```

Response parsing:

```text
choices[0].message.content -> model answer
choices[0].finish_reason   -> stop reason
usage                       -> token usage, when returned by the service
```

Sample output:

```text
Hy3 is Tencent's mixture-of-experts language model for reasoning, agent workflows, coding, and long-context tasks.
```

## Minimal Python Call

Request:

```python
import os
from openai import OpenAI

client = OpenAI(
    api_key=os.environ["HY3_API_KEY"],
    base_url="https://tokenhub.tencentmaas.com/v1",
)

response = client.chat.completions.create(
    model="hy3",
    messages=[
        {"role": "user", "content": "Introduce Hy3 in one sentence."},
    ],
    temperature=0.9,
    top_p=1.0,
    max_tokens=256,
)

print(response.choices[0].message.content)
print(response.choices[0].finish_reason)
print(response.usage)
```

## Main Parameters

| Parameter | Where | Notes |
| --- | --- | --- |
| `model` | request body | Use `hy3` for Hy3. |
| `messages` | request body | Chat history. Each item normally has `role` and `content`. |
| `temperature` | request body | Sampling randomness. `0.2` is more deterministic; `0.9` is more creative. |
| `top_p` | request body | Nucleus sampling. Hy3's repo quickstart recommends `top_p=1.0`. |
| `max_tokens` | request body | Upper bound for generated tokens. |
| `stop` | request body | Optional stop sequence or sequences. |
| `stream` | request body | Set `true` for server-sent streaming chunks. |
| `tools` | request body | OpenAI-compatible function calling tools. |
| `tool_choice` | request body | Usually `auto` when tools are available. |
| `reasoning_effort` | extra request body field | Hy3 supports `no_think`, `low`, and `high`. With the Python OpenAI SDK, pass it through `extra_body`. |
| `preserved_thinking` | extra request body field | Optional switch for preserved thinking. TokenHub enables it by default for tool-calling requests and disables it by default for pure text requests. |

Python SDK example for reasoning mode:

```python
response = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "Solve the problem step by step."}],
    extra_body={"reasoning_effort": "high"},
)
```

## Example Set

Run examples from the repository root:

```bash
python examples/api/01_basic_chat.py
python examples/api/02_streaming.py
python examples/api/03_latency_compare.py
python examples/api/04_tool_calling.py
python examples/api/05_reasoning_mode.py
python examples/api/06_error_handling_retry.py
```

Each example prints the request result and the fields it parses.

### 01 Basic Chat

File: [`examples/api/01_basic_chat.py`](../../examples/api/01_basic_chat.py)

Shows both a single-turn request and a multi-turn request. It parses:

```text
choices[0].message.content
choices[0].finish_reason
usage
```

Sample output:

```text
single turn:
Hy3 is Tencent's MoE language model for reasoning, agent, coding, and long-context tasks.
finish_reason: stop

multi turn:
RAG grounds model answers in retrieved external evidence.
finish_reason: stop
```

### 02 Streaming

File: [`examples/api/02_streaming.py`](../../examples/api/02_streaming.py)

Sets `stream=True` and reads incremental chunks:

```python
for chunk in stream:
    text = chunk.choices[0].delta.content or ""
```

It also requests the final usage chunk with `stream_options={"include_usage": True}` and parses `finish_reason` and `usage`.

Sample output:

```text
streaming answer:
1. Code generation...
2. Document question answering...
3. Agent tool planning...

parsed result:
chunks: 28
content_length: 186
finish_reason: stop
usage: CompletionUsage(...)
```

### 03 Non-streaming vs Streaming Latency

File: [`examples/api/03_latency_compare.py`](../../examples/api/03_latency_compare.py)

Measures total latency for a normal response and first-token latency for a streaming response.

Sample output:

```text
non-streaming:
total_seconds: 3.421

streaming:
first_token_seconds: 0.932
total_seconds: 3.188
finish_reason: stop
usage: CompletionUsage(...)
```

### 04 Tool Calling

File: [`examples/api/04_tool_calling.py`](../../examples/api/04_tool_calling.py)

Registers a function tool and runs a bounded multi-round tool loop. Each round sends the conversation to Hy3, executes every requested function locally, appends the results using their `tool_call_id`, and continues until Hy3 returns a final answer.

When `tools` are used, TokenHub's preserved-thinking behavior may return `reasoning_content`. If present, keep the assistant message intact when sending the next request. This example appends `assistant_message.model_dump(exclude_none=True)` to preserve returned fields.

Sample output:

```text
round 1 finish_reason: tool_calls
tool_calls: [...]
tool result for call_...: {'status': 'shipped', ...}

round 2 finish_reason: stop
final answer:
Order A1001 has shipped with SF Express and is expected tomorrow.
```

### 05 Reasoning Mode

File: [`examples/api/05_reasoning_mode.py`](../../examples/api/05_reasoning_mode.py)

Compares:

```text
reasoning_effort=no_think
reasoning_effort=high
```

Sample output:

```text
reasoning_effort=no_think
answer: The average speed is 75 km/h.
has_reasoning_content: False

reasoning_effort=high
answer: The average speed is 75 km/h.
has_reasoning_content: True
```

### 06 Error Handling and Retry

File: [`examples/api/06_error_handling_retry.py`](../../examples/api/06_error_handling_retry.py)

Retries rate limits, timeouts, connection errors, and temporary `5xx` responses with exponential backoff and a small random jitter. For status errors it honors `Retry-After` when available and treats common errors separately:

```text
401/403 -> API key or permission issue
402     -> billing, quota, or inactive endpoint
429     -> rate limit; retry after backoff
5xx     -> service side issue; retry may be appropriate
```

Sample output:

```text
attempt: 1
finish_reason: stop
usage: CompletionUsage(...)
Give developers a copy-paste command, document required environment variables, and include retry guidance.
```

## Common Troubleshooting

### Missing API Key

Error:

```text
Set HY3_API_KEY or TOKENHUB_API_KEY before running this example.
```

Fix:

```bash
export HY3_API_KEY="your-tokenhub-api-key"
```

### Unauthorized or Forbidden

Likely causes:

- The API key is wrong.
- The API key does not have access to Hy3.
- The request used the wrong authentication header.

Use:

```text
Authorization: Bearer <your-tokenhub-api-key>
```

### Endpoint Is Inactive or Quota/Billing Error

TokenHub may return a status error if the Hy3 endpoint is not active for the key, the free quota is not enabled, or billing/quota is unavailable. Check the TokenHub console and confirm that the key can call `hy3`.

### Model Name Error

Use:

```text
hy3
```

Do not use a display name like `Hy3` unless the platform explicitly accepts it.

### Parameter Compatibility

`reasoning_effort` and `preserved_thinking` are TokenHub/Hy3-specific fields. With the Python OpenAI SDK, pass them through `extra_body`:

```python
extra_body={"reasoning_effort": "high", "preserved_thinking": True}
```

### Streaming Prints Nothing

Check `chunk.choices[0].delta.content`. Some chunks may contain metadata or empty content; skip those chunks and keep reading.

## References

- [Tencent Cloud TokenHub language model overview](https://cloud.tencent.com/document/product/1823/130079)
- [Tencent Cloud Hy3 guide](https://cloud.tencent.com/document/product/1823/132252)
- [Tencent Cloud preserved thinking guide](https://cloud.tencent.com/document/product/1823/133534)
- [Tencent Cloud TokenHub API error codes](https://cloud.tencent.com/document/product/1823/131595)
