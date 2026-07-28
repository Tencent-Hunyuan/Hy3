"""Typed models shared by the population data layer."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

SeriesType = Literal["urbanization_revised_series", "yearbook_snapshot"]


class PopulationRecord(BaseModel):
    """One normalized population observation."""

    model_config = ConfigDict(extra="forbid")

    year: int
    region: str
    total_population_10k: float | None = None
    urban_population_10k: float | None = None
    urban_share_pct: float | None = None
    rural_population_10k: float | None = None
    rural_share_pct: float | None = None
    birth_rate_per_mille: float | None = None
    death_rate_per_mille: float | None = None
    natural_growth_rate_per_mille: float | None = None
    source_file: str
    source_table: str | None = None
    source_image: str | None = None
    yearbook_year: int | None = None
    series_type: SeriesType


class MetricAvailability(BaseModel):
    """Availability and provenance for one canonical metric."""

    model_config = ConfigDict(extra="forbid")

    name: str
    column: str
    unit: str
    available_years: list[int]
    missing_years: list[int]
    series_types: list[SeriesType]


class DataCatalogInfo(BaseModel):
    """Discoverable metadata for all bundled population datasets."""

    model_config = ConfigDict(extra="forbid")

    regions: list[str]
    metrics: list[MetricAvailability]
    source_files: list[str]
    data_notes: list[str] = Field(default_factory=list)


class ValidationIssue(BaseModel):
    """A data quality issue found during normalization."""

    model_config = ConfigDict(extra="forbid")

    severity: Literal["warning", "error"]
    code: str
    message: str
    source_file: str | None = None
    year: int | None = None
    region: str | None = None


class ValidationReport(BaseModel):
    """Result of validating the normalized catalog."""

    model_config = ConfigDict(extra="forbid")

    issues: list[ValidationIssue] = Field(default_factory=list)

    @property
    def errors(self) -> list[ValidationIssue]:
        return [issue for issue in self.issues if issue.severity == "error"]

    @property
    def warnings(self) -> list[ValidationIssue]:
        return [issue for issue in self.issues if issue.severity == "warning"]

    @property
    def is_valid(self) -> bool:
        return not self.errors
