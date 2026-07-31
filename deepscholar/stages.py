"""The five pipeline stages. Each stage:
  - reads its inputs from the workspace,
  - calls Hy3 with a stage-appropriate reasoning effort,
  - writes artifacts back to the workspace,
  - marks itself done in the manifest (a stage gate).

This mirrors FARS's stage/boundary-check design at personal-assistant scale.
"""

from __future__ import annotations

import re
import sys
from typing import Callable

from rich.console import Console

from . import prompts
from .llm import LLMClient
from .search_tools import SearchHit, arxiv_search, fetch_page, web_search
from .workspace import Workspace

console = Console()


# --------------------------------------------------------------------------
# Stage 1: Clarify (bounded grill-me loop -> frozen brief)
# --------------------------------------------------------------------------

def stage_clarify(
    ws: Workspace,
    llm: LLMClient,
    question: str,
    interactive: bool = True,
    max_questions: int = 5,
    input_fn: Callable[[str], str] = input,
) -> str:
    ws.stage_start("clarify")
    sysmsg = prompts.CLARIFY_SYSTEM.format(max_questions=max_questions)
    data = llm.chat_json(
        [
            {"role": "system", "content": sysmsg},
            {"role": "user", "content": question},
        ],
        stage="clarify",
    )
    questions = data.get("questions", [])[:max_questions]

    decisions = []
    for q in questions:
        rec = q.get("recommended", "")
        if interactive and sys.stdin.isatty():
            console.print(f"\n[bold cyan]{q['id']}[/]: {q['question']}")
            console.print(f"  [dim]why: {q.get('why_it_matters', '')}[/]")
            console.print(f"  [green]recommended:[/] {rec}")
            ans = input_fn("  your answer (empty = accept recommended): ").strip()
        else:
            ans = ""
        decisions.append({"id": q["id"], "question": q["question"], "answer": ans or rec})

    # ADR-style decision record
    adr = ["# Clarification Decisions", ""]
    for d in decisions:
        adr += [f"## {d['id']}: {d['question']}", "", f"**Decision:** {d['answer']}", ""]
    if not decisions:
        adr += ["_No clarification needed; question was fully specified._", ""]
    ws.write(ws.dir / "brief" / "clarifications.md", "\n".join(adr))

    # Freeze the brief
    decisions_text = "\n".join(f"- {d['question']} -> {d['answer']}" for d in decisions) or "(none)"
    brief = llm.chat(
        [
            {"role": "system", "content": prompts.BRIEF_SYSTEM},
            {
                "role": "user",
                "content": f"Original question:\n{question}\n\nClarification decisions:\n{decisions_text}",
            },
        ],
        stage="clarify",
    )
    ws.write(ws.dir / "brief" / "brief.md", brief)
    ws.stage_done("clarify", questions_asked=len(decisions))
    ws.refresh_readme()
    return brief


# --------------------------------------------------------------------------
# Stage 2: Plan (research contract)
# --------------------------------------------------------------------------

def stage_plan(ws: Workspace, llm: LLMClient, max_sections: int = 8) -> dict:
    ws.stage_start("plan")
    brief = ws.read(ws.dir / "brief" / "brief.md")
    plan = llm.chat_json(
        [
            {"role": "system", "content": prompts.PLAN_SYSTEM.replace("{max_sections}", str(max_sections))},
            {"role": "user", "content": brief},
        ],
        stage="plan",
    )
    # boundary check: minimal structure validation, one retry with feedback
    if not _plan_valid(plan):
        plan = llm.chat_json(
            [
                {"role": "system", "content": prompts.PLAN_SYSTEM.replace("{max_sections}", str(max_sections))},
                {
                    "role": "user",
                    "content": brief
                    + "\n\nYour previous plan was structurally invalid (missing sections/queries). "
                    "Return valid JSON exactly per schema.",
                },
            ],
            stage="plan",
        )
        if not _plan_valid(plan):
            raise RuntimeError("Planning stage failed boundary check twice.")

    ws.write_json(ws.dir / "plan" / "plan.json", plan)

    md = [f"# Research Plan: {plan.get('title', '')}", ""]
    for sec in plan["sections"]:
        md += [f"## {sec['id']}: {sec['heading']}", "", f"**Goal:** {sec['goal']}", "", "**Queries:**"]
        md += [f"- `{q['engine']}`: {q['q']}" for q in sec.get("queries", [])]
        md += [""]
    md += [f"**Stop criteria:** {plan.get('stop_criteria', '')}", ""]
    ws.write(ws.dir / "plan" / "plan.md", "\n".join(md))
    ws.stage_done("plan", sections=len(plan["sections"]))
    ws.refresh_readme()
    return plan


