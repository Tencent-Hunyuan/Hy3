"""DeepScholar Web UI — a zero-dependency (stdlib) front-end.

Run:
    python -m deepscholar.webapp [--config config.yaml] [--port 7860]

Features:
    - submit a research question (runs the full pipeline in a background thread,
      non-interactive: recommended clarification defaults are accepted)
    - live stage progress (polls manifest.json)
    - browse finished runs; read report.md / audit.md rendered as HTML
"""

from __future__ import annotations

import argparse
import html
import json
import re
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .cli import build_llm, load_config
from .stages import stage_clarify, stage_plan, stage_search, stage_verify, stage_write
from .workspace import STAGES, Workspace

_LOCK = threading.Lock()
_ACTIVE: dict[str, dict] = {}  # run dir name -> {"error": str|None}


def _run_pipeline_bg(run_dir: Path, cfg: dict, question: str) -> None:
    name = run_dir.name
    try:
        ws = Workspace(Path("."), "", resume_dir=run_dir)
        llm = build_llm(cfg)
        search_cfg = cfg.get("search", {})
        report_cfg = cfg.get("report", {})
        if ws.stage_status("clarify") != "done":
            stage_clarify(ws, llm, question, interactive=False)
        if ws.stage_status("plan") != "done":
            stage_plan(ws, llm, max_sections=report_cfg.get("max_sections", 8))
        if ws.stage_status("search") != "done":
            stage_search(ws, llm, search_cfg)
        if ws.stage_status("write") != "done":
            stage_write(ws, llm)
        if ws.stage_status("verify") != "done":
            stage_verify(ws, llm)
        ws.record_usage(llm.usage)
        ws.refresh_readme()
        with _LOCK:
            _ACTIVE[name] = {"error": None, "done": True}
    except Exception:  # noqa: BLE001
        with _LOCK:
            _ACTIVE[name] = {"error": traceback.format_exc(), "done": True}


def md_to_html(md: str) -> str:
    """Tiny markdown renderer (headings, bold, code, lists, links). Good enough for reports."""
    out: list[str] = []
    in_list = False
    for line in md.splitlines():
        esc = html.escape(line)
        esc = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", esc)
        esc = re.sub(r"`([^`]+)`", r"<code>\1</code>", esc)
        esc = re.sub(r"&lt;(https?://[^&]+)&gt;", r'<a href="\1">\1</a>', esc)
        m = re.match(r"^(#{1,4})\s+(.*)", esc)
        if m:
            if in_list:
                out.append("</ul>")
                in_list = False
            level = len(m.group(1)) + 1
            out.append(f"<h{level}>{m.group(2)}</h{level}>")
        elif esc.startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{esc[2:]}</li>")
        elif esc.strip() == "":
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append("")
        else:
            out.append(f"<p>{esc}</p>")
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


