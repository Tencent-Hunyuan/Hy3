# Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                          Browser (public/)                        │
│  ┌────────────────┐   POST /api/chat    ┌────────────────────┐  │
│  │  index.html    │ ───────────────────►│  server/index.js   │  │
│  │  app.js        │                     │  (Express + SSE)   │  │
│  │  style.css     │ ◄───── SSE ─────────│                    │  │
│  └────────────────┘   chunk/tool/done   └─────────┬──────────┘  │
└──────────────────────────────────────────────────│───────────────┘
                                                   │
                              ┌────────────────────┼────────────────────┐
                              ▼                    ▼                    ▼
                       ┌─────────────┐      ┌─────────────┐     ┌──────────────┐
                       │ get_current │      │  calculate  │     │ search_kb    │
                       │    _time    │      │  (safeEval) │     │ (json file)  │
                       └─────────────┘      └─────────────┘     └──────────────┘
                              ▲                    ▲                    ▲
                              └────────────────────┴────────────────────┘
                                                   │
                                          tool_calls / tool
                                                   │
                                                   ▼
                                       ┌──────────────────────┐
                                       │   Hy3 (OpenAI-compat)│
                                       │  OpenRouter  /       │
                                       │  Tencent Cloud       │
                                       └──────────────────────┘
```

## Request / Response trace (function calling path)

```
Browser                     Express (server/index.js)              Hy3
   │                                │                                │
   │ POST /api/chat                 │                                │
   │ {messages, use_tools:'auto'}   │                                │
   ├───────────────────────────────►│                                │
   │                                │ POST /chat/completions         │
   │                                │ {messages, tools:[3 defs]}     │
   │                                ├───────────────────────────────►│
   │                                │                                │
   │                                │ SSE: delta.tool_calls[0] =     │
   │                                │      {name: "calculate",       │
   │                                │       args: "{...}"}           │
   │                                │◄───────────────────────────────┤
   │ SSE: tool {name, args, result} │                                │
   │◄───────────────────────────────┤                                │
   │                                │ executes calculate() locally   │
   │                                │                                │
   │                                │ POST /chat/completions (round2)│
   │                                │ messages: [..., tool_result]   │
   │                                ├───────────────────────────────►│
   │                                │                                │
   │                                │ SSE: delta.content="答案是…"   │
   │                                │◄───────────────────────────────┤
   │ SSE: chunk {delta}             │                                │
   │◄───────────────────────────────┤                                │
   │                                │                                │
   │ SSE: done {usage}              │                                │
   │◄───────────────────────────────┤                                │
```
