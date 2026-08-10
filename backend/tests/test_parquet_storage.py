"""Tests for the Parquet telemetry object store (plan.md section 40, storage tests)."""

import asyncio
import uuid

from backend.storage.parquet import (
    SCHEMA_VERSION,
    LocalFilesystemTelemetryStore,
    read_lap_parquet_as_records,
)
from backend.storage.parquet.writer import write_lap_parquet_atomic


def _wheel(prefix: str, base: float) -> dict:
    return {f"{prefix}_{s}": base + i for i, s in enumerate(("fl", "fr", "rl", "rr"))}


def _make_sample(lap_id: str, seq: int, distance: float) -> dict:
    row = {
        "lap_id": lap_id,
        "sample_seq": seq,
        "session_time_s": 10.0 + seq * 0.1,
        "frame_identifier": 1000 + seq,
        "overall_frame_identifier": 5000 + seq,
        "lap_distance_m": distance,
        "speed_kph": 200 + seq,
        "throttle": 0.9,
        "brake": 0.0,
        "steering": 0.1,
        "clutch": 0.0,
        "gear": 6,
        "rpm": 11000,
        "drs": 1,
        "world_x": 1.0,
        "world_y": 2.0,
        "world_z": 3.0,
        "velocity_x": 40.0,
        "velocity_y": 0.0,
        "velocity_z": 1.0,
        "g_lateral": 0.5,
        "g_longitudinal": 0.2,
        "g_vertical": 1.0,
        "yaw": 0.0,
        "pitch": 0.0,
        "roll": 0.0,
        "ers_energy_j": 2_000_000.0,
        "ers_mode": 2,
        "fuel_kg": 45.5,
    }
    for prefix in ("wheel_speed", "wheel_slip", "suspension_position", "suspension_velocity"):
        for s in ("fl", "fr", "rl", "rr"):
            row[f"{prefix}_{s}"] = None
    row.update(_wheel("brake_temperature", 300.0))
    row.update(_wheel("tyre_surface_temperature", 90.0))
    row.update(_wheel("tyre_inner_temperature", 95.0))
    row.update(_wheel("tyre_pressure", 22.0))
    return row


def _make_lap_samples(lap_id: str, n: int = 5) -> list[dict]:
    return [_make_sample(lap_id, i, distance=i * 10.0) for i in range(n)]


def test_schema_version_stable():
    assert SCHEMA_VERSION == 1


def test_write_read_round_trip(tmp_path):
    lap_id = str(uuid.uuid4())
    samples = _make_lap_samples(lap_id)

    final_path, size_bytes = write_lap_parquet_atomic(samples, tmp_path / "telemetry.parquet")

    assert size_bytes > 0
    records = read_lap_parquet_as_records(final_path)
    assert len(records) == len(samples)

    for original, read_back in zip(samples, records):
        for key, value in original.items():
            got = read_back[key]
            if value is None:
                assert got is None
            elif isinstance(value, float):
                assert got == None or abs(got - value) < 1e-3
            else:
                assert got == value


def test_column_projection(tmp_path):
    lap_id = str(uuid.uuid4())
    samples = _make_lap_samples(lap_id)
    final_path, _ = write_lap_parquet_atomic(samples, tmp_path / "telemetry.parquet")

    records = read_lap_parquet_as_records(
        final_path, columns=["lap_distance_m", "speed_kph", "throttle", "brake"]
    )

    assert len(records) == len(samples)
    for row in records:
        assert set(row.keys()) == {"lap_distance_m", "speed_kph", "throttle", "brake"}


def test_distance_range_filtering(tmp_path):
    lap_id = str(uuid.uuid4())
    samples = _make_lap_samples(lap_id, n=10)  # distances 0,10,...,90
    final_path, _ = write_lap_parquet_atomic(samples, tmp_path / "telemetry.parquet")

    records = read_lap_parquet_as_records(final_path, min_distance_m=20.0, max_distance_m=50.0)

    distances = sorted(r["lap_distance_m"] for r in records)
    assert distances == [20.0, 30.0, 40.0, 50.0]


def test_object_store_write_and_read(tmp_path):
    async def _run():
        store = LocalFilesystemTelemetryStore(tmp_path)
        session_id = str(uuid.uuid4())
        lap_id = str(uuid.uuid4())
        samples = _make_lap_samples(lap_id, n=6)

        stats = await store.write_lap_with_stats(session_id, lap_id, samples)

        assert stats["sample_count"] == 6
        assert stats["parquet_size_bytes"] > 0
        assert stats["min_lap_distance_m"] == 0.0
        assert stats["max_lap_distance_m"] == 50.0

        assert await store.exists(stats["storage_uri"]) is True

        records = await store.read_lap(stats["storage_uri"])
        assert len(records) == 6

        projected = await store.read_lap(
            stats["storage_uri"], columns=["lap_distance_m", "speed_kph"]
        )
        assert set(projected[0].keys()) == {"lap_distance_m", "speed_kph"}

        ranged = await store.read_lap(
            stats["storage_uri"], min_distance_m=10.0, max_distance_m=30.0
        )
        assert sorted(r["lap_distance_m"] for r in ranged) == [10.0, 20.0, 30.0]

        await store.delete_lap(stats["storage_uri"])
        assert await store.exists(stats["storage_uri"]) is False

    asyncio.run(_run())
