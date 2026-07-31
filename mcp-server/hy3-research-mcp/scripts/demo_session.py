"""Headless demo runner for hy3-research-mcp.

Runs the three showcase tools (deep_research, review_code, analyze_document)
against a REAL Hy3 endpoint and prints a transcript that is ready to be
captured as a demo -- either with a GUI client, or headlessly via asciinema
(see DEMO_GUIDE.md).

Prerequisites (environment variables):
  HY3_BASE_URL    required  -- Hy3 OpenAI-compatible endpoint
  HY3_API_KEY     required  -- use "EMPTY" for local vLLM/SGLang
  SEARCH_API_KEY  required for deep_research (Tavily / Bocha)
  HY3_MODEL       optional  (default: hy3)

Usage:
  HY3_BASE_URL=... HY3_API_KEY=... SEARCH_API_KEY=... \\
      python scripts/demo_session.py
  # save the transcript to a file:
  ... python scripts/demo_session.py --out assets/demo_transcript.md
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path

# HY3_BASE_URL must be present *before* importing the server, because the
# module reads the environment at import time.
if not os.environ.get("HY3_BASE_URL"):
    sys.stderr.write(
        "[demo] HY3_BASE_URL is not set.\n"
        "  Export your Hy3 OpenAI-compatible endpoint, HY3_API_KEY and\n"
        "  SEARCH_API_KEY, then re-run. Example:\n"
        "    export HY3_BASE_URL=http://127.0.0.1:8000/v1\n"
        "    export HY3_API_KEY=EMPTY\n"
        "    export SEARCH_API_KEY=tvly-xxxxxxxx\n"
    )
    raise SystemExit(2)

import hy3_research_mcp.server as server  # noqa: E402

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"

TOPIC = "inference cost optimization for Mixture-of-Experts (MoE) models"
DIFF_FILE = EXAMPLES / "sample.diff"
DOC_FILE = EXAMPLES / "sample.md"
DOC_QUESTION = "How many experts does Hy3 activate per token?"


async def main(out_path: Path | None) -> None:
    lines: list[str] = []

    def emit(text: str) -> None:
        print(text)
        lines.append(text)

    emit("# hy3-research-mcp -- live demo transcript\n")

    emit("## 1) deep_research")
    emit(f"topic: {TOPIC}\n")
    report = await server.deep_research(TOPIC, depth="deep", max_sources=5)
    emit(report)
    emit("")

    emit("## 2) review_code")
    emit(f"diff_file: {DIFF_FILE}\n")
    review = await server.review_code(diff_file=str(DIFF_FILE), focus="security")
    emit(review)
    emit("")

    emit("## 3) analyze_document")
    emit(f"file: {DOC_FILE}")
    emit(f"question: {DOC_QUESTION}\n")
    answer = await server.analyze_document(
        str(DOC_FILE), DOC_QUESTION, reasoning="no_think"
    )
    emit(answer)

    if out_path:
        out_path.write_text("\n".join(lines), encoding="utf-8")
        emit(f"\n[saved transcript -> {out_path}]")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Headless demo runner for hy3-research-mcp")
    ap.add_argument("--out", type=Path, default=None, help="save transcript to this path")
    args = ap.parse_args()
    asyncio.run(main(args.out))
