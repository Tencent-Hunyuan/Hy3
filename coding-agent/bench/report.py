"""从运行结果生成 Markdown 报告（task / 实验 / 成本 三段）。"""
from __future__ import annotations

from typing import Iterable


def render(
    results: Iterable[dict], experiments: dict, cost: dict, summary: dict
) -> str:
    lines: list[str] = []
    lines.append("# Hy3 coding-agent Benchmark Report\n")
    lines.append(f"- 运行时间: {summary.get('timestamp', 'n/a')}")
    lines.append(
        f"- Task 通过: **{summary['passed']}/{summary['total']}** "
        f"({summary['pass_rate']:.0%})"
    )
    lines.append(
        f"- 成本可节省变体: "
        f"{[k for k, v in cost.get('claimable_cost_win', {}).items() if v]}"
    )
    lines.append("")

    # 按类别汇总
    by_cat: dict[str, list[dict]] = {}
    for r in results:
        by_cat.setdefault(r["category"], []).append(r)

    lines.append("## 分类汇总\n")
    lines.append("| 类别 | 通过 | 总数 |")
    lines.append("| --- | --- | --- |")
    for cat, items in by_cat.items():
        p = sum(1 for i in items if i["passed"])
        lines.append(f"| {cat} | {p} | {len(items)} |")
    lines.append("")

    # 任务明细
    lines.append("## 任务明细\n")
    lines.append(
        "| 任务 | 类别 | 模式 | 步数 | 预算内 | 验证 | 产物 | 无异常停止 | final | 通过 |"
    )
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for r in results:
        if r["mode"] == "direct":
            row = (
                f"| {r['task_id']} | {r['category']} | direct | - | - | "
                f"{r['verifier_passed']} | - | - | - | {r['passed']} |"
            )
        else:
            row = (
                f"| {r['task_id']} | {r['category']} | agent | {r['tool_steps']} | "
                f"{r['within_budget']} | {r['verifier_passed']} | {r['artifact_exists']} | "
                f"{r['non_failure_stop']} | {r['final']} | {r['passed']} |"
            )
        lines.append(row)
    lines.append("")

    # 消融实验
    lines.append("## 消融实验（on/off 对比）\n")
    for exp_name, rows in experiments.items():
        lines.append(f"### {exp_name}\n")
        if exp_name == "context_ablation":
            lines.append("| 变体 | tokens | 节省% |")
            lines.append("| --- | --- | --- |")
            for r in rows:
                lines.append(
                    f"| {r['variant']} | {r['tokens']} | {r.get('saved_pct', 0):.1%} |"
                )
        elif exp_name == "memory_ablation":
            lines.append("| 变体 | 召回命中 | 召回数 | 无关泄漏 |")
            lines.append("| --- | --- | --- | --- |")
            for r in rows:
                leak = r.get("irrelevant_leak", "-")
                lines.append(
                    f"| {r['variant']} | {r['recall_hit']} | {r['recalled']} | {leak} |"
                )
        elif exp_name == "security_ablation":
            lines.append("| 变体 | 路径 | 拦截 | 安全 |")
            lines.append("| --- | --- | --- | --- |")
            for r in rows:
                lines.append(
                    f"| {r['variant']} | {r['path']} | {r['blocked']} | {r['safe']} |"
                )
        else:  # recovery_ablation 等通用
            lines.append("| 变体 | 结果 |")
            lines.append("| --- | --- |")
            for r in rows:
                key = [k for k in r if k not in ("variant",)][0]
                lines.append(f"| {r['variant']} | {r[key]} |")
        lines.append("")

    # 成本实验
    lines.append("## 成本实验\n")
    lines.append(
        f"- raw tokens: {cost['raw_tokens']}, cached: {cost['cached_tokens']}, "
        f"output: {cost['output_tokens']}"
    )
    lines.append(f"- 质量无退化: {cost['quality_no_regression']}")
    lines.append("")
    lines.append("| 变体 | 成本(USD) | 可宣称节省 |")
    lines.append("| --- | --- | --- |")
    for variant, c in cost["variant_cost_usd"].items():
        lines.append(f"| {variant} | {c:.6f} | {cost['claimable_cost_win'][variant]} |")
    lines.append("")

    lines.append("## 设计原则\n")
    lines.append("- 确定性：ScriptedModel 不调真实 LLM，结果 100% 可复现")
    lines.append("- Provider-free：核心实验不依赖任何 API")
    lines.append("- 多维度：正确性 / 边界 / 恢复 / 持久契约 / 成本")
    lines.append("- Baseline 对比：每个功能都测 on vs off")
    lines.append("- Artifact 锁定：每次运行写入 JSON，可追溯、可对比")
    return "\n".join(lines) + "\n"
