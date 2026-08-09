"""
Translation + Tone Rewriter (纯标准库版)

只使用 Python 标准库（http.server / urllib），无需安装任何第三方包。

功能：
- 输入框：原文
- 语言选择器：中 / 英 / 日 / 韩 等
- 语气选择器：正式 / 随意 / 幽默 / 严肃 等
- 输出框：翻译 + 语气重写后的结果

运行方式：
    python app.py
然后浏览器打开 http://localhost:7860

说明：
- 默认使用内置的「本地翻译 + 语气模板」做演示（无需网络 / API）。
- 如果你想接真实大模型，可在页面勾选「使用外部接口」并填写 URL / Key。
  该调用使用标准库 urllib 完成，仍然不依赖 openai 等第三方包。
"""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Optional
from urllib.parse import parse_qs, urlparse
import urllib.request

HOST = "0.0.0.0"
PORT = 7860

# ---------------------------------------------------------------------------
# 可选语言与语气
# ---------------------------------------------------------------------------
LANGUAGES = ["中文", "英语", "日语", "韩语", "法语", "德语", "西班牙语", "俄语"]
TONES = ["正式", "随意", "幽默", "严肃", "亲切", "商务", "文艺"]

# 语气前缀模板（用于本地重写演示）
TONE_PREFIX = {
    "正式": "【正式】",
    "随意": "【随意】嘿，",
    "幽默": "【幽默】笑一个～",
    "严肃": "【严肃】请注意：",
    "亲切": "【亲切】亲爱的，",
    "商务": "【商务】敬启者：",
    "文艺": "【文艺】如风般，",
}

# 极简演示词典：英 -> 中。仅用于证明流程跑通，覆盖常见词。
# 真实项目可在此扩展，或改用外部接口。
EN2ZH = {
    "hello": "你好", "world": "世界", "good": "好", "morning": "早晨",
    "thank": "谢谢", "you": "你", "friend": "朋友", "love": "爱",
    "book": "书", "water": "水", "food": "食物", "happy": "开心",
    "name": "名字", "time": "时间", "day": "天", "house": "房子",
    "cat": "猫", "dog": "狗", "sun": "太阳", "moon": "月亮",
}

ZH2EN = {v: k for k, v in EN2ZH.items()}


def detect_is_chinese(text: str) -> bool:
    return any("一" <= ch <= "鿿" for ch in text)


def local_translate(text: str, target: str) -> str:
    """极简本地翻译（演示用，仅做词表替换 + 回显）。

    仅覆盖「中文 <-> 英语」词表级转换；其它语言或同语言时回显原文。
    """
    is_zh = detect_is_chinese(text)

    if target == "中文" and not is_zh:
        words = text.lower().split()
        return " ".join(EN2ZH.get(w.strip(".,!?;:'\""), w) for w in words)

    if target == "英语" and is_zh:
        out = text
        for zh, en in ZH2EN.items():
            out = out.replace(zh, en + " ")
        return out.strip()

    # 目标语言与原文语言一致（或本地无词表）：不翻译，原样返回
    if (target == "中文" and is_zh) or (target == "英语" and not is_zh):
        return text
    return f"[{target}演示] {text}"


def apply_tone(text: str, tone: str) -> str:
    prefix = TONE_PREFIX.get(tone, f"【{tone}】")
    return prefix + text


def call_external_api(text: str, target: str, tone: str, url: str, api_key: str) -> str:
    """用标准库 urllib 调用一个 OpenAI 兼容的 Chat Completions 接口。"""
    system = (
        f"你是一位翻译与文案专家，请将下面的内容翻译成「{target}」，"
        f"并按「{tone}」的语气重写。只输出结果，不要解释。"
    )
    payload = {
        "model": "gpt-4o-mini",
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": text},
        ],
        "temperature": 0.8,
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    if api_key:
        req.add_header("Authorization", f"Bearer {api_key}")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            return body["choices"][0]["message"]["content"].strip()
    except Exception as exc:  # noqa: BLE001
        return f"外部接口调用失败：{exc}"


def rewrite(text: str, target: str, tone: str, use_api: bool, api_url: str, api_key: str) -> str:
    if not text or not text.strip():
        return "请先输入原文。"
    if use_api and api_url:
        return call_external_api(text, target, tone, api_url, api_key)
    translated = local_translate(text, target)
    return apply_tone(translated, tone)


