// server/tools.js
// Local tools exposed to Hy3 via the OpenAI function-calling / tools protocol.
// Each tool's `definition` follows the OpenAI schema; `execute` runs it locally.

'use strict';

// ───────────────────────────────────────────
// Safe expression evaluator (no eval / new Function)
// Supports: + - * / ^ ( ) and basic math
// ───────────────────────────────────────────
function safeEval(expr) {
  // Tokenize
  const tokens = [];
  const re = /\s*([()+\-*/^]|\d+(?:\.\d+)?|sqrt|sin|cos|tan|log|ln|pi|e)/gi;
  let m;
  while ((m = re.exec(expr)) !== null) tokens.push(m[1].toLowerCase());

  // Recursive descent parser
  let pos = 0;
  const peek = () => tokens[pos];
  const eat = (t) => { if (tokens[pos] !== t) throw new Error(`expected ${t}`); pos++; };

  function parseExpr() {
    let v = parseTerm();
    while (peek() === '+' || peek() === '-') {
      const op = tokens[pos++];
      const rhs = parseTerm();
      v = op === '+' ? v + rhs : v - rhs;
    }
    return v;
  }
  function parseTerm() {
    let v = parsePow();
    while (peek() === '*' || peek() === '/') {
      const op = tokens[pos++];
      const rhs = parsePow();
      v = op === '*' ? v * rhs : v / rhs;
    }
    return v;
  }
  function parsePow() {
    const base = parseUnary();
    if (peek() === '^') { pos++; return Math.pow(base, parsePow()); }
    return base;
  }
  function parseUnary() {
    if (peek() === '-') { pos++; return -parseAtom(); }
    if (peek() === '+') { pos++; return parseAtom(); }
    return parseAtom();
  }
  function parseAtom() {
    const t = peek();
    if (t === '(') { pos++; const v = parseExpr(); eat(')'); return v; }
    if (/^\d+(\.\d+)?$/.test(t)) { pos++; return parseFloat(t); }
    if (t === 'pi') { pos++; return Math.PI; }
    if (t === 'e')  { pos++; return Math.E; }
    if (t === 'sqrt') { pos++; eat('('); const v = parseExpr(); eat(')'); return Math.sqrt(v); }
    if (t === 'sin')  { pos++; eat('('); const v = parseExpr(); eat(')'); return Math.sin(v); }
    if (t === 'cos')  { pos++; eat('('); const v = parseExpr(); eat(')'); return Math.cos(v); }
    if (t === 'tan')  { pos++; eat('('); const v = parseExpr(); eat(')'); return Math.tan(v); }
    if (t === 'log')  { pos++; eat('('); const v = parseExpr(); eat(')'); return Math.log10(v); }
    if (t === 'ln')   { pos++; eat('('); const v = parseExpr(); eat(')'); return Math.log(v); }
    if (t === undefined) throw new Error('unexpected end of expression');
    throw new Error(`unexpected token: ${t}`);
  }

  const result = parseExpr();
  if (pos !== tokens.length) throw new Error('trailing tokens after expression');
  return result;
}

// ───────────────────────────────────────────
// Tool: get_current_time
// ───────────────────────────────────────────
const get_current_time = {
  definition: {
    type: 'function',
    function: {
      name: 'get_current_time',
      description: '返回当前服务器时间（ISO 8601 格式）。当用户问"现在几点"或"今天是几号"时调用。',
      parameters: { type: 'object', properties: {}, required: [] },
    },
  },
  execute: async () => ({ iso: new Date().toISOString(), tz: Intl.DateTimeFormat().resolvedOptions().timeZone }),
};

// ───────────────────────────────────────────
// Tool: calculate
// ───────────────────────────────────────────
const calculate = {
  definition: {
    type: 'function',
    function: {
      name: 'calculate',
      description: '计算数学表达式。支持的运算符：+ - * / ^ ( )，支持的函数：sqrt sin cos tan log ln，常量：pi e。不要用 eval。',
      parameters: {
        type: 'object',
        properties: {
          expression: { type: 'string', description: '数学表达式，例如 (5+3)*2 或 sqrt(16)' },
        },
        required: ['expression'],
      },
    },
  },
  execute: async ({ expression }) => {
    try {
      const value = safeEval(String(expression));
      return { expression, value, ok: true };
    } catch (e) {
      return { expression, ok: false, error: e.message };
    }
  },
};

// ───────────────────────────────────────────
// Tool: search_knowledge_base
// ───────────────────────────────────────────
const kb = require('./knowledge-base.json');

function score(q, entry) {
  const tokens = q.toLowerCase().split(/[\s,。?!,.?!]+/).filter(Boolean);
  let s = 0;
  for (const t of tokens) {
    if (entry.q.toLowerCase().includes(t)) s += 2;
    if (entry.a.toLowerCase().includes(t)) s += 1;
  }
  return s;
}

const search_knowledge_base = {
  definition: {
    type: 'function',
    function: {
      name: 'search_knowledge_base',
      description: '在本地腾讯混元 Hy3 知识库中检索最相关的 Q&A。当用户问到 Hy3 的能力、计费、接入、上下文、多模态、Function Calling 等问题时调用。',
      parameters: {
        type: 'object',
        properties: {
          query: { type: 'string', description: '用户的检索问题' },
          top_k: { type: 'integer', description: '返回前 K 条，默认 3', default: 3 },
        },
        required: ['query'],
      },
    },
  },
  execute: async ({ query, top_k = 3 }) => {
    const ranked = kb
      .map((e) => ({ ...e, _score: score(String(query), e) }))
      .filter((e) => e._score > 0)
      .sort((a, b) => b._score - a._score)
      .slice(0, top_k);
    return { query, hits: ranked.map(({ q, a, _score }) => ({ q, a, score: _score })) };
  },
};

// ───────────────────────────────────────────
// Export
// ───────────────────────────────────────────
module.exports = { get_current_time, calculate, search_knowledge_base, all: [get_current_time, calculate, search_knowledge_base] };
