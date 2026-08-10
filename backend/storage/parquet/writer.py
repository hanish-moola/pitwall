"""Atomic Parquet writer for one lap's canonical telemetry (plan.md section 29)."""

import os
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from .schema import build_schema

_SCHEMA = build_schema()


def write_lap_parquet_atomic(samples: list[dict], final_path: str | Path) -> tuple[str, int]:
    """Write samples to a temp file, then atomically promote to final_path.

    Returns (final_path as str, file size in bytes).
    """
    final_path = Path(final_path)
    final_path.parent.mkdir(parents=True, exist_ok=True)

    tmp_path = final_path.with_suffix(final_path.suffix + ".tmp")

    table = pa.Table.from_pylist(samples, schema=_SCHEMA)
    pq.write_table(table, tmp_path, compression="zstd")

    os.replace(tmp_path, final_path)

    return str(final_path), os.path.getsize(final_path)
