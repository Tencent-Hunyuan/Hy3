# Hy3 Prompt Lab

> A small but complete demo showing what Tencent Hy3 (混元) can do in the wild:
> streaming chat, function calling, long-context generation, multi-model comparison.
>
> Built for the **Rhinobird 2026** open-source challenge (issue #2).

![banner](docs/banner.png)

---

## Why this demo

The integration guides in `docs/integrations/rhinobird2026/` tell you **how to plug Hy3 into existing tools**.
This demo shows you **what you can do once it's plugged in** — a single-page web app that exercises Hy3's
core capabilities end-to-end:

1. **Streaming chat** — see token-by-token output (Hunyuan supports SSE).
2. **Function calling / Agent** — a built-in calculator + weather + knowledge-base tool. Hy3 plans, calls, observes, and answers.
3. **Long-context generation** — a "long article" preset that lets you watch Hy3 produce 2000+ tokens of structured Chinese content.
4. **Multi-model comparison** — run the same prompt against two Hy3 variants side-by-side (e.g. `hunyuan-pro` vs `hunyuan-lite`).
5. **Preset library** — one-click prompts for: code review, contract risk extraction, English→Chinese translation, marketing copy, SQL generation, etc.

The whole UI is a single HTML file + a tiny Express proxy. No build step. No bundler. Open and run.

---

## Quick start

### 1. Install

```bash
cd hy3-prompt-lab
npm install
```

### 2. Configure

Copy `.env.example` to `.env` and fill in:

```bash
# Pick ONE of the following providers:

# Option A: OpenRouter (recommended for international users)
HY3_BASE_URL=https://openrouter.ai/api/v1
HY3_API_KEY=sk-or-v1-xxxxxxxxxxxx
HY3_MODEL=tencent/hunyuan-a13b

# Option B: Tencent Cloud direct (requires signing proxy; see docs/integrations/.../codebuddy-workbuddy.md)
# HY3_BASE_URL=https://hunyuan.tencent.com/v1
# HY3_API_KEY=your-secret-id-or-token
# HY3_MODEL=hunyuan-pro
```

### 3. Run

```bash
npm start
```

Open <http://localhost:3000>.

That's it. The first message in the left pane should stream back a Chinese response.

---

## Architecture

```
┌────────────────────┐    HTTP/SSE    ┌──────────────────┐   OpenAI-compat   ┌──────────────────┐
│  public/index.html │ ─────────────► │  server/index.js │ ────────────────► │  Hy3 (OpenRouter │
│  (vanilla JS)      │ ◄───────────── │  (Express proxy) │ ◄──────────────── │  / Tencent Cloud)│
└────────────────────┘                └──────────────────┘                   └──────────────────┘
```

- **Frontend** (`public/index.html`): single-file vanilla JS, no framework. Keeps the demo dependency-free.
- **Backend** (`server/index.js`): a thin Express proxy that:
  1. Holds the API key server-side (so the browser never sees it).
  2. Translates the browser's chat/tool-call/long-gen request into OpenAI-compatible payloads.
  3. Streams responses back via SSE.
  4. Implements the local tools (calculator, knowledge base) that Hy3 calls.

### The four core capabilities in action

| Capability | Where to see it | What to look for |
| --- | --- | --- |
| **Streaming inference** | Any chat message | Watch tokens appear one-by-one in the right pane |
| **Function calling / Agent** | The "🛠 Agent" tab | Hy3 plans: `"I'll call get_weather" → calls tool → uses result in final answer` |
| **Long-context generation** | Preset → "📰 写一篇 2000 字长文" | 2000+ tokens of structured Chinese with no truncation |
| **Multi-model comparison** | Top-right "Compare with" toggle | Same prompt, two models, side-by-side latency / tokens / quality |

---

## Built-in tools (function calling)

The Agent tab exposes three local tools that Hy3 can call:

### `get_current_time`
Returns the current server time as ISO string. Used to test the "trivial tool" path.

### `calculate`
A safe expression evaluator (no `eval`). Supports `+ - * / ^ ( )` and basic math functions.

```text
User: "5 的阶乘加上 12 的平方是多少？"
Hy3:  plan → call calculate("5! + 12^2") → result: 264 → "答案是 264。"
```

### `search_knowledge_base`
A small in-memory KB (loaded from `server/knowledge-base.json`) with 10 sample Q&A pairs about Tencent Hy3.
Lets Hy3 do RAG-lite retrieval without needing a real vector DB.

```text
User: "Hy3 怎么计费？"
Hy3:  plan → call search_knowledge_base("Hy3 pricing") → read top hits → "Hy3 按 token 计费……"
```

---

## Preset library

Click any preset chip to load a turnkey prompt:

| Preset | Hy3 capability exercised |
| --- | --- |
| 💬 自由对话 | Basic streaming chat |
| 🛠 Agent: 算数学 | Function calling (`calculate`) |
| 🛠 Agent: 查时间 | Function calling (`get_current_time`) |
| 🛠 Agent: 知识库问答 | Function calling + RAG (`search_knowledge_base`) |
| 📰 写一篇 2000 字长文 | Long-context generation |
| 🔍 代码审查 | Reasoning + structured output |
| 📑 合同风险点提取 | Structured extraction |
| 🌐 中英互译 | Multilingual |
| ✍️ 营销文案 | Creative writing |
| 🗄️ 生成 SQL | Code generation |

---

## File layout

```
hy3-prompt-lab/
├── package.json
├── .env.example
├── README.md
├── server/
│   ├── index.js          # Express + SSE proxy
│   ├── tools.js          # Local tools (calculate, time, KB)
│   └── knowledge-base.json
├── public/
│   ├── index.html        # Single-page UI
│   ├── style.css         # Self-contained styles
│   └── app.js            # Browser logic
└── docs/
    ├── banner.png
    ├── demo-recording.md # How to record the ≤1 min demo
    └── architecture.svg  # (optional) System diagram
```

---

## Demo recording recipe (≤ 1 minute)

See [`docs/demo-recording.md`](docs/demo-recording.md) for the exact shot list.
TL;DR: 1) intro + chat streaming (10s) 2) function calling (15s) 3) long-gen (15s) 4) multi-model compare (15s).

---

## License

MIT — see [LICENSE](../LICENSE).
