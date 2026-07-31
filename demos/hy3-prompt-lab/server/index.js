// server/index.js
// A thin Express + SSE proxy that:
//   1. Holds the Hy3 API key server-side.
//   2. Accepts chat / tool-call / long-gen requests from the browser.
//   3. Forwards them to an OpenAI-compatible Hy3 endpoint (OpenRouter / Tencent Cloud).
//   4. Streams responses back via Server-Sent Events.
//
// Browser payload (POST /api/chat):
//   { messages: [...], model: 'tencent/hunyuan-a13b', temperature: 0.7,
//     max_tokens: 2048, use_tools: 'auto' | true | false | ['calculate', ...] }
//
// Server payload (SSE):
//   event: chunk    data: { delta: "..." }
//   event: tool     data: { name, args, result }
//   event: done     data: { usage: { prompt_tokens, completion_tokens, total_tokens } }
//   event: error    data: { message }

'use strict';

require('dotenv').config();
const express = require('express');
const path = require('path');
const fetch = (...args) => import('node-fetch').then(({ default: f }) => f(...args));
const tools = require('./tools');

const PORT = process.env.PORT || 3000;
const BASE_URL = (process.env.HY3_BASE_URL || 'https://openrouter.ai/api/v1').replace(/\/+$/, '');
const API_KEY = process.env.HY3_API_KEY || '';
const DEFAULT_MODEL = process.env.HY3_MODEL || 'tencent/hunyuan-a13b';

if (!API_KEY) {
  console.warn('\n⚠️  HY3_API_KEY is empty. Copy .env.example to .env and fill it in.\n');
}

const app = express();
app.use(express.json({ limit: '2mb' }));
app.use(express.static(path.join(__dirname, '..', 'public')));

// ───────────────────────────────────────────
// Helper: build the tool list for a request
// ───────────────────────────────────────────
function buildTools(useTools) {
  if (!useTools || useTools === 'none' || useTools === false) return undefined;
  if (useTools === true || useTools === 'auto' || useTools === 'all') {
    return tools.all.map((t) => t.definition);
  }
  if (Array.isArray(useTools)) {
    return useTools
      .map((name) => tools.all.find((t) => t.definition.function.name === name))
      .filter(Boolean)
      .map((t) => t.definition);
  }
  return undefined;
}

