"""TelemetryObjectStore interface (plan.md section 42).

Kept swap-friendly: LocalFilesystemTelemetryStore is the only
implementation today; S3/R2/MinIO/Azure Blob backends can implement the
same Protocol later without touching callers.
"""

import asyncio
import os
from pathlib import Path
from typing import Optional, Protocol

from .reader import read_lap_parquet_as_records
from .writer import write_lap_parquet_atomic


class TelemetryObjectStore(Protocol):
    async def write_lap(self, session_id: str, lap_id: str, samples: list[dict]) -> str: ...

    async def write_lap_with_stats(
        self, session_id: str, lap_id: str, samples: list[dict]
    ) -> dict: ...

    async def read_lap(
        self,
        storage_uri: str,
        columns: Optional[list[str]] = None,
        min_distance_m: Optional[float] = None,
        max_distance_m: Optional[float] = None,
    ) -> list[dict]: ...

    async def delete_lap(self, storage_uri: str) -> None: ...

    async def exists(self, storage_uri: str) -> bool: ...


def _compute_stats(samples: list[dict]) -> dict:
    session_times = [s["session_time_s"] for s in samples]
    distances = [s["lap_distance_m"] for s in samples]
    return {
        "sample_count": len(samples),
        "min_session_time_s": min(session_times) if session_times else None,
        "max_session_time_s": max(session_times) if session_times else None,
        "min_lap_distance_m": min(distances) if distances else None,
        "max_lap_distance_m": max(distances) if distances else None,
    }


class LocalFilesystemTelemetryStore:
    """Local-disk implementation of TelemetryObjectStore.

    Layout: <base_path>/telemetry/session_id=<UUID>/lap_id=<UUID>/telemetry.parquet
    storage_uri is the absolute filesystem path to that file.
    """

    def __init__(self, base_path: str | Path):
        self._base_path = Path(base_path)

    def _lap_path(self, session_id: str, lap_id: str) -> Path:
        return (
            self._base_path
            / "telemetry"
            / f"session_id={session_id}"
            / f"lap_id={lap_id}"
            / "telemetry.parquet"
        )

    async def write_lap(self, session_id: str, lap_id: str, samples: list[dict]) -> str:
        path = self._lap_path(session_id, lap_id)
        final_path, _size = await asyncio.to_thread(write_lap_parquet_atomic, samples, path)
        return final_path

    async def write_lap_with_stats(
        self, session_id: str, lap_id: str, samples: list[dict]
    ) -> dict:
        path = self._lap_path(session_id, lap_id)
        final_path, size_bytes = await asyncio.to_thread(
            write_lap_parquet_atomic, samples, path
        )
        stats = _compute_stats(samples)
        return {
            "storage_uri": final_path,
            "parquet_size_bytes": size_bytes,
            **stats,
        }

    async def read_lap(
        self,
        storage_uri: str,
        columns: Optional[list[str]] = None,
        min_distance_m: Optional[float] = None,
        max_distance_m: Optional[float] = None,
    ) -> list[dict]:
        return await asyncio.to_thread(
            read_lap_parquet_as_records,
            storage_uri,
            columns,
            min_distance_m,
            max_distance_m,
        )

    async def delete_lap(self, storage_uri: str) -> None:
        def _delete():
            path = Path(storage_uri)
            if path.exists():
                path.unlink()

        await asyncio.to_thread(_delete)

    async def exists(self, storage_uri: str) -> bool:
        return await asyncio.to_thread(os.path.exists, storage_uri)