def _plan_valid(plan: dict) -> bool:
    secs = plan.get("sections")
    if not isinstance(secs, list) or not secs:
        return False
    for s in secs:
        if not s.get("heading") or not s.get("queries"):
            return False
    return True


# --------------------------------------------------------------------------
# Stage 3: Search (retrieve -> tiered knowledge base: raw / notes / survey)
# --------------------------------------------------------------------------

def stage_search(
    ws: Workspace,
    llm: LLMClient,
    search_cfg: dict,
    max_sources: int = 20,
) -> None:
    ws.stage_start("search")
    plan = ws.read_json(ws.dir / "plan" / "plan.json")

    # 1) run all queries, register hits
    for sec in plan["sections"]:
        for q in sec.get("queries", []):
            engine, query = q.get("engine", "web"), q["q"]
            try:
                if engine == "arxiv":
                    hits = arxiv_search(query, max_results=search_cfg.get("arxiv_max_results", 25) // 3 or 5)
                else:
                    hits = web_search(
                        query,
                        search_cfg.get("searxng_url", ""),
                        max_results=search_cfg.get("web_max_results", 10),
                    )
            except Exception as e:  # noqa: BLE001
                console.print(f"[yellow]search failed[/] ({engine}: {query}): {e}")
                continue
            for h in hits:
                ws.add_source(h.url, h.title, h.snippet, origin=h.origin)
            console.print(f"[dim]{engine}[/] '{query}' -> {len(hits)} hits")

    # 2) triage: let the model pick the most relevant sources to actually read
    registry = ws.registry()
    if not registry:
        raise RuntimeError("Search produced no sources; check network / searxng_url config.")
    brief = ws.read(ws.dir / "brief" / "brief.md")
    listing = "\n".join(f"{s['id']}: {s['title']} | {s['snippet'][:200]}" for s in registry)
    triage = llm.chat_json(
        [
            {
                "role": "system",
                "content": (
                    "Select the most relevant sources for the research brief. "
                    f"Return JSON {{\"selected\": [\"S001\", ...]}} with at most {max_sources} ids, "
                    "ordered by importance. Prefer primary sources and diversity of perspective."
                ),
            },
            {"role": "user", "content": f"BRIEF:\n{brief}\n\nCANDIDATES:\n{listing}"},
        ],
        stage="summarize",
    )
    selected = [sid for sid in triage.get("selected", []) if any(s["id"] == sid for s in registry)]
    selected = selected[:max_sources] or [s["id"] for s in registry[:max_sources]]

    # 3) fetch + per-source structured notes (tier 1 + tier 2)
    by_id = {s["id"]: s for s in registry}
    fetched = 0
    for sid in selected:
        src = by_id[sid]
        try:
            text = fetch_page(
                src["url"],
                timeout=search_cfg.get("fetch_timeout", 30),
                max_chars=search_cfg.get("max_fulltext_chars", 40000),
            )
            ws.save_raw(sid, text)
            fetched += 1
        except Exception as e:  # noqa: BLE001
            ws.update_source(sid, status="failed")
            console.print(f"[yellow]fetch failed[/] {sid}: {e}")
            continue
        note_sys = prompts.NOTE_SYSTEM.format(title=src["title"], sid=sid, url=src["url"])
        note = llm.chat(
            [
                {"role": "system", "content": note_sys},
                {"role": "user", "content": text},
            ],
            stage="summarize",
            max_tokens=2048,
        )
        ws.save_note(sid, note)
        console.print(f"[green]note[/] {sid}: {src['title'][:70]}")

    if fetched == 0:
        raise RuntimeError("No source could be fetched; aborting before writing.")

    # 4) cross-source survey (tier 3)
    notes = ws.all_notes()
    notes_blob = "\n\n---\n\n".join(notes.values())
    survey = llm.chat(
        [
            {"role": "system", "content": prompts.SURVEY_SYSTEM},
            {"role": "user", "content": f"BRIEF:\n{brief}\n\nNOTES:\n{notes_blob}"},
        ],
        stage="survey",
        max_tokens=8192,
    )
    ws.write(ws.dir / "sources" / "survey.md", survey)
    ws.stage_done("search", sources_found=len(registry), sources_read=len(notes))
    ws.refresh_readme()


# --------------------------------------------------------------------------
# Stage 4: Write (evidence blueprint -> sections -> polish -> references)
# --------------------------------------------------------------------------

def stage_write(ws: Workspace, llm: LLMClient) -> str:
    ws.stage_start("write")
    brief = ws.read(ws.dir / "brief" / "brief.md")
    plan = ws.read_json(ws.dir / "plan" / "plan.json")
    survey = ws.read(ws.dir / "sources" / "survey.md")
    notes = ws.all_notes()
    notes_blob = "\n\n---\n\n".join(notes.values())

    # 4a) evidence blueprint before prose
    blueprint = llm.chat_json(
        [
            {"role": "system", "content": prompts.BLUEPRINT_SYSTEM},
            {
                "role": "user",
                "content": (
                    f"BRIEF:\n{brief}\n\nPLANNED SECTIONS:\n"
                    + "\n".join(f"{s['id']}: {s['heading']} — {s['goal']}" for s in plan["sections"])
                    + f"\n\nSURVEY:\n{survey}"
                ),
            },
        ],
        stage="write",
    )
    ws.write_json(ws.dir / "report" / "blueprint.json", blueprint)

    # 4b) draft section by section
    lang = plan.get("language", "en")
    sections_md = [f"# {plan.get('title', 'Research Report')}", ""]
    for bp_sec in blueprint.get("sections", []):
        claims_txt = "\n".join(
            f"- {c['text']} (sources: {', '.join(c.get('sources', [])) or 'analysis'})"
            for c in bp_sec.get("claims", [])
        )
        relevant_sids = sorted({sid for c in bp_sec.get("claims", []) for sid in c.get("sources", [])})
        relevant_notes = "\n\n".join(notes[sid] for sid in relevant_sids if sid in notes)
        section = llm.chat(
            [
                {"role": "system", "content": prompts.SECTION_SYSTEM},
                {
                    "role": "user",
                    "content": (
                        f"Report language: {lang}\n\nSection heading: {bp_sec['heading']}\n\n"
                        f"Claims to cover:\n{claims_txt}\n\n"
                        f"Narrative hint: {bp_sec.get('narrative_hint', '')}\n\n"
                        f"Supporting notes:\n{relevant_notes}"
                    ),
                },
            ],
            stage="write",
            max_tokens=4096,
        )
        sections_md += [f"## {bp_sec['heading']}", "", section.strip(), ""]
        console.print(f"[green]drafted[/] {bp_sec['id']}: {bp_sec['heading'][:60]}")

    draft = "\n".join(sections_md)
    ws.write(ws.dir / "report" / "draft.md", draft)

    # 4c) global polish pass
    polished = llm.chat(
        [
            {"role": "system", "content": prompts.POLISH_SYSTEM},
            {"role": "user", "content": draft},
        ],
        stage="write",
        max_tokens=16384,
    )

    # 4d) assemble references from citations actually used
    report = _attach_references(ws, polished)
    ws.write(ws.dir / "report" / "report.md", report)
    ws.stage_done("write", sections=len(blueprint.get("sections", [])))
    ws.refresh_readme()
    return report


CITE_RE = re.compile(r"\[(S\d{3}(?:\s*,\s*S\d{3})*)\]")


def cited_ids(text: str) -> list[str]:
    ids: list[str] = []
    for m in CITE_RE.finditer(text):
        for part in m.group(1).split(","):
            sid = part.strip()
            if sid not in ids:
                ids.append(sid)
    return ids


def _attach_references(ws: Workspace, report_body: str) -> str:
    used = cited_ids(report_body)
    by_id = {s["id"]: s for s in ws.registry()}
    lines = [report_body.rstrip(), "", "## References", ""]
    for sid in used:
        src = by_id.get(sid)
        if src:
            lines.append(f"- **[{sid}]** {src['title']} — <{src['url']}>")
        else:
            lines.append(f"- **[{sid}]** (unresolved citation)")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------
# Stage 5: Verify (integrity audit + one bounded fix pass)
# --------------------------------------------------------------------------

def stage_verify(ws: Workspace, llm: LLMClient, fix: bool = True) -> dict:
    ws.stage_start("verify")
    report = ws.read(ws.dir / "report" / "report.md")
    notes = ws.all_notes()

    # deterministic check first: unresolved citations
    used = cited_ids(report)
    known = {s["id"] for s in ws.registry()}
    hard_issues = [
        {
            "type": "hallucinated_citation",
            "where": sid,
            "detail": f"Citation {sid} does not exist in the source registry.",
            "severity": "high",
            "suggested_fix": "Remove the citation or map it to a real source.",
        }
        for sid in used
        if sid not in known
    ]

    cited_notes = "\n\n---\n\n".join(notes[sid] for sid in used if sid in notes)
    audit = llm.chat_json(
        [
            {"role": "system", "content": prompts.VERIFY_SYSTEM},
            {"role": "user", "content": f"REPORT:\n{report}\n\nSOURCE NOTES:\n{cited_notes}"},
        ],
        stage="verify",
        max_tokens=8192,
    )
    audit.setdefault("issues", [])
    audit["issues"] = hard_issues + audit["issues"]
    if hard_issues and audit.get("verdict") == "pass":
        audit["verdict"] = "pass_with_warnings"
    ws.write_json(ws.dir / "audit" / "verification.json", audit)

    # one bounded revision pass (fix accuracy issues; do not loop forever)
    serious = [i for i in audit["issues"] if i.get("severity") in ("high", "medium")]
    if fix and serious:
        issues_txt = "\n".join(
            f"- [{i.get('severity')}] {i.get('type')} @ {i.get('where')}: {i.get('detail')} "
            f"(fix: {i.get('suggested_fix', '')})"
            for i in serious
        )
        fixed = llm.chat(
            [
                {"role": "system", "content": prompts.FIX_SYSTEM},
                {"role": "user", "content": f"REPORT:\n{report}\n\nISSUES:\n{issues_txt}"},
            ],
            stage="verify",
            max_tokens=16384,
        )
        fixed = _attach_references(ws, _strip_existing_refs(fixed))
        ws.write(ws.dir / "report" / "report.md", fixed)

    # human-readable audit
    md = [
        "# Integrity Audit",
        "",
        f"**Verdict:** {audit.get('verdict', '?')}",
        "",
        f"**Citations checked:** {audit.get('checked_citations', len(used))}",
        "",
        audit.get("summary", ""),
        "",
        "## Issues",
        "",
    ]
    for i in audit["issues"]:
        md.append(f"- **{i.get('severity', '?')} / {i.get('type', '?')}** @ {i.get('where', '')}: {i.get('detail', '')}")
    if not audit["issues"]:
        md.append("_No issues found._")
    md += ["", f"_Revision applied: {'yes' if (fix and serious) else 'no'}_"]
    ws.write(ws.dir / "audit" / "audit.md", "\n".join(md))
    ws.stage_done("verify", verdict=audit.get("verdict"), issues=len(audit["issues"]))
    ws.refresh_readme()
    return audit


def _strip_existing_refs(text: str) -> str:
    idx = text.rfind("## References")
    return text[:idx].rstrip() if idx != -1 else text
