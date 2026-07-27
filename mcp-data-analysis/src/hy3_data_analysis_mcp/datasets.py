from __future__ import annotations

import csv
import hashlib
import json
import math
import os
from collections import OrderedDict
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any


DEFAULT_MAX_FILE_BYTES = 20 * 1024 * 1024
DEFAULT_MAX_ROWS = 100_000
DEFAULT_REGISTRY_SIZE = 16
NULL_STRINGS = {"", "null", "none", "n/a", "na", "nan", "-"}


@dataclass(frozen=True)
class Dataset:
    dataset_id: str
    source_path: str
    source_format: str
    records: list[dict[str, Any]]
    columns: list[str]


_DATASETS: OrderedDict[str, Dataset] = OrderedDict()


def _json_dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2)


def allowed_roots() -> list[Path]:
    configured = os.environ.get("DATA_ANALYSIS_ALLOWED_ROOTS", "").strip()
    values = configured.split(os.pathsep) if configured else [os.getcwd()]
    return [Path(value).expanduser().resolve() for value in values if value.strip()]


def _resolve_allowed_path(file_path: str) -> Path:
    if not file_path.strip():
        raise ValueError("file_path is required")

    path = Path(file_path).expanduser()
    if not path.is_absolute():
        path = Path.cwd() / path
    path = path.resolve()

    if not any(path == root or root in path.parents for root in allowed_roots()):
        roots = ", ".join(str(root) for root in allowed_roots())
        raise ValueError(f"file_path is outside DATA_ANALYSIS_ALLOWED_ROOTS: {roots}")
    if not path.is_file():
        raise ValueError(f"file does not exist: {path}")
    return path


def _detect_format(path: Path, requested: str) -> str:
    normalized = requested.lower().strip()
    if normalized == "auto":
        normalized = path.suffix.lower().lstrip(".")
    if normalized not in {"csv", "json"}:
        raise ValueError("format must be auto, csv, or json")
    return normalized


