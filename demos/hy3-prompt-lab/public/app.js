// public/app.js
// Browser-side logic for Hy3 Prompt Lab.

'use strict';

const $ = (s) => document.querySelector(s);
const messagesEl = $('#messages');
const inputEl = $('#input');
const sendBtn = $('#btnSend');
const stopBtn = $('#btnStop');
const clearBtn = $('#btnClear');
const exportBtn = $('#btnExport');
const modelEl = $('#model');
const compareEl = $('#compareModel');
const toolEl = $('#toolMode');
const tempEl = $('#temperature');
const maxEl = $('#maxTokens');
const traceEl = $('#trace');
const statusDot = $('#statusDot');

// ───────────────────────────────────────────
// State
// ───────────────────────────────────────────
let messages = []; // { role, content, meta? }
let abortCtrl = null;
let systemPromptAdded = false;

// ───────────────────────────────────────────
// Preset definitions
// ───────────────────────────────────────────
const PRESETS = {
  'long-article': {
    system: '你是一位资深科技媒体作者，擅长写结构清晰的中文长文。',
    user: '请围绕"腾讯混元 Hy3 的工程实践"写一篇 1500-2000 字的中文长文，要求：(1) 开头引出大模型普惠的痛点；(2) 主体从推理、Agent、工具调用、长文生成四个能力展开；(3) 给出 3 个真实使用场景；(4) 结尾给出对开发者的建议。用 markdown 排版，## 二级标题分节。',
    tools: 'none',
    temperature: 0.8,
    max_tokens: 3000,
  },
  'code-review': {
    system: '你是一位严格的资深代码审查员。',
    user: '请审查下面这段 Python 代码，给出问题清单和修改建议：\n\n```python\ndef fetch_users(user_ids):\n    users = []\n    for uid in user_ids:\n        u = db.query("SELECT * FROM users WHERE id = %s" % uid)\n        users.append(u)\n    return users\n\ndef process(data):\n    for i in range(len(data)):\n        if data[i]["status"] == "active":\n            send_email(data[i]["email"], "Hello", "<h1>Hi</h1>")\n```',
    tools: 'none',
    temperature: 0.3,
    max_tokens: 1500,
  },
  'contract-risk': {
    system: '你是一名企业法务助理。',
    user: '请阅读下面合同片段，提取 3-5 条风险点，每条格式：\n【风险点】xxx\n【依据】xxx\n【建议】xxx\n\n合同文本：\n甲方（采购方）：A 公司\n乙方（供应方）：B 公司\n1. 交货期：合同签订后 90 个自然日内。\n2. 付款方式：合同签订后预付 30%，验收合格后付 60%，质保期满付 10%。\n3. 验收标准：以甲方书面确认为准。\n4. 违约金：任何一方违约，违约金为合同总额的 5%。\n5. 争议解决：双方协商不成时，提交 B 公司所在地法院诉讼解决。',
    tools: 'none',
    temperature: 0.4,
    max_tokens: 1500,
  },
  'sql-gen': {
    system: '你是一名 SQL 专家。',
    user: '请基于下面的 schema 生成 3 条 SQL：\n1) 查询 2025 年每个用户的总订单金额（按金额降序）\n2) 查询连续 3 个月都有消费的用户\n3) 查询每个商品分类下销售额 Top3 的商品\n\n```sql\nCREATE TABLE users (id INT PRIMARY KEY, name VARCHAR(50), created_at DATETIME);\nCREATE TABLE orders (id INT PRIMARY KEY, user_id INT, amount DECIMAL(10,2), created_at DATETIME, product_id INT);\nCREATE TABLE products (id INT PRIMARY KEY, name VARCHAR(100), category VARCHAR(50));\n```',
    tools: 'none',
    temperature: 0.2,
    max_tokens: 1500,
  },
  'agent-calc': {
    system: '你是一个会调工具的数学助手。',
    user: '请计算 5 的阶乘加上 12 的平方是多少？',
    tools: 'calculate',
    temperature: 0,
    max_tokens: 600,
  },
  'agent-time': {
    system: '你是一个会调工具的助手。',
    user: '现在北京时间是几点？',
    tools: 'get_current_time',
    temperature: 0,
    max_tokens: 400,
  },
  'agent-kb': {
    system: '你是一个会调工具的腾讯混元助手。',
    user: 'Hy3 怎么计费？',
    tools: 'search_knowledge_base',
    temperature: 0,
    max_tokens: 600,
  },
  'agent-multi': {
    system: '你是一个会调多个工具的助手。',
    user: '请告诉我：现在几点？123 乘 456 等于多少？Hy3 怎么接入 Cursor？',
    tools: 'auto',
    temperature: 0,
    max_tokens: 1200,
  },
  'translate': {
    system: '你是一名专业中英互译译员。',
    user: '请把下面这段话翻译成英文，再把回译结果用中文呈现，最后点评翻译质量：\n\n"在大模型时代，模型即产品。但仅有模型不够，还需要工程化、工具链、Agent 编排和场景化能力——这正是腾讯混元 Hy3 强调的四个支柱。"',
    tools: 'none',
    temperature: 0.5,
    max_tokens: 1000,
  },
  'marketing': {
    system: '你是一名营销文案高手。',
    user: '为一款"面向开发者的腾讯混元 Hy3 接入套件"写 3 句不同风格的宣传语：(1) 技术感 (2) 极客幽默 (3) 商务稳重。',
    tools: 'none',
    temperature: 0.9,
    max_tokens: 600,
  },
  'story': {
    system: '你是一位儿童文学作家。',
    user: '写一个 300 字的中文短篇故事，主角是一个会写代码的小老虎。要求结尾温暖。',
    tools: 'none',
    temperature: 0.9,
    max_tokens: 800,
  },
};

