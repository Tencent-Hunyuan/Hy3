"""Load, normalize, catalog, and validate bundled population CSV files."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import pandas as pd

from .exceptions import DataDirectoryError, DataSchemaError, DataValidationError
from .models import (
    DataCatalogInfo,
    MetricAvailability,
    PopulationRecord,
    ValidationIssue,
    ValidationReport,
)

NORMALIZED_COLUMNS = [
    "year",
    "region",
    "total_population_10k",
    "urban_population_10k",
    "urban_share_pct",
    "rural_population_10k",
    "rural_share_pct",
    "birth_rate_per_mille",
    "death_rate_per_mille",
    "natural_growth_rate_per_mille",
    "source_file",
    "source_table",
    "source_image",
    "yearbook_year",
    "series_type",
]

METRICS = {
    "total_population": ("total_population_10k", "万人"),
    "urban_population": ("urban_population_10k", "万人"),
    "urban_share": ("urban_share_pct", "%"),
    "rural_population": ("rural_population_10k", "万人"),
    "rural_share": ("rural_share_pct", "%"),
    "birth_rate": ("birth_rate_per_mille", "‰"),
    "death_rate": ("death_rate_per_mille", "‰"),
    "natural_growth_rate": ("natural_growth_rate_per_mille", "‰"),
}

EARLY_YEARBOOK_FILES = {
    "2018_2_8.csv": (2018, 2017),
    "2019_2_8.csv": (2019, 2018),
    "2020_2_8.csv": (2020, 2019),
}

LATE_YEARBOOK_FILES = {
    "2022_2_7.csv",
    "2023_2_7.csv",
    "2024_2_7.csv",
    "2025_2_7.csv",
}

EARLY_COLUMN_MAP = {
    "地区": "region",
    "总人口(年末)_万人": "total_population_10k",
    "城镇人口_人口数_万人": "urban_population_10k",
    "城镇人口_比重_%": "urban_share_pct",
    "乡村人口_人口数_万人": "rural_population_10k",
    "乡村人口_比重_%": "rural_share_pct",
    "出生率_‰": "birth_rate_per_mille",
    "死亡率_‰": "death_rate_per_mille",
    "自然增长率_‰": "natural_growth_rate_per_mille",
}

LATE_COLUMN_MAP = {
    "数据年份": "year",
    "地区": "region",
    "总人口_年末_万人": "total_population_10k",
    "城镇人口_人口数_万人": "urban_population_10k",
    "城镇人口_比重_百分比": "urban_share_pct",
    "乡村人口_人口数_万人": "rural_population_10k",
    "乡村人口_比重_百分比": "rural_share_pct",
    "出生率_千分比": "birth_rate_per_mille",
    "死亡率_千分比": "death_rate_per_mille",
    "自然增长率_千分比": "natural_growth_rate_per_mille",
    "年鉴年份": "yearbook_year",
    "表号": "source_table",
    "来源图片": "source_image",
}

DATA_NOTES = [
    "Detailed yearbook metrics are unavailable for data year 2020; no interpolation is applied.",
    (
        "Urban share has two source series. Long-term urbanization analysis should prefer "
        "urbanization_revised_series, while same-year multi-metric analysis should prefer "
        "yearbook_snapshot."
    ),
]


def _default_data_dir() -> Path:
    package_data = Path(__file__).resolve().parent / "data" / "population"
    if package_data.is_dir():
        return package_data
    return Path(__file__).resolve().parents[2] / "data" / "population"


def _require_columns(frame: pd.DataFrame, required: Iterable[str], source_file: str) -> None:
    missing = sorted(set(required) - set(frame.columns))
    if missing:
        raise DataSchemaError(f"{source_file} is missing required columns: {', '.join(missing)}")


def _read_csv(path: Path) -> pd.DataFrame:
    """Read the bundled CSV variants without mutating their original encodings."""

    for encoding in ("utf-8-sig", "gb18030"):
        try:
            return pd.read_csv(path, encoding=encoding)
        except UnicodeDecodeError:
            continue
    raise DataSchemaError(f"{path.name} is neither UTF-8 nor GB18030 encoded.")


class PopulationDataCatalog:
    """Read-only normalized view over the bundled population CSV files."""

    def __init__(self, data_dir: str | Path | None = None, *, validate: bool = True) -> None:
        candidate = Path(data_dir).expanduser() if data_dir is not None else _default_data_dir()
        self.data_dir = candidate.resolve()
        if not self.data_dir.is_dir():
            raise DataDirectoryError(f"Population data directory does not exist: {self.data_dir}")

        self._frame = self._load_all()
        self._validation_report = self.validate()
        if validate and not self._validation_report.is_valid:
            messages = "; ".join(issue.message for issue in self._validation_report.errors[:5])
            raise DataValidationError(f"Population data validation failed: {messages}")

    @property
    def frame(self) -> pd.DataFrame:
        """Return a defensive copy of the normalized records."""

        return self._frame.copy(deep=True)

    @property
    def validation_report(self) -> ValidationReport:
        """Return the validation report produced at load time."""

        return self._validation_report.model_copy(deep=True)

    def records(self) -> list[PopulationRecord]:
        """Return normalized records as validated Pydantic models."""

        values = self._frame.where(pd.notna(self._frame), None).to_dict(orient="records")
        return [PopulationRecord.model_validate(value) for value in values]

    def catalog_info(self) -> DataCatalogInfo:
        """Build discoverable regions, metric availability, and provenance metadata."""

        regions = sorted(self._frame["region"].dropna().unique().tolist())
        metrics: list[MetricAvailability] = []
        for name, (column, unit) in METRICS.items():
            available = self._frame.loc[self._frame[column].notna(), ["year", "series_type"]]
            years = sorted(int(year) for year in available["year"].unique())
            missing = sorted(set(range(min(years), max(years) + 1)) - set(years)) if years else []
            series_types = sorted(available["series_type"].unique().tolist())
            metrics.append(
                MetricAvailability(
                    name=name,
                    column=column,
                    unit=unit,
                    available_years=years,
                    missing_years=missing,
                    series_types=series_types,
                )
            )

        return DataCatalogInfo(
            regions=regions,
            metrics=metrics,
            source_files=sorted(self._frame["source_file"].unique().tolist()),
            data_notes=DATA_NOTES,
        )

    def validate(self) -> ValidationReport:
        """Validate source completeness and normalized arithmetic invariants."""

        issues: list[ValidationIssue] = []
        frame = self._frame

        for (source_file, year), group in frame.groupby(["source_file", "year"], sort=True):
            if len(group) != 32:
                issues.append(
                    ValidationIssue(
                        severity="error",
                        code="unexpected_source_row_count",
                        message=(
                            f"{source_file} contains {len(group)} rows for data year {year}; "
                            "expected 32."
                        ),
                        source_file=source_file,
                        year=int(year),
                    )
                )
            duplicated_regions = group.loc[group["region"].duplicated(), "region"].tolist()
            if duplicated_regions:
                issues.append(
                    ValidationIssue(
                        severity="error",
                        code="duplicate_region",
                        message=(
                            f"{source_file} contains duplicate regions for data year {year}: "
                            f"{duplicated_regions}."
                        ),
                        source_file=source_file,
                        year=int(year),
                    )
                )

        duplicate_keys = frame.duplicated(
            subset=["year", "region", "series_type", "source_file"], keep=False
        )
        for row in frame.loc[duplicate_keys].itertuples():
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="duplicate_observation",
                    message=(
                        f"Duplicate observation for {row.region}, {row.year}, "
                        f"{row.series_type} in {row.source_file}."
                    ),
                    source_file=row.source_file,
                    year=int(row.year),
                    region=row.region,
                )
            )

        for share_column in ("urban_share_pct", "rural_share_pct"):
            invalid = frame[frame[share_column].notna() & ~frame[share_column].between(0, 100)]
            for row in invalid.itertuples():
                issues.append(
                    ValidationIssue(
                        severity="error",
                        code="share_out_of_range",
                        message=f"{share_column} is outside [0, 100] for {row.region}, {row.year}.",
                        source_file=row.source_file,
                        year=int(row.year),
                        region=row.region,
                    )
                )

        for rate_column in ("birth_rate_per_mille", "death_rate_per_mille"):
            invalid = frame[frame[rate_column].notna() & (frame[rate_column] < 0)]
            for row in invalid.itertuples():
                issues.append(
                    ValidationIssue(
                        severity="error",
                        code="negative_nonnegative_rate",
                        message=f"{rate_column} is negative for {row.region}, {row.year}.",
                        source_file=row.source_file,
                        year=int(row.year),
                        region=row.region,
                    )
                )

        detailed = frame[frame["series_type"] == "yearbook_snapshot"]
        population_complete = (
            detailed[
                [
                    "total_population_10k",
                    "urban_population_10k",
                    "rural_population_10k",
                ]
            ]
            .notna()
            .all(axis=1)
        )
        population_delta = (
            detailed["urban_population_10k"]
            + detailed["rural_population_10k"]
            - detailed["total_population_10k"]
        ).abs()
        for row in detailed.loc[population_complete & (population_delta > 1.1)].itertuples():
            issues.append(
                ValidationIssue(
                    severity="warning",
                    code="population_sum_mismatch",
                    message=(
                        f"Urban plus rural population differs from total for "
                        f"{row.region}, {row.year}."
                    ),
                    source_file=row.source_file,
                    year=int(row.year),
                    region=row.region,
                )
            )

        share_complete = detailed[["urban_share_pct", "rural_share_pct"]].notna().all(axis=1)
        share_delta = (detailed["urban_share_pct"] + detailed["rural_share_pct"] - 100).abs()
        for row in detailed.loc[share_complete & (share_delta > 0.11)].itertuples():
            issues.append(
                ValidationIssue(
                    severity="warning",
                    code="share_sum_mismatch",
                    message=(
                        f"Urban and rural shares do not sum to 100 for {row.region}, {row.year}."
                    ),
                    source_file=row.source_file,
                    year=int(row.year),
                    region=row.region,
                )
            )

        rate_complete = (
            detailed[
                ["birth_rate_per_mille", "death_rate_per_mille", "natural_growth_rate_per_mille"]
            ]
            .notna()
            .all(axis=1)
        )
        rate_delta = (
            detailed["birth_rate_per_mille"]
            - detailed["death_rate_per_mille"]
            - detailed["natural_growth_rate_per_mille"]
        ).abs()
        for row in detailed.loc[rate_complete & (rate_delta > 0.02)].itertuples():
            issues.append(
                ValidationIssue(
                    severity="warning",
                    code="growth_rate_mismatch",
                    message=(
                        f"Birth rate minus death rate differs from natural growth rate for "
                        f"{row.region}, {row.year}."
                    ),
                    source_file=row.source_file,
                    year=int(row.year),
                    region=row.region,
                )
            )

        return ValidationReport(issues=issues)

    def _load_all(self) -> pd.DataFrame:
        frames = [self._load_urbanization_series()]
        detail_dir = self.data_dir / "2-8 分地区人口的城乡构成和出生率、死亡率、自然增长率"
        if not detail_dir.is_dir():
            raise DataDirectoryError(f"Detailed population data directory is missing: {detail_dir}")

        for filename, (yearbook_year, data_year) in EARLY_YEARBOOK_FILES.items():
            frames.append(
                self._load_early_yearbook(
                    detail_dir / filename,
                    yearbook_year=yearbook_year,
                    data_year=data_year,
                )
            )
        for filename in sorted(LATE_YEARBOOK_FILES):
            frames.append(self._load_late_yearbook(detail_dir / filename))

        combined = pd.concat(frames, ignore_index=True)
        combined["year"] = combined["year"].astype(int)
        combined["yearbook_year"] = combined["yearbook_year"].astype("Int64")
        numeric_columns = [
            column
            for column in NORMALIZED_COLUMNS
            if column.endswith(("_10k", "_pct", "_per_mille"))
        ]
        combined[numeric_columns] = combined[numeric_columns].apply(pd.to_numeric, errors="coerce")
        return combined[NORMALIZED_COLUMNS].sort_values(
            ["series_type", "year", "region"], kind="stable", ignore_index=True
        )

    def _load_urbanization_series(self) -> pd.DataFrame:
        path = self.data_dir / "2-6 分地区年末城镇人口比重.csv"
        if not path.is_file():
            raise DataDirectoryError(f"Urbanization source file is missing: {path}")
        raw = _read_csv(path)
        _require_columns(raw, ["地区"], path.name)

        year_columns = [column for column in raw.columns if str(column).isdigit()]
        if not year_columns:
            raise DataSchemaError(f"{path.name} contains no year columns.")

        melted = raw.melt(
            id_vars=["地区"],
            value_vars=year_columns,
            var_name="year",
            value_name="urban_share_pct",
        )
        normalized = pd.DataFrame(
            {
                "year": melted["year"].astype(int),
                "region": melted["地区"].astype(str).str.strip(),
                "urban_share_pct": melted["urban_share_pct"],
                "source_file": path.name,
                "source_table": "2-6",
                "series_type": "urbanization_revised_series",
            }
        )
        return normalized.reindex(columns=NORMALIZED_COLUMNS)

    def _load_early_yearbook(
        self, path: Path, *, yearbook_year: int, data_year: int
    ) -> pd.DataFrame:
        if not path.is_file():
            raise DataDirectoryError(f"Yearbook source file is missing: {path}")
        raw = _read_csv(path)
        _require_columns(raw, EARLY_COLUMN_MAP, path.name)
        renamed = raw.rename(columns=EARLY_COLUMN_MAP)

        normalized = renamed[list(EARLY_COLUMN_MAP.values())].copy()
        normalized["region"] = normalized["region"].astype(str).str.strip()
        normalized["year"] = data_year
        normalized["yearbook_year"] = yearbook_year
        normalized["source_file"] = path.name
        normalized["source_table"] = "2-8"
        normalized["series_type"] = "yearbook_snapshot"
        return normalized.reindex(columns=NORMALIZED_COLUMNS)

    def _load_late_yearbook(self, path: Path) -> pd.DataFrame:
        if not path.is_file():
            raise DataDirectoryError(f"Yearbook source file is missing: {path}")
        raw = _read_csv(path)
        _require_columns(raw, LATE_COLUMN_MAP, path.name)
        renamed = raw.rename(columns=LATE_COLUMN_MAP)

        normalized = renamed[list(LATE_COLUMN_MAP.values())].copy()
        normalized["region"] = normalized["region"].astype(str).str.strip()
        normalized["source_file"] = path.name
        normalized["series_type"] = "yearbook_snapshot"
        return normalized.reindex(columns=NORMALIZED_COLUMNS)