PAGE = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>DeepScholar</title>
<style>
 body {{ font-family: system-ui, sans-serif; max-width: 900px; margin: 2rem auto; padding: 0 1rem; color: #222; }}
 h1 {{ color: #1a5276; }} a {{ color: #1a5276; }}
 .stage {{ display:inline-block; padding:.2rem .6rem; border-radius:1rem; margin-right:.3rem; font-size:.85rem; }}
 .done {{ background:#d5f5e3; }} .running {{ background:#fdebd0; }} .pending {{ background:#eee; color:#888; }} .failed {{ background:#fadbd8; }}
 textarea {{ width:100%; height:4rem; font-size:1rem; }}
 button {{ padding:.5rem 1.5rem; font-size:1rem; background:#1a5276; color:#fff; border:none; border-radius:.3rem; cursor:pointer; }}
 .card {{ border:1px solid #ddd; border-radius:.5rem; padding:1rem; margin:.8rem 0; }}
 pre {{ background:#f6f8fa; padding:1rem; overflow-x:auto; }}
 code {{ background:#f0f3f5; padding:.1rem .3rem; border-radius:.2rem; }}
</style></head>
<body>
<h1>🔬 DeepScholar</h1>
<p><i>Personal deep-research assistant powered by Hy3 — plan · search · write · cite · verify</i></p>
{body}
</body></html>"""


def make_handler(cfg: dict, runs_root: Path):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, content: str, code: int = 200, ctype: str = "text/html; charset=utf-8"):
            data = content.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):  # quiet
            pass

        # ---------- GET ----------
        def do_GET(self):
            url = urlparse(self.path)
            if url.path == "/":
                return self._send(PAGE.format(body=self._index()))
            if url.path == "/api/status":
                name = parse_qs(url.query).get("run", [""])[0]
                return self._api_status(name)
            m = re.match(r"^/run/([^/]+)/?$", url.path)
            if m:
                return self._send(PAGE.format(body=self._run_page(m.group(1))))
            m = re.match(r"^/run/([^/]+)/(report|audit|readme|plan|survey)$", url.path)
            if m:
                return self._send(PAGE.format(body=self._doc_page(m.group(1), m.group(2))))
            return self._send("<p>Not found</p>", 404)

        # ---------- POST ----------
        def do_POST(self):
            url = urlparse(self.path)
            if url.path == "/research":
                length = int(self.headers.get("Content-Length", 0))
                form = parse_qs(self.rfile.read(length).decode("utf-8"))
                question = form.get("question", [""])[0].strip()
                if not question:
                    return self._send(PAGE.format(body="<p>Empty question.</p><a href='/'>back</a>"))
                ws = Workspace(runs_root, question)
                with _LOCK:
                    _ACTIVE[ws.dir.name] = {"error": None, "done": False}
                t = threading.Thread(target=_run_pipeline_bg, args=(ws.dir, cfg, question), daemon=True)
                t.start()
                self.send_response(303)
                self.send_header("Location", f"/run/{ws.dir.name}")
                self.end_headers()
                return None
            return self._send("<p>Not found</p>", 404)

        # ---------- pages ----------
        def _index(self) -> str:
            runs = sorted([p for p in runs_root.glob("*") if (p / "manifest.json").exists()], reverse=True)
            cards = []
            for r in runs[:30]:
                try:
                    m = json.loads((r / "manifest.json").read_text(encoding="utf-8"))
                except Exception:  # noqa: BLE001
                    continue
                badges = "".join(
                    f'<span class="stage {m["stages"][s]["status"]}">{s}</span>' for s in STAGES
                )
                cards.append(
                    f'<div class="card"><a href="/run/{r.name}"><b>{html.escape(m["question"][:100])}</b></a>'
                    f"<br>{badges}</div>"
                )
            return (
                '<form method="post" action="/research">'
                '<textarea name="question" placeholder="Ask a research question…"></textarea><br>'
                "<button>Start deep research</button> "
                "<small>(runs all 5 stages; recommended clarification defaults are auto-accepted)</small>"
                "</form><h2>Runs</h2>" + ("\n".join(cards) or "<p><i>No runs yet.</i></p>")
            )

        def _run_page(self, name: str) -> str:
            run_dir = runs_root / name
            if not (run_dir / "manifest.json").exists():
                return "<p>Run not found.</p>"
            m = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
            badges = "".join(f'<span class="stage {m["stages"][s]["status"]}">{s}</span>' for s in STAGES)
            with _LOCK:
                err = _ACTIVE.get(name, {}).get("error")
            links = []
            for label, key, rel in [
                ("📋 Plan", "plan", "plan/plan.md"),
                ("📚 Survey", "survey", "sources/survey.md"),
                ("📄 Report", "report", "report/report.md"),
                ("🛡️ Audit", "audit", "audit/audit.md"),
                ("ℹ️ Run README", "readme", "README.md"),
            ]:
                if (run_dir / rel).exists():
                    links.append(f'<a href="/run/{name}/{key}">{label}</a>')
            body = (
                f"<p><a href='/'>&larr; all runs</a></p><h2>{html.escape(m['question'])}</h2>"
                f"<p>{badges}</p><p>{' · '.join(links)}</p>"
            )
            if err:
                body += f"<h3>Error</h3><pre>{html.escape(err)}</pre>"
            running = any(m["stages"][s]["status"] == "running" for s in STAGES) or not all(
                m["stages"][s]["status"] == "done" for s in STAGES
            )
            if running and not err:
                body += (
                    "<p><i>Working… this page auto-refreshes.</i></p>"
                    "<script>setTimeout(()=>location.reload(), 5000)</script>"
                )
            if m.get("usage"):
                body += f"<p><small>LLM usage: {html.escape(json.dumps(m['usage']))}</small></p>"
            return body

        def _doc_page(self, name: str, key: str) -> str:
            rel = {
                "plan": "plan/plan.md",
                "survey": "sources/survey.md",
                "report": "report/report.md",
                "audit": "audit/audit.md",
                "readme": "README.md",
            }[key]
            p = runs_root / name / rel
            if not p.exists():
                return "<p>Not ready yet.</p>"
            return f"<p><a href='/run/{name}'>&larr; back to run</a></p>" + md_to_html(
                p.read_text(encoding="utf-8")
            )

        def _api_status(self, name: str):
            p = runs_root / name / "manifest.json"
            if not p.exists():
                return self._send('{"error": "not found"}', 404, "application/json")
            return self._send(p.read_text(encoding="utf-8"), 200, "application/json")

    return Handler


def main() -> None:
    ap = argparse.ArgumentParser(prog="deepscholar-web")
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--port", type=int, default=7860)
    args = ap.parse_args()
    cfg = load_config(args.config)
    runs_root = Path(cfg.get("workspace", {}).get("root", "runs"))
    runs_root.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(cfg, runs_root))
    print(f"DeepScholar Web UI: http://127.0.0.1:{args.port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
