"""Cheap upload preflight checks before the expensive evaluation pipeline.

These checks are intentionally conservative. They catch structural problems
(empty files, duplicate columns, missing identifiers, oversized row counts) at
the HTTP boundary; the report pipeline still performs full schema and value
validation.
"""

from __future__ import annotations

import csv
from pathlib import Path

REQUIRED_LOG_COLUMNS = {
    "application_id",
    "decision_time",
    "action",
    "score",
    "amount",
}


def _read_columns(path: Path) -> tuple[list[str], int]:
    suffix = path.suffix.lower()
    if suffix == ".parquet":
        try:
            import pyarrow.parquet as pq
        except ImportError as exc:
            raise ValueError(
                "parquet support is not installed in this deployment; upload CSV"
            ) from exc
        parquet = pq.ParquetFile(path)
        return list(parquet.schema_arrow.names), int(parquet.metadata.num_rows)
    if suffix == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            header = handle.readline()
            if not header.strip():
                raise ValueError("file has no header")
            columns = next(csv.reader([header]))
            rows = sum(1 for _ in handle)
        return columns, rows
    raise ValueError("only .csv or .parquet files are supported")


def _check_structure(
    path: Path, *, kind: str, max_rows: int, max_bytes: int
) -> set[str]:
    if not path.exists() or path.stat().st_size == 0:
        raise ValueError(f"{kind} file is empty")
    if path.stat().st_size > max_bytes:
        raise ValueError(
            f"{kind} file exceeds the {max_bytes // (1024 * 1024)} MB limit"
        )
    columns, rows = _read_columns(path)
    if len(columns) != len(set(columns)):
        raise ValueError(f"{kind} file has duplicate column names")
    if rows > max_rows:
        raise ValueError(
            f"{kind} file has more than {max_rows:,} rows; split or sample it first"
        )
    if rows == 0:
        raise ValueError(f"{kind} file has no data rows")
    return set(columns)


def preflight_log(path: Path, *, max_rows: int, max_bytes: int) -> None:
    columns = _check_structure(
        path, kind="decision log", max_rows=max_rows, max_bytes=max_bytes
    )
    missing = sorted(REQUIRED_LOG_COLUMNS - columns)
    if missing:
        raise ValueError(f"decision log is missing required columns: {missing}")


def preflight_candidate(path: Path, *, max_rows: int, max_bytes: int) -> None:
    columns = _check_structure(
        path, kind="candidate file", max_rows=max_rows, max_bytes=max_bytes
    )
    if "application_id" not in columns:
        raise ValueError("candidate file must contain application_id")
    if "action" not in columns and "score" not in columns:
        raise ValueError("candidate file must contain action or score")
