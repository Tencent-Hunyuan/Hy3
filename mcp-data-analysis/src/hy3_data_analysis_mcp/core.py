from __future__ import annotations

import json
import os
from typing import Any, Literal

from hy3_data_analysis_mcp.datasets import inspect_dataset
from hy3_data_analysis_mcp.metrics import analyze_segment_associations, calculate_business_metrics


Reasoning = Literal["no_think", "low", "high"]
DEFAULT_API_BASE = "https://tokenhub.tencentmaas.com/v1"
DEFAULT_MODEL = "hy3"
DEFAULT_MAX_PROMPT_CHARS = 120_000


def normalize_reasoning(reasoning: str | None) -> Reasoning:
    if reasoning in {"no_think", "low", "high"}:
        return reasoning
    return "no_think"


def _dry_run_enabled() -> bool:
    return os.environ.get("HY3_DRY_RUN", "").lower() in {"1", "true", "yes", "on"}


def _truncate_prompt(prompt: str) -> tuple[str, bool]:
    max_chars = int(os.environ.get("HY3_MAX_PROMPT_CHARS", str(DEFAULT_MAX_PROMPT_CHARS)))
    if max_chars < 1_000:
        raise ValueError("HY3_MAX_PROMPT_CHARS must be at least 1000")
    if len(prompt) <= max_chars:
        return prompt, False
    marker = "\n\n[input truncated to fit HY3_MAX_PROMPT_CHARS]"
    return prompt[: max_chars - len(marker)] + marker, True


def _hy3_client():
    from openai import OpenAI

    api_key = os.environ.get("HY3_API_KEY")
    if not api_key:
        raise RuntimeError("HY3_API_KEY is required. Use EMPTY for a local endpoint without authentication.")
    return OpenAI(
        base_url=os.environ.get("HY3_API_BASE", DEFAULT_API_BASE),
        api_key=api_key,
        timeout=float(os.environ.get("HY3_TIMEOUT_SECONDS", "120")),
        max_retries=int(os.environ.get("HY3_MAX_RETRIES", "2")),
    )


def call_hy3(prompt: str, reasoning: str | None = "low") -> str:
    reasoning_mode = normalize_reasoning(reasoning)
    prompt, was_truncated = _truncate_prompt(prompt)
    if was_truncated:
        prompt += "\nThe input was truncated. State that the result may be incomplete."
    if _dry_run_enabled():
        preview = prompt[:8_000]
        suffix = "\n\n[dry-run preview truncated]" if len(prompt) > len(preview) else ""
        return f"[dry-run] Hy3 call skipped. reasoning={reasoning_mode}\n\n{preview}{suffix}"

    response = _hy3_client().chat.completions.create(
        model=os.environ.get("HY3_MODEL", DEFAULT_MODEL),
        messages=[{"role": "user", "content": prompt}],
        temperature=float(os.environ.get("HY3_TEMPERATURE", "0.2")),
        top_p=float(os.environ.get("HY3_TOP_P", "1.0")),
        extra_body={"chat_template_kwargs": {"reasoning_effort": reasoning_mode}},
    )
    return response.choices[0].message.content or ""


def _parse_json(value: str, field_name: str) -> Any:
    try:
        return json.loads(value)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{field_name} is not valid JSON: {exc.msg}") from exc


def _json_block(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2)


def interpret_metrics_with_hy3(
    metrics_json: str,
    business_context: str = "",
    analysis_goal: str = "",
    reasoning: str | None = "high",
) -> str:
    metrics = _parse_json(metrics_json, "metrics_json")
    prompt = (
        "You are a careful business data analyst. Interpret the supplied deterministic metrics; "
        "do not recalculate, alter, or invent any number. Never derive a new average, ratio, total, "
        "percentage, or rounded value; quote only numeric fields explicitly present in the input. "
        "For TGI, dimension_a is always the conditioning segment and dimension_b is the category: "
        "use P(dimension_b | dimension_a) exactly and never reverse this direction.\n\n"
        f"Business context:\n{business_context or 'No additional context.'}\n\n"
        f"Analysis goal:\n{analysis_goal or 'Explain the most decision-relevant findings.'}\n\n"
        f"Metrics:\n{_json_block(metrics)}\n\n"
        "Return valid JSON with this exact top-level shape:\n"
        '{"executive_summary":"...","facts":["..."],"inferences":["..."],'
        '"limitations":["..."],"recommended_actions":["..."],"follow_up_questions":["..."]}\n'
        "Facts must quote only values present in the input. Keep hypotheses in inferences. "
        "Treat TGI as association, never causality, and mention small samples or unavailable comparisons."
    )
    return call_hy3(prompt, reasoning=reasoning)


