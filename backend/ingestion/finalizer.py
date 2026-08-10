"""Lap finalization: buffer -> Parquet -> DB (plan.md sections 28-29).

Write ordering is deliberate: the Parquet object is written and promoted to
its final location *before* the database transaction opens. If the DB
transaction subsequently fails, the Parquet file is still on disk and the
lap can be reconciled later; we never end up with a DB row pointing at a
telemetry file that doesn't exist.
"""

import logging
from typing import Optional

from backend.storage.parquet.object_store import TelemetryObjectStore
from backend.storage.repository import (
    LapRepository,
    LapTelemetryAssetRepository,
    LapTraceRepository,
    SessionRepository,
)
from backend.storage.models import Lap
from backend.telemetry.lap_summary import compute_lap_summary
from backend.telemetry.trace_builder import build_lap_trace

from .active_lap import ActiveLap

logger = logging.getLogger(__name__)


async def finalize_lap(
    active_lap: ActiveLap,
    *,
    object_store: TelemetryObjectStore,
    async_session_factory,
    lap_data_snapshot: dict,
    car_status_snapshot: Optional[dict],
    session_snapshot: Optional[dict],
    trace_resolution_m: float,
    schema_version: int,
    superseded: bool = False,
    superseded_reason: Optional[str] = None,
) -> Optional[Lap]:
    """Freeze, persist, and derive analytics for one completed/superseded lap attempt.

    Returns the created Lap row, or None if the lap captured zero samples
    (e.g. an instantaneous flashback right at the start line).
    """
    samples = active_lap.samples
    if not samples:
        logger.info(
            f"Skipping finalize for lap {active_lap.lap_number}.{active_lap.lap_attempt}: "
            "no samples captured"
        )
        return None

    summary = compute_lap_summary(samples)
    trace = build_lap_trace(samples, resolution_m=trace_resolution_m)

    asset_stats = await object_store.write_lap_with_stats(
        session_id=str(active_lap.session_id),
        lap_id=str(active_lap.lap_id),
        samples=[s.to_dict() for s in samples],
    )

    lap_time_ms = None
    sector_1 = sector_2 = sector_3 = None
    is_valid = not superseded
    invalid_reason = None

    if not superseded and lap_data_snapshot:
        lap_time_ms = lap_data_snapshot.get("last_lap_time_ms") or None
        sector_1 = lap_data_snapshot.get("sector1_time_ms") or None
        sector_2 = lap_data_snapshot.get("sector2_time_ms") or None
        if lap_time_ms and sector_1 is not None and sector_2 is not None:
            sector_3 = max(0, lap_time_ms - sector_1 - sector_2)
        is_valid = lap_data_snapshot.get("current_lap_invalid", 0) == 0

    fuel_start_kg = samples[0].fuel_kg
    fuel_end_kg = samples[-1].fuel_kg

    weather = session_snapshot.get("weather") if session_snapshot else None
    track_temp = session_snapshot.get("track_temperature") if session_snapshot else None
    air_temp = session_snapshot.get("air_temperature") if session_snapshot else None

    lap_fields = {
        "started_session_time_s": samples[0].session_time_s,
        "ended_session_time_s": samples[-1].session_time_s,
        "lap_time_ms": lap_time_ms,
        "sector_1_time_ms": sector_1,
        "sector_2_time_ms": sector_2,
        "sector_3_time_ms": sector_3,
        "is_valid": is_valid,
        "invalid_reason": invalid_reason,
        "is_superseded": superseded,
        "superseded_reason": superseded_reason,
        "position_start": lap_data_snapshot.get("car_position") if lap_data_snapshot else None,
        "position_end": lap_data_snapshot.get("car_position") if lap_data_snapshot else None,
        "actual_tyre_compound": (car_status_snapshot or {}).get("actual_tyre_compound"),
        "visual_tyre_compound": (car_status_snapshot or {}).get("visual_tyre_compound"),
        "tyre_age_laps": (car_status_snapshot or {}).get("tyres_age_laps"),
        "fuel_start_kg": fuel_start_kg,
        "fuel_end_kg": fuel_end_kg,
        "fuel_used_kg": max(0.0, fuel_start_kg - fuel_end_kg),
        "weather_mode": weather,
        "track_temperature_min_c": track_temp,
        "track_temperature_max_c": track_temp,
        "track_temperature_avg_c": track_temp,
        "air_temperature_min_c": air_temp,
        "air_temperature_max_c": air_temp,
        "air_temperature_avg_c": air_temp,
        "ers_start_j": samples[0].ers_energy_j,
        "ers_end_j": samples[-1].ers_energy_j,
        "ers_used_j": max(0.0, samples[0].ers_energy_j - samples[-1].ers_energy_j),
        **summary,
    }

    async with async_session_factory() as db:
        try:
            lap_repo = LapRepository(db)
            asset_repo = LapTelemetryAssetRepository(db)
            trace_repo = LapTraceRepository(db)
            session_repo = SessionRepository(db)

            lap = await lap_repo.create(
                session_id=active_lap.session_id,
                lap_number=active_lap.lap_number,
                lap_attempt=active_lap.lap_attempt,
                fields=lap_fields,
                lap_id=active_lap.lap_id,
            )

            await asset_repo.create(
                lap_id=lap.lap_id,
                fields={
                    "storage_uri": asset_stats["storage_uri"],
                    "sample_count": asset_stats["sample_count"],
                    "frequency_hz": 60.0,
                    "min_session_time_s": asset_stats["min_session_time_s"],
                    "max_session_time_s": asset_stats["max_session_time_s"],
                    "min_lap_distance_m": asset_stats["min_lap_distance_m"],
                    "max_lap_distance_m": asset_stats["max_lap_distance_m"],
                    "parquet_size_bytes": asset_stats["parquet_size_bytes"],
                    "schema_version": schema_version,
                },
            )

            if trace:
                await trace_repo.add_points_bulk(lap.lap_id, trace)

            if not superseded:
                await session_repo.increment_laps_completed(active_lap.session_id)
                if is_valid and lap_time_ms:
                    await session_repo.update_best_lap(
                        active_lap.session_id, lap.lap_id, lap_time_ms
                    )

            await db.commit()
            logger.info(
                f"Finalized lap {active_lap.lap_number}.{active_lap.lap_attempt} "
                f"({len(samples)} samples, superseded={superseded})"
            )
            return lap
        except Exception:
            await db.rollback()
            logger.error(
                f"Failed to persist lap {active_lap.lap_number}.{active_lap.lap_attempt}; "
                f"Parquet asset remains at {asset_stats['storage_uri']} for reconciliation",
                exc_info=True,
            )
            raise