# ---------------------------------------------------------------------------
# 前端页面（HTML + 原生 JS，POST 到 /api）
# ---------------------------------------------------------------------------
PAGE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>翻译 + 语气重写</title>
<style>
  :root {{ --bg:#f5f7fa; --card:#fff; --primary:#4f46e5; --border:#e5e7eb; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:system-ui,"Microsoft YaHei",sans-serif; background:var(--bg); color:#1f2937; }}
  .wrap {{ max-width:960px; margin:0 auto; padding:24px; }}
  h1 {{ font-size:22px; margin:0 0 4px; }}
  .sub {{ color:#6b7280; margin:0 0 20px; font-size:14px; }}
  .grid {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; }}
  @media (max-width:720px) {{ .grid {{ grid-template-columns:1fr; }} }}
  .card {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:16px; }}
  label {{ display:block; font-size:13px; font-weight:600; margin:12px 0 6px; }}
  textarea, select, input[type=text] {{
    width:100%; padding:10px; border:1px solid var(--border); border-radius:8px;
    font-size:14px; font-family:inherit; background:#fff; color:#1f2937;
  }}
  textarea {{ resize:vertical; min-height:160px; }}
  .row {{ display:flex; gap:12px; }}
  .row > div {{ flex:1; }}
  button {{ margin-top:16px; width:100%; padding:12px; border:0; border-radius:8px;
    background:var(--primary); color:#fff; font-size:15px; font-weight:600; cursor:pointer; }}
  button:hover {{ opacity:.92; }}
  .hint {{ font-size:12px; color:#6b7280; margin-top:10px; }}
  .adv {{ margin-top:12px; font-size:13px; color:#374151; }}
  .adv summary {{ cursor:pointer; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>🌐 翻译 + 语气重写</h1>
  <p class="sub">输入原文，选择目标语言与语气，一键获得翻译并润色后的文案。</p>
  <div class="grid">
    <div class="card">
      <label for="text">原文</label>
      <textarea id="text" placeholder="在这里输入要翻译 / 重写的原文…"></textarea>
      <div class="row">
        <div>
          <label for="lang">目标语言</label>
          <select id="lang">{lang_options}</select>
        </div>
        <div>
          <label for="tone">语气</label>
          <select id="tone">{tone_options}</select>
        </div>
      </div>
      <button id="run">翻译并重写</button>
      <details class="adv">
        <summary>⚙️ 高级设置（可选外部接口）</summary>
        <label><input type="checkbox" id="useApi"> 使用外部接口（OpenAI 兼容）</label>
        <label for="apiUrl">接口地址</label>
        <input type="text" id="apiUrl" placeholder="https://api.openai.com/v1/chat/completions">
        <label for="apiKey">API Key</label>
        <input type="text" id="apiKey" placeholder="sk-...">
        <p class="hint">不勾选时使用内置本地演示逻辑（无需网络）。</p>
      </details>
    </div>
    <div class="card">
      <label for="out">结果（翻译 + 语气重写）</label>
      <textarea id="out" readonly placeholder="结果将显示在这里…"></textarea>
      <p class="hint">本地演示为词表级翻译，仅用于验证流程；如需高质量翻译，请配置外部接口。</p>
    </div>
  </div>
</div>
<script>
  const $ = id => document.getElementById(id);
  $("run").onclick = async () => {{
    const out = $("out");
    out.value = "处理中…";
    const body = new URLSearchParams({{
      text: $("text").value,
      lang: $("lang").value,
      tone: $("tone").value,
      useApi: $("useApi").checked ? "1" : "0",
      apiUrl: $("apiUrl").value,
      apiKey: $("apiKey").value,
    }});
    try {{
      const r = await fetch("/api", {{ method:"POST", body }});
      const data = await r.json();
      out.value = data.result;
    }} catch (e) {{
      out.value = "请求失败：" + e;
    }}
  }};
  $("text").addEventListener("keydown", e => {{
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") $("run").click();
  }});
</script>
</body>
</html>"""


def render_page() -> str:
    lang_options = "".join(
        f'<option value="{l}"{" selected" if l == "英语" else ""}>{l}</option>' for l in LANGUAGES
    )
    tone_options = "".join(
        f'<option value="{t}"{" selected" if t == "正式" else ""}>{t}</option>' for t in TONES
    )
    return PAGE.format(lang_options=lang_options, tone_options=tone_options)


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, body: str, ctype: str = "text/html; charset=utf-8"):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if urlparse(self.path).path in ("/", "/index.html"):
            self._send(200, render_page())
        else:
            self._send(404, "Not Found")

    def do_POST(self):
        if urlparse(self.path).path != "/api":
            self._send(404, "Not Found")
            return
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode("utf-8")
        params = parse_qs(raw)
        get = lambda k: params.get(k, [""])[0]

        text = get("text")
        lang = get("lang") or "英语"
        tone = get("tone") or "正式"
        use_api = get("useApi") == "1"
        api_url = get("apiUrl")
        api_key = get("apiKey")

        result = rewrite(text, lang, tone, use_api, api_url, api_key)
        self._send(200, json.dumps({"result": result}, ensure_ascii=False),
                   ctype="application/json; charset=utf-8")

    def log_message(self, format, *args):  # 静默日志
        return


def main():
    server = HTTPServer((HOST, PORT), Handler)
    print(f"翻译 + 语气重写 已启动： http://localhost:{PORT}")
    print("按 Ctrl+C 停止。")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")
        server.server_close()


if __name__ == "__main__":
    main()
