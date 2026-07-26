from typing import Literal

from pydantic import BaseModel, Field


class SearchResult(BaseModel):
    source_id: str = Field(description="报告引用使用的来源编号，例如S1")
    title: str = Field(description="网页标题")
    url: str = Field(description="网页地址")
    snippet: str = Field(description="搜索结果摘要")


class SearchResponse(BaseModel):
    query: str
    results: list[SearchResult]


class ResearchPlan(BaseModel):
    topic: str = Field(description="研究主题")
    research_goal: str = Field(description="研究目标")
    search_queries: list[str] = Field(
        min_length=1,
        max_length=8,
        description="搜索查询",
    )
    analysis_dimensions: list[str] = Field(
        min_length=1,
        max_length=8,
        description="分析维度",
    )


class EvidenceFinding(BaseModel):
    claim: str = Field(description="基于来源得到的发现")
    source_ids: list[str] = Field(
        min_length=1,
        description="来源编号",
    )
    confidence: Literal["high", "medium", "low"]


class SourceAnalysis(BaseModel):
    topic: str
    executive_summary: str
    findings: list[EvidenceFinding]
    contradictions: list[EvidenceFinding]
    knowledge_gaps: list[str]


class DeepResearchReport(BaseModel):
    topic: str
    research_plan: ResearchPlan
    sources: list[SearchResult]
    analysis: SourceAnalysis
    failed_queries: list[str] = Field(default_factory=list)
