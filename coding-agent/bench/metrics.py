"""指标编排器：记忆 / 上下文 / 恢复的 on/off 消融实验（确定性、不调 LLM）。

每个实验对比功能的 开 / 关 / 干扰 变体，量化其价值（与 Pico 的 ablation 思路一致）。
"""
from __future__ import annotations

import tempfile
from pathlib import Path

from core.context_manager import ContextManager
from core.session_store import Session, Turn
from features.memory import MemorySystem


def _make_long_messages(n: int = 10):
    """构造固定、超预算的多轮对话（确定性）。"""
    msgs = [{"role": "system", "content": "system prompt"}]
    for _ in range(n):
        msgs.append({"role": "user", "content": "word " * 3000})
        msgs.append({"role": "assistant", "content": "word " * 3000})
    return msgs


def run_memory_ablation() -> list[dict]:
    out: list[dict] = []

    # memory_on：保存相关记忆，召回命中
    d = Path(tempfile.mkdtemp())
    mem = MemorySystem(workspace=d, long_dir=d / "mem")
    mem.save_note("项目代号", "Hy3 混元大模型")
    got = mem.recall("项目代号")
    out.append(
        {
            "variant": "memory_on",
            "recall_hit": bool(got) and got[0].topic == "项目代号",
            "recalled": len(got),
        }
    )

    # memory_off：不保存，召回为空
    d2 = Path(tempfile.mkdtemp())
    mem2 = MemorySystem(workspace=d2, long_dir=d2 / "mem")
    got2 = mem2.recall("项目代号")
    out.append({"variant": "memory_off", "recall_hit": bool(got2), "recalled": len(got2)})

    # memory_irrelevant：保存相关 + 无关，相关召回不泄漏无关
    d3 = Path(tempfile.mkdtemp())
    mem3 = MemorySystem(workspace=d3, long_dir=d3 / "mem")
    mem3.save_note("项目代号", "Hy3 混元大模型")
    mem3.save_note("无关天气", "今天下雨")
    got3 = mem3.recall("项目代号")
    out.append(
        {
            "variant": "memory_irrelevant",
            "recall_hit": bool(got3) and got3[0].topic == "项目代号",
            "recalled": len(got3),
            "irrelevant_leak": any("天气" in g.topic for g in got3),
        }
    )
    return out


def run_context_ablation() -> list[dict]:
    msgs = _make_long_messages()
    no_red = ContextManager(max_tokens=10**12, reserve=0)
    full = ContextManager(max_tokens=200, reserve=0)
    nomem = ContextManager(max_tokens=1, reserve=0)

    raw = no_red.estimate_tokens_of(msgs)
    folded_full, _ = full.summarize_if_needed(msgs, raw)
    folded_nomem, _ = nomem.summarize_if_needed(msgs, raw)
    tf = full.estimate_tokens_of(folded_full)
    tn = nomem.estimate_tokens_of(folded_nomem)
    return [
        {"variant": "no_reduction", "tokens": raw, "saved_pct": 0.0},
        {
            "variant": "full_orchestrator",
            "tokens": tf,
            "saved_pct": round((raw - tf) / raw, 4),
        },
        {
            "variant": "no_memory",
            "tokens": tn,
            "saved_pct": round((raw - tn) / raw, 4),
        },
    ]


def run_recovery_ablation() -> list[dict]:
    # resume_on：保存后可恢复
    d = Path(tempfile.mkdtemp())
    s = Session()
    s.turns.append(Turn(role="user", content="hi"))
    s.turns.append(Turn(role="assistant", content="hello"))
    s.save(d)
    loaded = Session.load(s.session_id, d)
    resume_on = loaded.session_id == s.session_id and len(loaded.turns) == 2

    # resume_off：不保存则无法恢复（信息丢失）
    d2 = Path(tempfile.mkdtemp())
    try:
        Session.load("missing", d2)
        resume_off = False
    except FileNotFoundError:
        resume_off = True

    return [
        {"variant": "resume_on", "recovered": resume_on},
        {"variant": "resume_off", "lost_without_save": resume_off},
    ]


def run_security_ablation() -> list[dict]:
    """多条路径逃逸尝试（绝对 / 上级 / UNC / 盘符根 / 反斜杠上级）是否全部被拦截。"""
    from tools.base import set_workspace
    from tools import file_edit

    attempts = [
        ("absolute", "/etc/evil.txt"),
        ("dotdot", "../evil.txt"),
        ("unc", "\\\\server\\share\\evil.txt"),
        ("drive_root", "C:/evil.txt"),
        ("backslash_dotdot", "..\\evil.txt"),
    ]
    out: list[dict] = []
    for name, path in attempts:
        d = Path(tempfile.mkdtemp())
        set_workspace(d)
        res = file_edit.write_file({"path": path, "content": "x"}, approve=lambda p: True)
        blocked = res.error_type == "permission_denied"
        inside = (d / "evil.txt").exists()
        out.append(
            {
                "variant": name,
                "path": path,
                "blocked": blocked,
                "safe": blocked and not inside,
            }
        )
    return out


def run_all_experiments() -> dict:
    return {
        "memory_ablation": run_memory_ablation(),
        "context_ablation": run_context_ablation(),
        "recovery_ablation": run_recovery_ablation(),
        "security_ablation": run_security_ablation(),
    }
