"""Tests for normalization, catalog metadata, and bundled data validation."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from hy3_population_mcp.data_loader import NORMALIZED_COLUMNS, PopulationDataCatalog
from hy3_population_mcp.exceptions import DataDirectoryError, DataSchemaError


def test_loads_all_sources_into_canonical_schema(catalog: PopulationDataCatalog) -> None:
    frame = catalog.frame

    assert list(frame.columns) == NORMALIZED_COLUMNS
    assert len(frame) == 544
    assert frame["source_file"].nunique() == 8
    assert set(frame["series_type"]) == {
        "urbanization_revised_series",
        "yearbook_snapshot",
    }


def test_maps_yearbook_filename_to_observation_year(catalog: PopulationDataCatalog) -> None:
    frame = catalog.frame
    early = frame[frame["source_file"] == "2018_2_8.csv"]
    late = frame[frame["source_file"] == "2025_2_7.csv"]

    assert set(early["year"]) == {2017}
    assert set(early["yearbook_year"].dropna().astype(int)) == {2018}
    assert set(late["year"]) == {2024}
    assert set(late["yearbook_year"].dropna().astype(int)) == {2025}


def test_loads_mixed_source_encodings(catalog: PopulationDataCatalog) -> None:
    frame = catalog.frame
    gb18030_source = frame[frame["source_file"] == "2022_2_7.csv"]

    assert len(gb18030_source) == 32
    assert "全国" in set(gb18030_source["region"])


def test_preserves_both_urban_share_series(catalog: PopulationDataCatalog) -> None:
    frame = catalog.frame
    rows = frame[
        (frame["region"] == "广东") & (frame["year"] == 2018) & frame["urban_share_pct"].notna()
    ]

    values = dict(zip(rows["series_type"], rows["urban_share_pct"], strict=True))
    assert values["urbanization_revised_series"] == pytest.approx(71.81)
    assert values["yearbook_snapshot"] == pytest.approx(70.7)


def test_catalog_reports_metric_years_and_missing_2020(catalog: PopulationDataCatalog) -> None:
    info = catalog.catalog_info()
    by_name = {metric.name: metric for metric in info.metrics}

    assert len(info.regions) == 32
    assert by_name["urban_share"].available_years == list(range(2015, 2025))
    assert by_name["urban_share"].missing_years == []
    assert by_name["natural_growth_rate"].available_years == [
        2017,
        2018,
        2019,
        2021,
        2022,
        2023,
        2024,
    ]
    assert by_name["natural_growth_rate"].missing_years == [2020]
    assert any("2020" in note for note in info.data_notes)


def test_bundled_data_has_no_validation_errors(catalog: PopulationDataCatalog) -> None:
    report = catalog.validation_report

    assert report.is_valid
    assert report.errors == []
    assert all(issue.severity == "warning" for issue in report.issues)


def test_default_data_directory_works() -> None:
    catalog = PopulationDataCatalog()

    assert len(catalog.frame) == 544
    assert catalog.data_dir.name == "population"


def test_frame_property_is_defensive_copy(catalog: PopulationDataCatalog) -> None:
    first = catalog.frame
    first.loc[0, "region"] = "changed"

    assert catalog.frame.loc[0, "region"] != "changed"


def test_records_are_typed_models(catalog: PopulationDataCatalog) -> None:
    records = catalog.records()

    assert len(records) == 544
    assert records[0].region
    assert records[0].source_file


def test_missing_data_directory_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(DataDirectoryError, match="does not exist"):
        PopulationDataCatalog(tmp_path / "missing")


def test_missing_required_column_is_rejected(tmp_path: Path) -> None:
    data_dir = tmp_path / "population"
    detail_dir = data_dir / "2-8 分地区人口的城乡构成和出生率、死亡率、自然增长率"
    detail_dir.mkdir(parents=True)
    pd.DataFrame({"not_region": ["全国"], "2015": [1]}).to_csv(
        data_dir / "2-6 分地区年末城镇人口比重.csv",
        index=False,
        encoding="utf-8",
    )

    with pytest.raises(DataSchemaError, match="missing required columns"):
        PopulationDataCatalog(data_dir)
