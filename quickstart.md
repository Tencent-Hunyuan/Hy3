# Hy3 API Quickstart

After deploying Hy3 with vLLM or SGLang, it exposes an OpenAI-compatible API. This guide covers basic information, a minimal runnable example, core parameters, and common error troubleshooting.

## 1. Basic Information

| Item | Value |
| --- | --- |
| Protocol | OpenAI-compatible Chat Completions (`/v1/chat/completions`) |
| Base URL | `http://127.0.0.1:8000/v1` |
| API Key | `EMPTY` (no authentication required for local deployment) |
| Model name | `hy3` |
| Context length | 256K |

The Base URL and port are the defaults for local deployment with vLLM or SGLang. The API Key placeholder `EMPTY` means no authentication is required; if your deployment enables authentication, replace it with the actual key.

**Rate limiting**: Local deployments do not enforce a unified rate limit by default. Actual concurrency and request throughput are determined by the inference framework (vLLM or SGLang) and its startup parameters. If you route traffic through a self-hosted gateway or reverse proxy, rate limits are governed by that layer.

## 2. Minimal Runnable Example

### cURL

```bash
curl http://127.0.0.1:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer EMPTY" \
  -d '{
    "model": "hy3",
    "messages": [{"role": "user", "content": "Hello! Can you briefly introduce yourself?"}],
    "temperature": 0.9,
    "top_p": 1.0,
    "chat_template_kwargs": {"reasoning_effort": "no_think"}
  }'
```

The thinking-mode parameter `reasoning_effort` is passed through `chat_template_kwargs`.

### Python (openai SDK)

```python
from openai import OpenAI

client = OpenAI(base_url="http://127.0.0.1:8000/v1", api_key="EMPTY")

response = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "Hello! Can you briefly introduce yourself?"}],
    temperature=0.9,
    top_p=1.0,
    extra_body={"chat_template_kwargs": {"reasoning_effort": "no_think"}},
)

print(response.choices[0].message.content)
```

Hy3 does not ship a dedicated SDK; use the official `openai` client (or any OpenAI-compatible client). When thinking mode is enabled, the chain-of-thought is returned in the `reasoning_content` field.

## 3. Core Parameters

| Parameter | Type | Default / Recommended | Description |
| --- | --- | --- | --- |
| `temperature` | float | `0.9` | Sampling temperature |
| `top_p` | float | `1.0` | Nucleus sampling threshold |
| `max_tokens` | int | unset (bounded by 256K context) | Maximum tokens to generate per response |
| `stop` | string / array | unset | Stop sequences |
| `tools` | array | — | Tool calling; requires `--enable-auto-tool-choice` and a parser (`hy_v3` / `hunyuan`) at deployment |
| `reasoning_effort` | string | deployment-dependent (set explicitly) | Thinking-mode switch: `no_think` (fast), `low`, `high` (deep chain-of-thought) |

Thinking mode: `reasoning_effort` accepts `no_think`, `low`, or `high`. The effective default depends on the chat template used at deployment — the README Quickstart example sets `no_think` (direct response), while some deployments default to slow thinking (`high`). For deterministic behavior, always set `reasoning_effort` explicitly. The parameter is passed via `chat_template_kwargs` (use `extra_body` with the Python SDK). When thinking is enabled, the chain-of-thought is returned in the `reasoning_content` field.

## 4. Common Error Troubleshooting

### 401 Authentication Error

- **Causes**: deployment has authentication enabled but the caller still uses `EMPTY`; the `Authorization` header is missing or malformed; or the key does not match the deployment.
- **Resolution**: local deployments require no auth—omit the `Authorization` header or keep `api_key="EMPTY"`; if auth is enabled, use the correct Bearer key and verify the Base URL points to the right instance.

### 429 Rate Limit Error

- **Causes**: a gateway / proxy enforces a rate limit; excessive concurrency overflows the framework's queue; or insufficient GPU memory / concurrency sequences.
- **Resolution**: local services are unlimited by default—check the proxy layer first and raise thresholds as needed; lower client concurrency with exponential backoff retries; tune the framework's concurrency parameters or add GPU capacity.

### 500 / 503 Server Error

- **Causes**: service not started / still loading / crashed; GPU out-of-memory (OOM); invalid request body (e.g., an illegal `reasoning_effort` value); or the `model` field does not match the served name (`hy3`).
- **Resolution**: verify readiness via `/health` (vLLM) or `/v1/models`; inspect process logs for OOM; confirm `model="hy3"` and a legal `reasoning_effort` value; reduce `max_tokens` or concurrency to relieve memory pressure.

## Appendix: Minimal Local Deployment (vLLM)

```bash
vllm serve tencent/Hy3 \
  --tensor-parallel-size 8 \
  --tool-call-parser hy_v3 \
  --reasoning-parser hy_v3 \
  --enable-auto-tool-choice \
  --port 8000 \
  --served-model-name hy3
```
