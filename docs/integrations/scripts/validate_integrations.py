#!/usr/bin/env python3
"""Validate the Hy3 integration guide bundle without external dependencies."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python 3.10 compatibility
    tomllib = None

ROOT = Path(__file__).resolve().parents[1]
GUIDES = (
    "codex-cli.md",
    "opencode.md",
    "aider.md",
    "cline.md",
    "continue.md",
    "roo-code.md",
)
REQUIRED_SECTIONS = ("安装", "配置", "第一次对话", "跑通真实任务", "常见问题", "证据采集")


def validate_guides() -> list[str]:
    errors: list[str] = []
    for name in GUIDES:
        path = ROOT / name
        if not path.is_file():
            errors.append(f"missing guide: {name}")
            continue
        text = path.read_text(encoding="utf-8")
        for section in REQUIRED_SECTIONS:
            if not re.search(rf"^## .*{re.escape(section)}", text, re.MULTILINE):
                errors.append(f"{name}: missing section containing {section}")
        if "HY3_API_KEY" not in text or "hy3" not in text:
            errors.append(f"{name}: missing Hy3 credential/model instructions")
        if "状态" not in text:
            errors.append(f"{name}: missing explicit verification status")
    return errors


def validate_links() -> list[str]:
    errors: list[str] = []
    for path in ROOT.rglob("*.md"):
        text = path.read_text(encoding="utf-8")
        for match in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", text):
            target = match.group(1).split("#", 1)[0]
            if not target or "://" in target or target.startswith("mailto:"):
                continue
            resolved = (path.parent / target).resolve()
            if not resolved.exists():
                errors.append(f"{path.relative_to(ROOT)}: broken link {target}")
    return errors


def validate_configs() -> list[str]:
    errors: list[str] = []
    config_dir = ROOT / "configs"
    v1 = json.loads((config_dir / "opencode-v1.json").read_text(encoding="utf-8"))
    v2 = json.loads((config_dir / "opencode-v2.json").read_text(encoding="utf-8"))
    if v1.get("model") != "tokenhub/hy3" or "provider" not in v1:
        errors.append("opencode-v1.json: invalid stable config")
    if v2.get("model") != "tokenhub/hy3" or "providers" not in v2:
        errors.append("opencode-v2.json: invalid beta config")
    if v1["provider"]["tokenhub"]["options"].get("apiKey") != "{env:HY3_API_KEY}":
        errors.append("opencode-v1.json: key must use environment substitution")
    if v2["providers"]["tokenhub"].get("env") != ["HY3_API_KEY"]:
        errors.append("opencode-v2.json: key must be declared through env")

    codex_path = config_dir / "codex-config.toml"
    if tomllib is not None:
        codex = tomllib.loads(codex_path.read_text(encoding="utf-8"))
        provider = codex.get("model_providers", {}).get("tokenhub", {})
        if codex.get("model") != "hy3" or provider.get("wire_api") != "responses":
            errors.append("codex-config.toml: expected hy3 over responses")

    continue_text = (config_dir / "continue-config.yaml").read_text(encoding="utf-8")
    if "${{ secrets.HY3_API_KEY }}" not in continue_text:
        errors.append("continue-config.yaml: key must use Continue secrets")
    if "useResponsesApi: false" not in continue_text:
        errors.append("continue-config.yaml: Chat Completions must be explicit")
    return errors


def validate_no_secrets() -> list[str]:
    errors: list[str] = []
    suspicious = re.compile(
        r"(?i)(?:HY3_API_KEY|OPENAI_API_KEY)\s*=\s*"
        r"[\"']?(?!replace-|\$|<|your-|xxx|\.{3})([A-Za-z0-9_./+-]{16,})"
    )
    for path in ROOT.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in {".md", ".json", ".toml", ".yaml", ".yml", ".py"}:
            continue
        text = path.read_text(encoding="utf-8")
        for match in suspicious.finditer(text):
            errors.append(f"{path.relative_to(ROOT)}: possible embedded secret {match.group(1)[:4]}***")
    return errors


def run() -> list[str]:
    return [
        *validate_guides(),
        *validate_links(),
        *validate_configs(),
        *validate_no_secrets(),
    ]


def main() -> int:
    errors = run()
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"validated {len(GUIDES)} Hy3 integration guides")
    print("local links, configs, protocol choices, and secret scan: ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
