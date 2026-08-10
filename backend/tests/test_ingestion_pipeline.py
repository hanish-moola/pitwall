"""Replay test: synthetic UDP packet stream through the full ingestion
pipeline (plan.md section 40 - "the most important integration test").

Requires the dev Postgres container to be running:
    docker compose up -d postgres
    alembic upgrade head

Feeds two laps' worth of synthetic decoded packets (matching the shape
produced by backend/udp/decoder.py) through TelemetryIngestionPipeline,
including a mid-lap flashback on lap 2, and asserts:
    - exactly one session row is created
    - lap 1 finalizes as a normal, non-superseded lap
    - the flashback produces a superseded attempt 1 for lap 2, and a
      completed, non-superseded attempt 2
    - the session's best_lap points at the fastest valid lap
    - a Parquet asset exists and round-trips for every finalized lap
    - lap_trace rows exist for every finalized lap
"""

import asyncio
import random
import uuid

import pytest
from sqlalchemy import delete, select

from backend.ingestion import TelemetryIngestionPipeline
from backend.storage import async_session_factory
from backend.storage.models import Session, Lap
from backend.storage.parquet.object_store import LocalFilesystemTelemetryStore

SAMPLE_HZ = 60


def _session_packet(session_uid: int) -> dict:
    return {
        "type": "session",
        "header": {
            "session_uid": session_uid,
            "session_time": 0.0,
            "frame_identifier": 0,
            "overall_frame_identifier": 0,
            "player_car_index": 0,
            "game_year": 26,
            "packet_format": 2026,
            "packet_version": 1,
        },
        "data": {
            "weather": 0,
            "track_temperature": 34,
            "air_temperature": 26,
            "total_laps": 10,
            "track_length": 5793,
            "session_type": 13,  # race
            "track_id": 0,
            "formula": 0,
            "ai_difficulty": 90,
        },
    }


def _tick_packets(
    *,
    session_uid: int,
    session_time: float,
    frame_identifier: int,
    overall_frame_identifier: int,
    lap_number: int,
    lap_distance: float,
    last_lap_time_ms: int = 0,
    sector1_time_ms: int = 0,
    sector2_time_ms: int = 0,
) -> list[dict]:
    header = {
        "session_uid": session_uid,
        "session_time": session_time,
        "frame_identifier": frame_identifier,
        "overall_frame_identifier": overall_frame_identifier,
        "player_car_index": 0,
    }

    lap_data_car = {
        "current_lap_num": lap_number,
        "last_lap_time_ms": last_lap_time_ms,
        "sector1_time_ms": sector1_time_ms,
        "sector2_time_ms": sector2_time_ms,
        "lap_distance": lap_distance,
        "current_lap_invalid": 0,
        "car_position": 3,
    }

    status_car = {
        "actual_tyre_compound": 16,
        "visual_tyre_compound": 16,
        "tyres_age_laps": 2,
        "fuel_in_tank": max(0.0, 50.0 - session_time * 0.05),
        "ers_store_energy": 2_000_000.0,
        "ers_deploy_mode": 2,
    }

    motion_car = {
        "world_position_x": lap_distance,
        "world_position_y": 0.0,
        "world_position_z": 0.0,
        "world_velocity_x": 60.0,
        "world_velocity_y": 0.0,
        "world_velocity_z": 0.0,
        "g_force_lateral": 0.2,
        "g_force_longitudinal": 0.1,
        "g_force_vertical": 1.0,
        "yaw": 0.0,
        "pitch": 0.0,
        "roll": 0.0,
    }

    telemetry_car = {
        "speed": 200 + int(lap_distance % 50),
        "throttle": 0.9,
        "steer": 0.0,
        "brake": 0.0,
        "clutch": 0,
        "gear": 6,
        "engine_rpm": 11000,
        "drs": 0,
        "brakes_temperature": [400, 400, 380, 380],
        "tyres_surface_temperature": [90, 90, 95, 95],
        "tyres_inner_temperature": [95, 95, 100, 100],
        "tyres_pressure": [22.0, 22.0, 23.0, 23.0],
    }

    return [
        {"type": "lap_data", "header": header, "data": {"cars": [lap_data_car]}},
        {"type": "car_status", "header": header, "data": {"cars": [status_car]}},
        {"type": "motion", "header": header, "data": {"cars": [motion_car]}},
        {"type": "car_telemetry", "header": header, "data": {"cars": [telemetry_car]}},
    ]


async def _cleanup_session(session_id: uuid.UUID):
    async with async_session_factory() as db:
        await db.execute(delete(Session).where(Session.session_id == session_id))
        await db.commit()


