"""Lap summary aggregate calculation (plan.md section 6, 21).

Computes the aggregate columns stored on the `laps` table from a
completed lap's canonical telemetry samples, so the API never has to
recompute these from raw telemetry on every request.
"""

from .canonical import CanonicalTelemetrySample
from .thresholds import (
    BRAKING_THRESHOLD,
    COASTING_BRAKE_THRESHOLD,
    COASTING_THROTTLE_THRESHOLD,
    FULL_THROTTLE_THRESHOLD,
)


def _avg(values: list[float]) -> float | None:
    return sum(values) / len(values) if values else None


def compute_lap_summary(samples: list[CanonicalTelemetrySample]) -> dict:
    """Compute aggregate lap metrics from canonical telemetry samples.

    Returns a dict of `laps` table columns. Safe to call with an empty
    list (e.g. a lap with no captured telemetry) -- returns None/0 for
    everything rather than raising.
    """
    count = len(samples)

    if count == 0:
        return {
            "max_speed_kph": None,
            "average_speed_kph": None,
            "max_rpm": None,
            "average_rpm": None,
            "full_throttle_pct": None,
            "braking_pct": None,
            "coasting_pct": None,
            "drs_active_pct": None,
            "max_lateral_g": None,
            "max_longitudinal_g": None,
            "avg_tyre_surface_temp_fl": None,
            "avg_tyre_surface_temp_fr": None,
            "avg_tyre_surface_temp_rl": None,
            "avg_tyre_surface_temp_rr": None,
            "avg_tyre_inner_temp_fl": None,
            "avg_tyre_inner_temp_fr": None,
            "avg_tyre_inner_temp_rl": None,
            "avg_tyre_inner_temp_rr": None,
            "telemetry_sample_count": 0,
        }

    full_throttle_samples = sum(1 for s in samples if s.throttle >= FULL_THROTTLE_THRESHOLD)
    braking_samples = sum(1 for s in samples if s.brake >= BRAKING_THRESHOLD)
    coasting_samples = sum(
        1
        for s in samples
        if s.throttle < COASTING_THROTTLE_THRESHOLD and s.brake < COASTING_BRAKE_THRESHOLD
    )
    drs_active_samples = sum(1 for s in samples if s.drs)

    return {
        "max_speed_kph": max(s.speed_kph for s in samples),
        "average_speed_kph": _avg([s.speed_kph for s in samples]),
        "max_rpm": max(s.rpm for s in samples),
        "average_rpm": _avg([s.rpm for s in samples]),
        "full_throttle_pct": full_throttle_samples / count,
        "braking_pct": braking_samples / count,
        "coasting_pct": coasting_samples / count,
        "drs_active_pct": drs_active_samples / count,
        "max_lateral_g": max(abs(s.g_lateral) for s in samples),
        "max_longitudinal_g": max(abs(s.g_longitudinal) for s in samples),
        "avg_tyre_surface_temp_fl": _avg([s.tyre_surface_temperature_fl for s in samples]),
        "avg_tyre_surface_temp_fr": _avg([s.tyre_surface_temperature_fr for s in samples]),
        "avg_tyre_surface_temp_rl": _avg([s.tyre_surface_temperature_rl for s in samples]),
        "avg_tyre_surface_temp_rr": _avg([s.tyre_surface_temperature_rr for s in samples]),
        "avg_tyre_inner_temp_fl": _avg([s.tyre_inner_temperature_fl for s in samples]),
        "avg_tyre_inner_temp_fr": _avg([s.tyre_inner_temperature_fr for s in samples]),
        "avg_tyre_inner_temp_rl": _avg([s.tyre_inner_temperature_rl for s in samples]),
        "avg_tyre_inner_temp_rr": _avg([s.tyre_inner_temperature_rr for s in samples]),
        "telemetry_sample_count": count,
    }