// ───────────────────────────────────────────
// Init
// ───────────────────────────────────────────
(async function init() {
  renderEmpty();
  try {
    const res = await fetch('/api/models');
    const cfg = await res.json();
    if (!cfg.configured) {
      setStatus('yellow', '未配置 API Key');
      addSystemMessage('⚠️ 未检测到 HY3_API_KEY。请在服务器 .env 中配置后重启。');
    } else {
      setStatus('green', '已就绪');
    }
    modelEl.innerHTML = cfg.variants.map((v) => `<option value="${v.id}">${v.label}</option>`).join('');
    compareEl.innerHTML = '<option value="">关</option>' + cfg.variants.map((v) => `<option value="${v.id}">${v.label}</option>`).join('');
    modelEl.value = cfg.default;
  } catch (e) {
    setStatus('red', '后端无响应');
  }
})();

function setStatus(color, title) {
  statusDot.className = 'dot dot-' + color;
  statusDot.title = title;
}

function addSystemMessage(text) {
  const div = document.createElement('div');
  div.className = 'msg system';
  div.innerHTML = `<span class="avatar">⚙️</span><div class="bubble">${escapeHtml(text)}</div>`;
  messagesEl.appendChild(div);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function renderEmpty() {
  messagesEl.innerHTML = `
    <div class="empty">
      <div class="emoji">🐯</div>
      <div>开始你的第一次 Hy3 对话</div>
      <div style="font-size:12px;margin-top:4px;">或者从右侧选一个 Preset</div>
    </div>`;
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

// ───────────────────────────────────────────
// Send a chat (with optional comparison)
// ───────────────────────────────────────────
async function send() {
  const text = inputEl.value.trim();
  if (!text) return;
  inputEl.value = '';
  const useMsg = { role: 'user', content: text };
  messages.push(useMsg);
  appendUserBubble(text);
  await streamOnce({ ...buildBaseRequest(), messages: messages.slice() });
}

function buildBaseRequest() {
  return {
    model: modelEl.value,
    temperature: Number(tempEl.value) || 0.7,
    max_tokens: Number(maxEl.value) || 1024,
    use_tools: toolEl.value,
  };
}

async function streamOnce(req) {
  sendBtn.disabled = true; stopBtn.disabled = false;
  const aBubble = appendAssistantBubble('streaming');
  abortCtrl = new AbortController();

  let finalText = '';
  let toolTrace = [];
  try {
    const resp = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(req),
      signal: abortCtrl.signal,
    });
    if (!resp.ok) {
      const err = await resp.text();
      aBubble.textContent = `❌ HTTP ${resp.status}: ${err.slice(0, 300)}`;
      aBubble.classList.remove('streaming');
      return;
    }
    const reader = resp.body.getReader();
    const decoder = new TextDecoder();
    let buf = '';
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += decoder.decode(value, { stream: true });
      const lines = buf.split('\n');
      buf = lines.pop() || '';
      for (const line of lines) {
        const t = line.trim();
        if (!t.startsWith('data:')) continue;
        const payload = t.slice(5).trim();
        if (payload === '') continue;
        let evt = 'message', data = payload;
        // SSE: lines are "event: xxx" and "data: yyy", separated by blank line
        // But the server writes "event: xxx\ndata: yyy\n\n" which we joined
        // Simplification: parse as JSON; server writes "event: ..." in the data field if not strict
        try {
          const obj = JSON.parse(payload);
          if (obj.delta !== undefined) {
            finalText += obj.delta;
            aBubble.textContent = finalText;
            messagesEl.scrollTop = messagesEl.scrollHeight;
          } else if (obj.name !== undefined) {
            toolTrace.push(obj);
            appendTrace(`🔧 tool: ${obj.name}\n   args: ${JSON.stringify(obj.args)}\n   result: ${JSON.stringify(obj.result).slice(0, 200)}`);
          } else if (obj.usage !== undefined) {
            appendTrace(`✅ done · usage: ${JSON.stringify(obj.usage)}`);
          } else if (obj.message !== undefined) {
            aBubble.textContent = `❌ ${obj.message}`;
          }
        } catch (_) {}
      }
    }
  } catch (e) {
    if (e.name !== 'AbortError') {
      aBubble.textContent += `\n\n[error: ${e.message}]`;
    }
  } finally {
    aBubble.classList.remove('streaming');
    sendBtn.disabled = false; stopBtn.disabled = true; abortCtrl = null;
  }

  if (finalText) {
    messages.push({ role: 'assistant', content: finalText });
  }
  return finalText;
}