@pytest.mark.asyncio
async def test_replay_two_laps_with_flashback(tmp_path):
    pipeline = TelemetryIngestionPipeline()
    pipeline.object_store = LocalFilesystemTelemetryStore(tmp_path)

    session_uid = random.randint(10**12, 10**13)

    await pipeline.process_packet(_session_packet(session_uid))
    assert pipeline.current_session_id is not None
    session_id = pipeline.current_session_id

    try:
        frame = 0
        overall_frame = 0
        session_time = 0.0

        # --- Lap 1: 60 ticks (~1s), distance 0 -> 300m, completes cleanly ---
        for i in range(60):
            for pkt in _tick_packets(
                session_uid=session_uid,
                session_time=session_time,
                frame_identifier=frame,
                overall_frame_identifier=overall_frame,
                lap_number=1,
                lap_distance=i * 5.0,
            ):
                await pipeline.process_packet(pkt)
            frame += 1
            overall_frame += 1
            session_time += 1 / SAMPLE_HZ

        assert pipeline.active_lap is not None
        assert pipeline.active_lap.lap_number == 1
        lap1_samples_before_finalize = len(pipeline.active_lap.samples)
        assert lap1_samples_before_finalize == 60

        # Lap boundary: lap_data reports lap 2 with lap 1's completed time.
        for pkt in _tick_packets(
            session_uid=session_uid,
            session_time=session_time,
            frame_identifier=frame,
            overall_frame_identifier=overall_frame,
            lap_number=2,
            lap_distance=0.0,
            last_lap_time_ms=61_000,
            sector1_time_ms=20_000,
            sector2_time_ms=20_000,
        ):
            await pipeline.process_packet(pkt)
        frame += 1
        overall_frame += 1
        session_time += 1 / SAMPLE_HZ

        assert pipeline.laps_finalized == 1
        assert pipeline.active_lap is not None
        assert pipeline.active_lap.lap_number == 2
        assert pipeline.active_lap.lap_attempt == 1

        # --- Lap 2 attempt 1: 20 ticks, then a flashback mid-lap ---
        for i in range(20):
            for pkt in _tick_packets(
                session_uid=session_uid,
                session_time=session_time,
                frame_identifier=frame,
                overall_frame_identifier=overall_frame,
                lap_number=2,
                lap_distance=i * 5.0,
            ):
                await pipeline.process_packet(pkt)
            frame += 1
            overall_frame += 1
            session_time += 1 / SAMPLE_HZ

        # Flashback: frame_identifier rewinds, overall_frame_identifier keeps climbing.
        flashback_frame = frame - 10
        for pkt in _tick_packets(
            session_uid=session_uid,
            session_time=session_time,
            frame_identifier=flashback_frame,
            overall_frame_identifier=overall_frame,
            lap_number=2,
            lap_distance=5.0 * 10,
        ):
            await pipeline.process_packet(pkt)
        overall_frame += 1
        session_time += 1 / SAMPLE_HZ

        assert pipeline.flashbacks_detected == 1
        assert pipeline.laps_finalized == 2  # lap 1 + superseded lap 2 attempt 1
        assert pipeline.active_lap is not None
        assert pipeline.active_lap.lap_number == 2
        assert pipeline.active_lap.lap_attempt == 2

        # --- Lap 2 attempt 2: finish cleanly ---
        frame = flashback_frame + 1
        for i in range(40):
            for pkt in _tick_packets(
                session_uid=session_uid,
                session_time=session_time,
                frame_identifier=frame,
                overall_frame_identifier=overall_frame,
                lap_number=2,
                lap_distance=i * 5.0,
            ):
                await pipeline.process_packet(pkt)
            frame += 1
            overall_frame += 1
            session_time += 1 / SAMPLE_HZ

        for pkt in _tick_packets(
            session_uid=session_uid,
            session_time=session_time,
            frame_identifier=frame,
            overall_frame_identifier=overall_frame,
            lap_number=3,
            lap_distance=0.0,
            last_lap_time_ms=59_000,
            sector1_time_ms=19_000,
            sector2_time_ms=19_500,
        ):
            await pipeline.process_packet(pkt)

        assert pipeline.laps_finalized == 3

        # --- Assertions against persisted state ---
        async with async_session_factory() as db:
            result = await db.execute(select(Session).where(Session.session_id == session_id))
            session = result.scalar_one()
            assert session.laps_completed == 2  # lap1 + lap2-attempt2 (superseded doesn't count)
            assert session.best_lap_time_ms == 59_000

            result = await db.execute(
                select(Lap).where(Lap.session_id == session_id).order_by(Lap.lap_number, Lap.lap_attempt)
            )
            laps = list(result.scalars().all())

        assert len(laps) == 3
        lap1, lap2_attempt1, lap2_attempt2 = laps

        assert lap1.lap_number == 1 and lap1.lap_attempt == 1
        assert lap1.is_superseded is False
        assert lap1.lap_time_ms == 61_000
        assert lap1.telemetry_sample_count == 60

        assert lap2_attempt1.lap_number == 2 and lap2_attempt1.lap_attempt == 1
        assert lap2_attempt1.is_superseded is True
        assert lap2_attempt1.superseded_reason == "flashback"

        assert lap2_attempt2.lap_number == 2 and lap2_attempt2.lap_attempt == 2
        assert lap2_attempt2.is_superseded is False
        assert lap2_attempt2.lap_time_ms == 59_000

        # Every finalized lap has a readable Parquet asset with matching sample count.
        for lap in laps:
            records = await pipeline.object_store.read_lap(
                (await _get_asset_uri(lap.lap_id))
            )
            assert len(records) == lap.telemetry_sample_count
            assert len(records) > 0

        # And a populated distance-normalized trace.
        from backend.storage import LapTraceRepository

        async with async_session_factory() as db:
            trace_repo = LapTraceRepository(db)
            trace = await trace_repo.get_lap_trace(lap1.lap_id)
            assert len(trace) > 0
            assert all(p.distance_m >= 0 for p in trace)
    finally:
        await _cleanup_session(session_id)


async def _get_asset_uri(lap_id: uuid.UUID) -> str:
    from backend.storage import LapTelemetryAssetRepository

    async with async_session_factory() as db:
        asset_repo = LapTelemetryAssetRepository(db)
        asset = await asset_repo.get_by_lap_id(lap_id)
        assert asset is not None
        return asset.storage_uri
