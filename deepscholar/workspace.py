"""Shared artifact workspace (the FARS coordination pattern).

Every stage reads and writes files here instead of passing hidden state.
This makes each run auditable: you can always answer "what was searched,
what was read, which claim rests on which source".

Layout of one run directory:

  runs/<timestamp>-<slug>/
    README.md            <- 5-minute status summary (always current)
    manifest.json        <- machine-readable run state + stage gates
    brief/
      question.md        <- original question
      clarifications.md  <- Q&A decision record (ADR-style)
      brief.md           <- frozen research brief (the contract input)
    plan/
      plan.json          <- machine-readable research contract
      plan.md            <- human-readable plan
    sources/
      registry.json      <- source registry: id, url, title, hash, status
      raw/<sid>.txt      <- tier 1: raw fetched text
      notes/<sid>.md     <- tier 2: structured per-source note
      survey.md          <- tier 3: synthesized cross-source survey
    report/
      blueprint.json     <- evidence blueprint (claims -> source ids)
      draft.md           <- section-by-section draft
      report.md          <- final long-form report with citations
    audit/
      verification.json  <- citation & claim verification results
      audit.md           <- human-readable integrity audit
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path
from typing import Any

STAGES = ["clarify", "plan", "search", "write", "verify"]


def slugify(text: str, max_len: int = 40) -> str:
    slug = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff]+", "-", text).strip("-").lower()
    return slug[:max_len] or "run"


class Workspace:
    def __init__(self, root: Path, question: str, resume_dir: Path | None = None):
        if resume_dir:
            self.dir = Path(resume_dir)
            if not self.dir.exists():
                raise FileNotFoundError(f"Cannot resume, no such run: {resume_dir}")
        else:
            stamp = time.strftime("%Y%m%d-%H%M%S")
            self.dir = Path(root) / f"{stamp}-{slugify(question)}"
            self.dir.mkdir(parents=True, exist_ok=True)
        for sub in ("brief", "plan", "sources/raw", "sources/notes", "report", "audit"):
            (self.dir / sub).mkdir(parents=True, exist_ok=True)
        if not self.manifest_path.exists():
            self._init_manifest(question)

    # ---------- manifest / stage gates ----------

    @property
    def manifest_path(self) -> Path:
        return self.dir / "manifest.json"

    def _init_manifest(self, question: str) -> None:
        manifest = {
            "question": question,
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "stages": {s: {"status": "pending", "started": None, "finished": None} for s in STAGES},
            "usage": {},
        }
        self.write_json(self.manifest_path, manifest)
        self.write(self.dir / "brief" / "question.md", f"# Research Question\n\n{question}\n")

    def manifest(self) -> dict:
        return json.loads(self.manifest_path.read_text(encoding="utf-8"))

    def stage_status(self, stage: str) -> str:
        return self.manifest()["stages"].get(stage, {}).get("status", "pending")

    def stage_start(self, stage: str) -> None:
        m = self.manifest()
        m["stages"][stage] = {
            "status": "running",
            "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "finished": None,
        }
        self.write_json(self.manifest_path, m)

    def stage_done(self, stage: str, **extra: Any) -> None:
        m = self.manifest()
        m["stages"][stage]["status"] = "done"
        m["stages"][stage]["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        if extra:
            m["stages"][stage]["info"] = extra
        self.write_json(self.manifest_path, m)

    def record_usage(self, usage: dict) -> None:
        m = self.manifest()
        m["usage"] = usage
        self.write_json(self.manifest_path, m)

    # ---------- file helpers ----------

    def write(self, path: Path, content: str) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def read(self, path: Path) -> str:
        return path.read_text(encoding="utf-8")

    def write_json(self, path: Path, obj: Any) -> Path:
        return self.write(path, json.dumps(obj, ensure_ascii=False, indent=2))

    def read_json(self, path: Path) -> Any:
        return json.loads(self.read(path))

    # ---------- source registry (tiered knowledge base) ----------

    @property
    def registry_path(self) -> Path:
        return self.dir / "sources" / "registry.json"

    def registry(self) -> list[dict]:
        if self.registry_path.exists():
            return self.read_json(self.registry_path)
        return []

    def add_source(self, url: str, title: str, snippet: str = "", origin: str = "web") -> dict:
        reg = self.registry()
        for s in reg:
            if s["url"] == url:
                return s
        sid = f"S{len(reg) + 1:03d}"
        entry = {
            "id": sid,
            "url": url,
            "title": title,
            "origin": origin,
            "snippet": snippet[:500],
            "status": "found",  # found -> fetched -> summarized | failed
            "sha256": None,
        }
        reg.append(entry)
        self.write_json(self.registry_path, reg)
        return entry

    def update_source(self, sid: str, **fields: Any) -> None:
        reg = self.registry()
        for s in reg:
            if s["id"] == sid:
                s.update(fields)
        self.write_json(self.registry_path, reg)

    def save_raw(self, sid: str, text: str) -> None:
        self.write(self.dir / "sources" / "raw" / f"{sid}.txt", text)
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
        self.update_source(sid, status="fetched", sha256=digest)

    def raw_text(self, sid: str) -> str | None:
        p = self.dir / "sources" / "raw" / f"{sid}.txt"
        return p.read_text(encoding="utf-8") if p.exists() else None

    def save_note(self, sid: str, note_md: str) -> None:
        self.write(self.dir / "sources" / "notes" / f"{sid}.md", note_md)
        self.update_source(sid, status="summarized")

    def note(self, sid: str) -> str | None:
        p = self.dir / "sources" / "notes" / f"{sid}.md"
        return p.read_text(encoding="utf-8") if p.exists() else None

    def all_notes(self) -> dict[str, str]:
        out = {}
        for s in self.registry():
            n = self.note(s["id"])
            if n:
                out[s["id"]] = n
        return out

    # ---------- run README (5-minute status summary) ----------

    def refresh_readme(self) -> None:
        m = self.manifest()
        reg = self.registry()
        lines = [
            f"# Run: {m['question']}",
            "",
            f"Created: {m['created_at']}",
            "",
            "## Stage status",
            "",
        ]
        for s in STAGES:
            st = m["stages"][s]
            lines.append(f"- **{s}**: {st['status']}" + (f" (finished {st['finished']})" if st.get("finished") else ""))
        lines += [
            "",
            f"## Sources: {len(reg)} registered",
            "",
        ]
        for s in reg[:50]:
            lines.append(f"- `{s['id']}` [{s['status']}] {s['title'][:80]} — {s['url']}")
        lines += [
            "",
            "## Key artifacts",
            "",
            "- `brief/brief.md` — frozen research brief",
            "- `plan/plan.md` — research plan (contract)",
            "- `sources/survey.md` — synthesized survey",
            "- `report/report.md` — final report",
            "- `audit/audit.md` — integrity audit",
        ]
        self.write(self.dir / "README.md", "\n".join(lines) + "\n")