function appendUserBubble(text) {
  const div = document.createElement('div');
  div.className = 'msg user';
  div.innerHTML = `<span class="avatar">👤</span><div class="bubble">${escapeHtml(text)}</div>`;
  messagesEl.appendChild(div);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function appendAssistantBubble(cls = '') {
  const div = document.createElement('div');
  div.className = 'msg assistant' + (cls ? ' ' + cls : '');
  div.innerHTML = `<span class="avatar">🐯</span><div class="bubble"></div>`;
  messagesEl.appendChild(div);
  const bubble = div.querySelector('.bubble');
  messagesEl.scrollTop = messagesEl.scrollHeight;
  return bubble;
}

function appendTrace(text) {
  const ts = new Date().toLocaleTimeString();
  traceEl.textContent = `[${ts}] ${text}\n` + traceEl.textContent;
}

// ───────────────────────────────────────────
// Wire up
// ───────────────────────────────────────────
sendBtn.addEventListener('click', send);
stopBtn.addEventListener('click', () => abortCtrl && abortCtrl.abort());
inputEl.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    send();
  }
});
clearBtn.addEventListener('click', () => {
  messages = [];
  renderEmpty();
  traceEl.textContent = '已清空。';
});
exportBtn.addEventListener('click', () => {
  const blob = new Blob([JSON.stringify(messages, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `hy3-conversation-${Date.now()}.json`;
  a.click();
  URL.revokeObjectURL(url);
});

document.querySelectorAll('.chip').forEach((c) => {
  c.addEventListener('click', () => {
    const name = c.dataset.preset;
    const p = PRESETS[name];
    if (!p) return;
    tempEl.value = p.temperature ?? 0.7;
    maxEl.value = p.max_tokens ?? 1024;
    toolEl.value = p.tools ?? 'auto';

    const sysMsg = { role: 'system', content: p.system };
    const usrMsg = { role: 'user', content: p.user };
    messages = [sysMsg, usrMsg];
    messagesEl.innerHTML = '';
    appendUserBubble(p.user);
    const aBubble = appendAssistantBubble('streaming');
    streamOnce({
      ...buildBaseRequest(),
      temperature: p.temperature ?? 0.7,
      max_tokens: p.max_tokens ?? 1024,
      use_tools: p.tools ?? 'auto',
      messages,
    });
  });
});
