"""Parquet reader with column projection and distance-range filtering (plan.md section 24)."""

from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq


def _build_filters(min_distance_m: float | None, max_distance_m: float | None) -> list | None:
    filters = []
    if min_distance_m is not None:
        filters.append(("lap_distance_m", ">=", min_distance_m))
    if max_distance_m is not None:
        filters.append(("lap_distance_m", "<=", max_distance_m))
    return filters or None


def read_lap_parquet(
    path: str | Path,
    columns: list[str] | None = None,
    min_distance_m: float | None = None,
    max_distance_m: float | None = None,
) -> pa.Table:
    """Read a lap's Parquet file with column projection and optional distance filtering."""
    filters = _build_filters(min_distance_m, max_distance_m)
    return pq.read_table(str(path), columns=columns, filters=filters)


def read_lap_parquet_as_records(
    path: str | Path,
    columns: list[str] | None = None,
    min_distance_m: float | None = None,
    max_distance_m: float | None = None,
) -> list[dict]:
    """Convenience wrapper returning a list of plain dicts."""
    table = read_lap_parquet(
        path, columns=columns, min_distance_m=min_distance_m, max_distance_m=max_distance_m
    )
    return table.to_pylist()