def describe_charts_with_hy3(
    metrics_json: str,
    analysis_goal: str = "",
    audience: str = "business stakeholder",
    max_charts: int = 4,
    reasoning: str | None = "low",
) -> str:
    if max_charts < 1 or max_charts > 8:
        raise ValueError("max_charts must be between 1 and 8")
    metrics = _parse_json(metrics_json, "metrics_json")
    prompt = (
        "Design chart specifications from the supplied deterministic metrics. "
        "Do not invent fields or data points and do not claim that charts were rendered.\n\n"
        f"Analysis goal:\n{analysis_goal or 'Show quantity, composition, change, trend, and volatility clearly.'}\n\n"
        f"Audience:\n{audience}\n\n"
        f"Maximum charts:\n{max_charts}\n\n"
        f"Metrics:\n{_json_block(metrics)}\n\n"
        "Return valid JSON with this exact top-level shape:\n"
        '{"charts":[{"title":"...","chart_type":"...","purpose":"...",'
        '"x_axis":"...","y_axis":"...","series":["..."],"sorting":"...",'
        '"filters":["..."],"annotations":["..."],"description":"...",'
        '"accessibility_description":"..."}],"presentation_notes":["..."]}\n'
        "Prefer line charts for time series, bars for ranked groups, and 100% stacked bars for composition. "
        "Avoid pie charts when there are many categories."
    )
    return call_hy3(prompt, reasoning=reasoning)


def generate_business_report(
    file_path: str,
    aggregation: str = "count",
    entity_column: str = "",
    measure_column: str = "",
    group_by: str = "",
    date_column: str = "",
    frequency: str = "month",
    filters_json: str = "",
    start_date: str = "",
    end_date: str = "",
    dimension_a: str = "",
    dimension_b: str = "",
    tgi_weight_column: str = "",
    business_context: str = "",
    analysis_goal: str = "",
    reasoning: str | None = "high",
) -> str:
    profile = _parse_json(inspect_dataset(file_path), "dataset_profile")
    metrics = _parse_json(
        calculate_business_metrics(
            dataset_id=profile["dataset_id"],
            aggregation=aggregation,
            entity_column=entity_column,
            measure_column=measure_column,
            group_by=group_by,
            date_column=date_column,
            frequency=frequency,
            filters_json=filters_json,
            start_date=start_date,
            end_date=end_date,
        ),
        "metrics",
    )
    tgi: Any = None
    if dimension_a or dimension_b:
        if not dimension_a or not dimension_b:
            raise ValueError("dimension_a and dimension_b must both be provided for TGI")
        tgi = _parse_json(
            analyze_segment_associations(
                dataset_id=profile["dataset_id"],
                dimension_a=dimension_a,
                dimension_b=dimension_b,
                entity_column=(
                    entity_column if aggregation == "distinct_count" and not tgi_weight_column else ""
                ),
                weight_column=tgi_weight_column,
                filters_json=filters_json,
            ),
            "tgi",
        )

    source = {"dataset_profile": profile, "metrics": metrics, "tgi": tgi}
    prompt = (
        "Create a concise Markdown business analysis report from deterministic results. "
        "Do not recalculate, alter, or invent any number.\n\n"
        f"Business context:\n{business_context or 'No additional context.'}\n\n"
        f"Analysis goal:\n{analysis_goal or 'Explain performance, changes, risks, and next actions.'}\n\n"
        f"Analysis results:\n{_json_block(source)}\n\n"
        "Use these headings:\n"
        "# Business Data Analysis\n"
        "## Executive Summary\n"
        "## Key Metrics\n"
        "## Changes and Trend\n"
        "## Segment Insights\n"
        "## Chart Recommendations\n"
        "## Limitations\n"
        "## Recommended Actions\n\n"
        "Omit empty sections. Separate observed facts from hypotheses. "
        "Treat TGI as association, never causality, and call out missing or zero comparison periods."
    )
    report = call_hy3(prompt, reasoning=reasoning)
    return json.dumps(
        {
            "dataset_id": profile["dataset_id"],
            "dataset_profile": profile,
            "metrics": metrics,
            "tgi": tgi,
            "report": report,
        },
        ensure_ascii=False,
        indent=2,
    )