def _load_csv(path: Path, encoding: str, max_rows: int) -> list[dict[str, Any]]:
    with path.open("r", encoding=encoding, newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError("CSV file has no header row")
        records: list[dict[str, Any]] = []
        for index, row in enumerate(reader):
            if index >= max_rows:
                raise ValueError(f"dataset exceeds max_rows={max_rows}")
            records.append(dict(row))
    return records


def _load_json(path: Path, encoding: str, max_rows: int) -> list[dict[str, Any]]:
    with path.open("r", encoding=encoding) as handle:
        payload = json.load(handle)

    if isinstance(payload, dict) and isinstance(payload.get("records"), list):
        payload = payload["records"]
    if not isinstance(payload, list):
        raise ValueError("JSON must be an array of objects or an object with a records array")
    if len(payload) > max_rows:
        raise ValueError(f"dataset exceeds max_rows={max_rows}")
    if not all(isinstance(record, dict) for record in payload):
        raise ValueError("every JSON record must be an object")
    return [dict(record) for record in payload]


def _columns(records: list[dict[str, Any]]) -> list[str]:
    ordered: dict[str, None] = {}
    for record in records:
        for key in record:
            ordered.setdefault(str(key), None)
    return list(ordered)


def is_null(value: Any) -> bool:
    if value is None:
        return True
    return isinstance(value, str) and value.strip().lower() in NULL_STRINGS


def parse_number(value: Any) -> float | None:
    if is_null(value) or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    percent = text.endswith("%")
    if percent:
        text = text[:-1]
    for token in (",", "¥", "￥", "$", "€", "£"):
        text = text.replace(token, "")
    try:
        number = float(text)
    except ValueError:
        return None
    if not math.isfinite(number):
        return None
    return number / 100 if percent else number


def parse_date(value: Any) -> date | None:
    if is_null(value):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    normalized = text.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(normalized).date()
    except ValueError:
        pass
    for pattern in (
        "%Y/%m/%d",
        "%Y-%m-%d",
        "%Y%m%d",
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%Y-%m",
        "%Y/%m",
    ):
        try:
            return datetime.strptime(text, pattern).date()
        except ValueError:
            continue
    return None


def _infer_type(values: list[Any]) -> str:
    non_null = [value for value in values if not is_null(value)]
    if not non_null:
        return "empty"
    if all(isinstance(value, bool) or str(value).strip().lower() in {"true", "false"} for value in non_null):
        return "boolean"
    if sum(parse_number(value) is not None for value in non_null) / len(non_null) >= 0.9:
        return "number"
    if sum(parse_date(value) is not None for value in non_null) / len(non_null) >= 0.9:
        return "date"
    unique = {str(value) for value in non_null}
    if len(unique) <= 50 and len(unique) / len(non_null) <= 0.5:
        return "category"
    return "text"


def _profile(dataset: Dataset, include_sample_values: bool) -> dict[str, Any]:
    rows = dataset.records
    columns = dataset.columns
    column_profiles = []
    for column in columns:
        values = [row.get(column) for row in rows]
        non_null = [value for value in values if not is_null(value)]
        unique = {json.dumps(value, ensure_ascii=False, sort_keys=True, default=str) for value in non_null}
        item: dict[str, Any] = {
            "name": column,
            "inferred_type": _infer_type(values),
            "missing_count": len(values) - len(non_null),
            "missing_rate_pct": round((len(values) - len(non_null)) / len(values) * 100, 4)
            if values
            else 0.0,
            "unique_count": len(unique),
        }
        if include_sample_values:
            item["sample_values"] = [value for value in non_null[:3]]
        column_profiles.append(item)

    serialized_rows = [
        json.dumps({column: row.get(column) for column in columns}, sort_keys=True, default=str)
        for row in rows
    ]
    duplicate_count = len(serialized_rows) - len(set(serialized_rows))
    return {
        "dataset_id": dataset.dataset_id,
        "source": {
            "file_name": Path(dataset.source_path).name,
            "format": dataset.source_format,
        },
        "row_count": len(rows),
        "column_count": len(columns),
        "duplicate_row_count": duplicate_count,
        "columns": column_profiles,
        "suggested_columns": {
            "dates": [item["name"] for item in column_profiles if item["inferred_type"] == "date"],
            "measures": [item["name"] for item in column_profiles if item["inferred_type"] == "number"],
            "dimensions": [
                item["name"] for item in column_profiles if item["inferred_type"] in {"category", "text"}
            ],
        },
        "privacy_note": (
            "Raw rows are retained only in this server process. Sample values are omitted unless explicitly requested."
        ),
    }


def inspect_dataset(
    file_path: str,
    format: str = "auto",
    encoding: str = "utf-8-sig",
    max_rows: int = DEFAULT_MAX_ROWS,
    include_sample_values: bool = False,
) -> str:
    path = _resolve_allowed_path(file_path)
    max_bytes = int(os.environ.get("DATA_ANALYSIS_MAX_FILE_BYTES", str(DEFAULT_MAX_FILE_BYTES)))
    if path.stat().st_size > max_bytes:
        raise ValueError(f"file exceeds DATA_ANALYSIS_MAX_FILE_BYTES={max_bytes}")
    if max_rows < 1 or max_rows > DEFAULT_MAX_ROWS:
        raise ValueError(f"max_rows must be between 1 and {DEFAULT_MAX_ROWS}")

    source_format = _detect_format(path, format)
    records = (
        _load_csv(path, encoding, max_rows)
        if source_format == "csv"
        else _load_json(path, encoding, max_rows)
    )
    if not records:
        raise ValueError("dataset contains no records")

    fingerprint = f"{path}:{path.stat().st_mtime_ns}:{path.stat().st_size}:{encoding}"
    dataset_id = hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()[:16]
    dataset = Dataset(
        dataset_id=dataset_id,
        source_path=str(path),
        source_format=source_format,
        records=records,
        columns=_columns(records),
    )
    registry_size = int(
        os.environ.get("DATA_ANALYSIS_REGISTRY_SIZE", str(DEFAULT_REGISTRY_SIZE))
    )
    if registry_size < 1:
        raise ValueError("DATA_ANALYSIS_REGISTRY_SIZE must be at least 1")
    _DATASETS[dataset_id] = dataset
    _DATASETS.move_to_end(dataset_id)
    while len(_DATASETS) > registry_size:
        _DATASETS.popitem(last=False)
    return _json_dumps(_profile(dataset, include_sample_values=include_sample_values))


def get_dataset(dataset_id: str) -> Dataset:
    try:
        dataset = _DATASETS[dataset_id]
    except KeyError as exc:
        raise ValueError(
            "unknown dataset_id; call inspect_dataset in the same MCP server session first"
        ) from exc
    _DATASETS.move_to_end(dataset_id)
    return dataset


def clear_registry() -> None:
    _DATASETS.clear()
