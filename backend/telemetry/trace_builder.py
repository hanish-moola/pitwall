"""Distance-normalized lap trace builder (plan.md section 15, 16).

Timestamp is not a valid coordinate for comparing two laps -- two laps
with different lap times are at different physical locations at the
same elapsed timestamp. This module resamples a lap's raw canonical
telemetry onto a fixed track-distance grid so the frontend can overlay
laps by distance instead.
"""

import bisect

from .canonical import CanonicalTelemetrySample

# Fields interpolated linearly between the two bracketing samples.
_CONTINUOUS_FIELDS = ("speed_kph", "throttle", "brake", "steering", "g_lateral", "g_longitudinal", "rpm")

# Fields carried forward from the nearest sample at-or-before the target
# distance (last-known-state), never interpolated.
_DISCRETE_FIELDS = ("gear", "drs")


def _interpolate(x: float, x0: float, y0: float, x1: float, y1: float) -> float:
    """Linear interpolation of y at x, between (x0, y0) and (x1, y1)."""
    if x1 == x0:
        return y0
    t = (x - x0) / (x1 - x0)
    return y0 + t * (y1 - y0)


def _bracket(distances: list[float], target: float) -> tuple[int, int]:
    """Return (lo_idx, hi_idx) bracketing `target` in a sorted `distances` list.

    Clamps to the ends of the array when target is outside the observed
    range, so callers always get a valid pair of indices to interpolate
    or select nearest-state from.
    """
    n = len(distances)
    if n == 1:
        return 0, 0

    idx = bisect.bisect_left(distances, target)

    if idx <= 0:
        return 0, 1
    if idx >= n:
        return n - 2, n - 1

    if distances[idx] == target:
        return idx, idx

    return idx - 1, idx


def build_lap_trace(samples: list[CanonicalTelemetrySample], resolution_m: float = 5.0) -> list[dict]:
    """Resample canonical telemetry onto a fixed-distance grid.

    Continuous fields (speed/throttle/brake/steering/g-forces/elapsed
    time) are linearly interpolated between the two bracketing raw
    samples. Discrete fields (gear, drs) use the nearest-preceding
    sample's value (last-known-state) rather than interpolation.
    """
    if not samples:
        return []

    ordered = sorted(samples, key=lambda s: s.lap_distance_m)
    distances = [s.lap_distance_m for s in ordered]
    t0 = ordered[0].session_time_s

    max_distance = distances[-1]
    trace: list[dict] = []

    target = 0.0
    while target <= max_distance:
        lo, hi = _bracket(distances, target)
        lo_sample, hi_sample = ordered[lo], ordered[hi]

        row: dict = {"distance_m": int(round(target))}

        for field in _CONTINUOUS_FIELDS:
            row[field] = _interpolate(
                target, distances[lo], getattr(lo_sample, field), distances[hi], getattr(hi_sample, field)
            )

        row["rpm"] = round(row["rpm"])

        elapsed_lo = (lo_sample.session_time_s - t0) * 1000.0
        elapsed_hi = (hi_sample.session_time_s - t0) * 1000.0
        row["elapsed_time_ms"] = round(
            _interpolate(target, distances[lo], elapsed_lo, distances[hi], elapsed_hi)
        )

        # Last-known-state: the bracketing sample at or immediately
        # before the target distance (falls back to `lo` at the start
        # of the lap where there is no preceding sample).
        state_sample = lo_sample if distances[lo] <= target else ordered[max(lo - 1, 0)]
        for field in _DISCRETE_FIELDS:
            row[field] = getattr(state_sample, field)
        row["drs"] = bool(row["drs"])

        slip_values = [v for v in (state_sample.wheel_slip_rl, state_sample.wheel_slip_rr) if v is not None]
        row["wheel_slip_rear_avg"] = sum(slip_values) / len(slip_values) if slip_values else None

        trace.append(row)
        target += resolution_m

    return trace
