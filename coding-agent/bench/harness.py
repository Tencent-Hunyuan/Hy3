"""指标编排器：运行全部 task + 消融实验 + 成本实验，写 JSON artifact + 报告。"""
from __future__ import annotations

import datetime
import json
from pathlib import Path

from bench import context_cost
from bench.evaluator import run_task
from bench.metrics import run_all_experiments
from bench.tasks import TASKS
from bench import report as report_mod

ART = Path(__file__).resolve().parent / "artifacts"
RUNS = ART / "runs"


def run_all() -> dict:
    ART.mkdir(exist_ok=True)
    RUNS.mkdir(exist_ok=True)

    results = [run_task(t, RUNS) for t in TASKS]
    experiments = run_all_experiments()
    cost = context_cost.run_cost_experiment()

    passed = sum(1 for r in results if r["passed"])
    total = len(results)
    summary = {
        "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
        "passed": passed,
        "total": total,
        "pass_rate": passed / total if total else 0.0,
        "experiments": list(experiments.keys()),
        "cost_claimable": cost["claimable_cost_win"],
    }

    payload = {
        "summary": summary,
        "tasks": results,
        "experiments": experiments,
        "cost": cost,
    }
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    (ART / f"bench-{ts}.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (ART / "latest.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (ART / f"bench-{ts}.md").write_text(
        report_mod.render(results, experiments, cost, summary), encoding="utf-8"
    )
    (ART / "latest.md").write_text(
        report_mod.render(results, experiments, cost, summary), encoding="utf-8"
    )

    print(
        f"[bench] tasks {passed}/{total} passed "
        f"({summary['pass_rate']:.0%}); experiments={len(experiments)}; "
        f"artifact=artifacts/bench-{ts}.json"
    )
    for r in results:
        mark = "PASS" if r["passed"] else "FAIL"
        print(f"  [{mark}] {r['category']:<14} {r['task_id']}")
    return payload


if __name__ == "__main__":
    run_all()
