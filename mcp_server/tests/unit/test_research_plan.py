from hy3_dev_mcp.features.deep_research.research_plan import build_research_plan
from hy3_dev_mcp.features.deep_research.schemas import ResearchRequest


def test_research_plan_keeps_requested_version_and_requires_comparison() -> None:
    plan = build_research_plan(
        ResearchRequest(
            question="How does timeout configuration differ from the current release?",
            technology="Acme SDK",
            version="2.4.0",
        )
    )

    assert plan.requested_version == "2.4.0"
    assert plan.needs_version_comparison is True
    assert plan.version_strategy == "requested_version_and_current_stable"
    assert {"official_documentation", "release_notes", "version_difference"} <= set(
        plan.verification_targets
    )
    assert "timeout" in plan.target_terms


def test_research_plan_extracts_chinese_target_terms() -> None:
    plan = build_research_plan(
        ResearchRequest(
            question="如何配置超时参数，并确认最新稳定版本是否有变化？",
            technology="Acme SDK",
        )
    )

    assert "超时" in plan.target_terms
    assert "参数" in plan.target_terms
    assert "最新" in plan.target_terms
    assert plan.version_strategy == "current_stable"


def test_research_plan_identifies_hunyuan_product_before_generic_api_terms() -> None:
    plan = build_research_plan(
        ResearchRequest(
            question="腾讯混元3当前支持哪些 OpenAI 兼容 API 调用方式？",
        )
    )

    assert plan.technology == "腾讯混元3"


def test_research_plan_contains_complementary_queries_and_goals() -> None:
    plan = build_research_plan(
        ResearchRequest(
            question="How do I configure timeout in Acme SDK?",
            technology="Acme SDK",
        )
    )

    assert len(plan.research_queries) >= 2
    assert len(plan.research_goals) == len(plan.research_queries)
    assert any("API reference" in query for query in plan.research_queries)
