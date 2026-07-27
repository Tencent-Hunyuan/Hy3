"""In-memory dataset registry with safe local file loading.

The store reads CSV/TSV/JSON/JSONL/Parquet files with pandas, enforces file-size
and row caps, and (optionally) restricts reads to a base directory via
``HY3_DATA_DIR``. Loaded frames are kept in memory keyed by a ``dataset_id`` so
that later tool calls can reference them without re-reading the file.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .config import Config


class DataStoreError(RuntimeError):
    """Raised for user-facing data loading / lookup problems."""


@dataclass
class Dataset:
    dataset_id: str
    name: str
    path: str
    df: pd.DataFrame
    truncated: bool = False


def _slugify(text: str) -> str:
    slug = re.sub(r"[^0-9a-zA-Z_-]+", "_", text.strip()).strip("_")
    return slug or "dataset"


def _read_json_flexible(path: Path) -> pd.DataFrame:
    with open(path, "r", encoding="utf-8") as handle:
        data = json.load(handle)
    if isinstance(data, list):
        return pd.json_normalize(data)
    if isinstance(data, dict):
        # Common case: a wrapper object with a list of records under some key.
        for value in data.values():
            if isinstance(value, list):
                return pd.json_normalize(value)
        return pd.json_normalize([data])
    raise DataStoreError(
        "Unsupported JSON structure: expected a list of records or an object "
        "containing one."
    )


class DataStore:
    def __init__(self, config: Config):
        self._config = config
        self._datasets: dict[str, Dataset] = {}

    def _resolve_path(self, path: str) -> Path:
        candidate = Path(path).expanduser()
        base = self._config.data_dir
        if base:
            base_path = Path(base).expanduser().resolve()
            resolved = (
                candidate.resolve()
                if candidate.is_absolute()
                else (base_path / candidate).resolve()
            )
            try:
                resolved.relative_to(base_path)
            except ValueError as exc:
                raise DataStoreError(
                    f"Path '{path}' is outside the allowed HY3_DATA_DIR "
                    f"('{base}')."
                ) from exc
            return resolved
        return candidate.resolve()

    def _read(self, path: Path, fmt: str) -> pd.DataFrame:
        ext = path.suffix.lower()
        resolved_fmt = fmt.lower()
        if resolved_fmt == "auto":
            resolved_fmt = {
                ".csv": "csv",
                ".tsv": "tsv",
                ".json": "json",
                ".jsonl": "jsonl",
                ".ndjson": "jsonl",
                ".parquet": "parquet",
                ".pq": "parquet",
            }.get(ext, "csv")

        try:
            if resolved_fmt == "csv":
                return pd.read_csv(path)
            if resolved_fmt == "tsv":
                return pd.read_csv(path, sep="\t")
            if resolved_fmt == "jsonl":
                return pd.read_json(path, lines=True)
            if resolved_fmt == "json":
                return _read_json_flexible(path)
            if resolved_fmt == "parquet":
                return pd.read_parquet(path)
        except DataStoreError:
            raise
        except Exception as exc:  # noqa: BLE001 - surface a readable message
            raise DataStoreError(
                f"Failed to read '{path.name}' as {resolved_fmt}: {exc}"
            ) from exc

        raise DataStoreError(
            f"Unsupported format '{fmt}'. Use auto, csv, tsv, json, jsonl, or parquet."
        )

    def _make_id(self, base: str) -> str:
        slug = _slugify(base)
        if slug not in self._datasets:
            return slug
        i = 2
        while f"{slug}_{i}" in self._datasets:
            i += 1
        return f"{slug}_{i}"

    def load(self, path: str, fmt: str = "auto", name: str | None = None) -> Dataset:
        resolved = self._resolve_path(path)
        if not resolved.exists() or not resolved.is_file():
            raise DataStoreError(f"File not found: {resolved}")

        size_mb = resolved.stat().st_size / (1024 * 1024)
        if size_mb > self._config.max_file_mb:
            raise DataStoreError(
                f"File is {size_mb:.1f} MB, exceeding HY3_MAX_FILE_MB="
                f"{self._config.max_file_mb}. Increase the limit or use a smaller file."
            )

        df = self._read(resolved, fmt)
        if df.empty:
            raise DataStoreError(f"'{resolved.name}' loaded 0 rows.")

        truncated = False
        if len(df) > self._config.max_rows:
            df = df.head(self._config.max_rows)
            truncated = True

        dataset_id = self._make_id(name or resolved.stem)
        dataset = Dataset(
            dataset_id=dataset_id,
            name=name or resolved.stem,
            path=str(resolved),
            df=df,
            truncated=truncated,
        )
        self._datasets[dataset_id] = dataset
        return dataset

    def get(self, dataset_id: str) -> Dataset:
        if dataset_id not in self._datasets:
            known = ", ".join(self._datasets) or "(none loaded yet)"
            raise DataStoreError(
                f"Unknown dataset_id '{dataset_id}'. Loaded datasets: {known}. "
                "Load a file first with load_dataset, or pass a `path`."
            )
        return self._datasets[dataset_id]

    def resolve(self, dataset_id: str | None = None, path: str | None = None) -> Dataset:
        if dataset_id:
            return self.get(dataset_id)
        if path:
            return self.load(path)
        raise DataStoreError("Provide either a dataset_id or a file path.")

    def list(self) -> list[Dataset]:
        return list(self._datasets.values())
