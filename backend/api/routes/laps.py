"""Lap, trace, telemetry, and comparison API endpoints (plan.md sections 23-25)."""

import uuid
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from ...storage import (
    async_session_factory,
    LapRepository,
    LapTelemetryAssetRepository,
    LapTraceRepository,
)
from ...storage.parquet.object_store import LocalFilesystemTelemetryStore
from ...config import get_settings
from ...telemetry.delta import compute_lap_delta
from ...udp.constants import TYRE_COMPOUND_NAMES

router = APIRouter(prefix="/laps", tags=["laps"])
settings = get_settings()
_object_store = LocalFilesystemTelemetryStore(settings.telemetry_storage_path)


def _to_lap_overview(lap) -> dict:
    """Plan.md section 23 shape: basic lap details, no raw telemetry read."""
    return {
        "lapId": str(lap.lap_id),
        "sessionId": str(lap.session_id),
        "lapNumber": lap.lap_number,
        "lapAttempt": lap.lap_attempt,
        "lapTimeMs": lap.lap_time_ms,
        "sectors": {
            "s1": lap.sector_1_time_ms,
            "s2": lap.sector_2_time_ms,
            "s3": lap.sector_3_time_ms,
        },
        "valid": lap.is_valid,
        "superseded": lap.is_superseded,
        "supersededReason": lap.superseded_reason,
        "tyres": {
            "actualCompound": lap.actual_tyre_compound,
            "visualCompound": lap.visual_tyre_compound,
            "compoundName": TYRE_COMPOUND_NAMES.get(lap.visual_tyre_compound, "Unknown"),
            "ageLaps": lap.tyre_age_laps,
        },
        "conditions": {
            "trackTempAvgC": lap.track_temperature_avg_c,
            "airTempAvgC": lap.air_temperature_avg_c,
            "weatherMode": lap.weather_mode,
        },
        "fuel": {
            "startKg": lap.fuel_start_kg,
            "endKg": lap.fuel_end_kg,
            "usedKg": lap.fuel_used_kg,
        },
        "performance": {
            "maxSpeedKph": lap.max_speed_kph,
            "avgSpeedKph": lap.average_speed_kph,
            "maxRpm": lap.max_rpm,
            "avgRpm": lap.average_rpm,
            "fullThrottlePct": lap.full_throttle_pct,
            "brakingPct": lap.braking_pct,
            "coastingPct": lap.coasting_pct,
            "drsActivePct": lap.drs_active_pct,
            "maxLateralG": lap.max_lateral_g,
            "maxLongitudinalG": lap.max_longitudinal_g,
        },
        "telemetrySampleCount": lap.telemetry_sample_count,
    }


class CompareResponse(BaseModel):
    referenceLap: dict
    comparisonLap: dict
    summary: dict
    trace: List[dict]


@router.get("/compare", response_model=CompareResponse)
async def compare_laps(
    reference_lap_id: uuid.UUID = Query(..., alias="referenceLapId"),
    comparison_lap_id: uuid.UUID = Query(..., alias="comparisonLapId"),
):
    """Compare two laps by track distance (plan.md section 25).

    Registered before /{lap_id} routes below so the literal "compare"
    path segment isn't swallowed by the {lap_id} UUID path parameter.
    """
    async with async_session_factory() as db:
        lap_repo = LapRepository(db)
        trace_repo = LapTraceRepository(db)

        reference_lap = await lap_repo.get_by_id(reference_lap_id)
        comparison_lap = await lap_repo.get_by_id(comparison_lap_id)
        if reference_lap is None:
            raise HTTPException(status_code=404, detail="Reference lap not found")
        if comparison_lap is None:
            raise HTTPException(status_code=404, detail="Comparison lap not found")

        reference_points = await trace_repo.get_lap_trace(reference_lap_id)
        comparison_points = await trace_repo.get_lap_trace(comparison_lap_id)

    reference_trace = [
        {
            "distance_m": p.distance_m,
            "elapsed_time_ms": p.elapsed_time_ms,
            "speed_kph": p.speed_kph,
        }
        for p in reference_points
    ]
    comparison_trace = [
        {
            "distance_m": p.distance_m,
            "elapsed_time_ms": p.elapsed_time_ms,
            "speed_kph": p.speed_kph,
        }
        for p in comparison_points
    ]

    delta = compute_lap_delta(reference_trace, comparison_trace)

    def sector_delta(ref_field: str, comp_field: str) -> Optional[int]:
        ref_val = getattr(reference_lap, ref_field)
        comp_val = getattr(comparison_lap, comp_field)
        if ref_val is None or comp_val is None:
            return None
        return comp_val - ref_val

    lap_time_delta = None
    if reference_lap.lap_time_ms is not None and comparison_lap.lap_time_ms is not None:
        lap_time_delta = comparison_lap.lap_time_ms - reference_lap.lap_time_ms

    return CompareResponse(
        referenceLap=_to_lap_overview(reference_lap),
        comparisonLap=_to_lap_overview(comparison_lap),
        summary={
            "lapTimeDeltaMs": lap_time_delta,
            "sector1DeltaMs": sector_delta("sector_1_time_ms", "sector_1_time_ms"),
            "sector2DeltaMs": sector_delta("sector_2_time_ms", "sector_2_time_ms"),
            "sector3DeltaMs": sector_delta("sector_3_time_ms", "sector_3_time_ms"),
        },
        trace=[
            {
                "distanceM": d["distance_m"],
                "deltaMs": d["delta_ms"],
                "referenceSpeed": d["reference_speed_kph"],
                "comparisonSpeed": d["comparison_speed_kph"],
            }
            for d in delta
        ],
    )