// ───────────────────────────────────────────
// POST /api/chat — streaming chat with optional tool calling
// ───────────────────────────────────────────
app.post('/api/chat', async (req, res) => {
  if (!API_KEY) return res.status(500).json({ error: 'HY3_API_KEY not set' });

  const {
    messages = [],
    model = DEFAULT_MODEL,
    temperature = 0.7,
    max_tokens = 2048,
    use_tools = 'auto',
  } = req.body || {};

  res.setHeader('Content-Type', 'text/event-stream; charset=utf-8');
  res.setHeader('Cache-Control', 'no-cache, no-transform');
  res.setHeader('Connection', 'keep-alive');
  res.setHeader('X-Accel-Buffering', 'no');
  res.flushHeaders?.();

  const send = (event, data) => res.write(`event: ${event}\ndata: ${JSON.stringify(data)}\n\n`);

  const toolDefs = buildTools(use_tools);
  let workingMessages = [...messages];
  const maxToolRounds = 4;
  let totalUsage = { prompt_tokens: 0, completion_tokens: 0, total_tokens: 0 };
  let aborted = false;
  req.on('close', () => { aborted = true; });

  try {
    for (let round = 0; round < maxToolRounds; round++) {
      if (aborted) return;

      const body = {
        model,
        messages: workingMessages,
        temperature,
        max_tokens,
        stream: true,
      };
      if (toolDefs) {
        body.tools = toolDefs;
        body.tool_choice = 'auto';
      }

      const upstream = await fetch(`${BASE_URL}/chat/completions`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${API_KEY}`,
          ...(process.env.HTTP_REFERER ? { 'HTTP-Referer': process.env.HTTP_REFERER } : {}),
          ...(process.env.X_TITLE ? { 'X-Title': process.env.X_TITLE } : {}),
        },
        body: JSON.stringify(body),
      });

      if (!upstream.ok) {
        const txt = await upstream.text();
        send('error', { message: `upstream ${upstream.status}: ${txt.slice(0, 500)}` });
        return res.end();
      }

      // Parse SSE from upstream
      let buffer = '';
      let assistantText = '';
      let toolCalls = [];
      const reader = upstream.body.getReader();
      const decoder = new TextDecoder();

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';
        for (const line of lines) {
          const trimmed = line.trim();
          if (!trimmed.startsWith('data:')) continue;
          const data = trimmed.slice(5).trim();
          if (data === '[DONE]') continue;
          try {
            const json = JSON.parse(data);
            const choice = json.choices?.[0];
            const delta = choice?.delta || {};
            if (delta.content) {
              assistantText += delta.content;
              send('chunk', { delta: delta.content });
            }
            if (delta.tool_calls) {
              for (const tc of delta.tool_calls) {
                const idx = tc.index ?? 0;
                toolCalls[idx] = toolCalls[idx] || { id: '', type: 'function', function: { name: '', arguments: '' } };
                if (tc.id) toolCalls[idx].id = tc.id;
                if (tc.function?.name) toolCalls[idx].function.name += tc.function.name;
                if (tc.function?.arguments) toolCalls[idx].function.arguments += tc.function.arguments;
              }
            }
            if (json.usage) {
              totalUsage = {
                prompt_tokens: (totalUsage.prompt_tokens || 0) + (json.usage.prompt_tokens || 0),
                completion_tokens: (totalUsage.completion_tokens || 0) + (json.usage.completion_tokens || 0),
                total_tokens: (totalUsage.total_tokens || 0) + (json.usage.total_tokens || 0),
              };
            }
          } catch (_) { /* ignore malformed lines */ }
          if (aborted) break;
        }
        if (aborted) break;
      }

      // If no tool calls, we're done.
      if (!toolCalls.length) {
        send('done', { usage: totalUsage });
        return res.end();
      }

      // Otherwise: push assistant message, execute tools, loop.
      workingMessages.push({
        role: 'assistant',
        content: assistantText || null,
        tool_calls: toolCalls,
      });

      for (const tc of toolCalls) {
        const name = tc.function.name;
        const tool = tools.all.find((t) => t.definition.function.name === name);
        let args = {};
        try { args = JSON.parse(tc.function.arguments || '{}'); } catch (_) {}
        if (!tool) {
          workingMessages.push({ role: 'tool', tool_call_id: tc.id, content: JSON.stringify({ error: `unknown tool: ${name}` }) });
          send('tool', { name, args, result: { error: `unknown tool: ${name}` } });
          continue;
        }
        const result = await tool.execute(args);
        workingMessages.push({ role: 'tool', tool_call_id: tc.id, content: JSON.stringify(result) });
        send('tool', { name, args, result });
      }
    }

    send('done', { usage: totalUsage });
    res.end();
  } catch (e) {
    send('error', { message: e.message || String(e) });
    res.end();
  }
});

// ───────────────────────────────────────────
// GET /api/models — list configured Hy3 variants
// ───────────────────────────────────────────
app.get('/api/models', (_req, res) => {
  res.json({
    default: DEFAULT_MODEL,
    variants: [
      { id: process.env.HY3_MODEL || 'tencent/hunyuan-a13b', label: 'Hy3 A13B（推荐）' },
      { id: process.env.HY3_MODEL_PRO || 'tencent/hunyuan-pro', label: 'Hy3 Pro（推理强）' },
      { id: process.env.HY3_MODEL_LITE || 'tencent/hunyuan-lite', label: 'Hy3 Lite（高并发）' },
      { id: process.env.HY3_MODEL_FUNCTIONCALL || 'tencent/hunyuan-a13b', label: 'Hy3 FunctionCall' },
    ],
    tools: tools.all.map((t) => t.definition.function.name),
    configured: Boolean(API_KEY),
  });
});

// ───────────────────────────────────────────
// GET /api/health
// ───────────────────────────────────────────
app.get('/api/health', (_req, res) => res.json({ ok: true, configured: Boolean(API_KEY) }));

app.listen(PORT, () => {
  console.log(`\n🚀 Hy3 Prompt Lab running on http://localhost:${PORT}`);
  console.log(`   Provider: ${BASE_URL}`);
  console.log(`   Default model: ${DEFAULT_MODEL}`);
  console.log(`   API key: ${API_KEY ? '✓ configured' : '✗ missing — copy .env.example to .env'}\n`);
});