@router.get("/{lap_id}")
async def get_lap(lap_id: uuid.UUID):
    """Basic lap details endpoint. Relational only (plan.md section 23)."""
    async with async_session_factory() as db:
        repo = LapRepository(db)
        lap = await repo.get_by_id(lap_id)
        if lap is None:
            raise HTTPException(status_code=404, detail="Lap not found")
        return _to_lap_overview(lap)


@router.get("/{lap_id}/trace")
async def get_lap_trace(lap_id: uuid.UUID):
    """Distance-normalized, downsampled trace for charting (plan.md section 16)."""
    async with async_session_factory() as db:
        lap_repo = LapRepository(db)
        trace_repo = LapTraceRepository(db)

        lap = await lap_repo.get_by_id(lap_id)
        if lap is None:
            raise HTTPException(status_code=404, detail="Lap not found")

        points = await trace_repo.get_lap_trace(lap_id)
        return {
            "lapId": str(lap_id),
            "trace": [
                {
                    "distanceM": p.distance_m,
                    "elapsedTimeMs": p.elapsed_time_ms,
                    "speedKph": p.speed_kph,
                    "throttle": p.throttle,
                    "brake": p.brake,
                    "steering": p.steering,
                    "gear": p.gear,
                    "rpm": p.rpm,
                    "drs": p.drs,
                    "gLateral": p.g_lateral,
                    "gLongitudinal": p.g_longitudinal,
                    "wheelSlipRearAvg": p.wheel_slip_rear_avg,
                }
                for p in points
            ],
        }


@router.get("/{lap_id}/telemetry")
async def get_lap_telemetry(
    lap_id: uuid.UUID,
    fields: Optional[str] = Query(
        None, description="Comma-separated column names to project, e.g. distance,speed,throttle"
    ),
    from_distance: Optional[float] = Query(None, alias="fromDistance"),
    to_distance: Optional[float] = Query(None, alias="toDistance"),
):
    """Raw ~60Hz telemetry for one lap, read from Parquet with column
    projection and optional distance-range filtering (plan.md section 24).
    """
    async with async_session_factory() as db:
        lap_repo = LapRepository(db)
        asset_repo = LapTelemetryAssetRepository(db)

        lap = await lap_repo.get_by_id(lap_id)
        if lap is None:
            raise HTTPException(status_code=404, detail="Lap not found")

        asset = await asset_repo.get_by_lap_id(lap_id)
        if asset is None:
            raise HTTPException(status_code=404, detail="No telemetry asset for this lap")

    columns = [c.strip() for c in fields.split(",")] if fields else None

    records = await _object_store.read_lap(
        asset.storage_uri,
        columns=columns,
        min_distance_m=from_distance,
        max_distance_m=to_distance,
    )

    return {
        "lapId": str(lap_id),
        "schemaVersion": asset.schema_version,
        "sampleCount": len(records),
        "samples": records,
    }
