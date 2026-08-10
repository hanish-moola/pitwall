"""Braking-point derivation (plan.md section 20).

Deterministic, threshold-based zone detection. One-frame noise is
filtered out by requiring a minimum sustained run length. Thresholds
are function parameters (backed by centrally-defined defaults in
thresholds.py) rather than being hardcoded at each call site.
"""

from .canonical import CanonicalTelemetrySample
from .thresholds import BRAKING_THRESHOLD, BRAKING_ZONE_MIN_SUSTAINED_SAMPLES


def detect_braking_zones(
    samples: list[CanonicalTelemetrySample],
    threshold: float = BRAKING_THRESHOLD,
    min_sustained_samples: int = BRAKING_ZONE_MIN_SUSTAINED_SAMPLES,
) -> list[dict]:
    """Detect sustained braking zones from ordered canonical telemetry.

    A zone is a run of >= `min_sustained_samples` consecutive samples
    (ordered by sample_seq) with brake >= threshold. Shorter runs are
    treated as noise and dropped.
    """
    ordered = sorted(samples, key=lambda s: s.sample_seq)

    zones: list[dict] = []
    run: list[CanonicalTelemetrySample] = []

    def _flush():
        if len(run) >= min_sustained_samples:
            zones.append(
                {
                    "start_distance_m": run[0].lap_distance_m,
                    "end_distance_m": run[-1].lap_distance_m,
                    "start_session_time_s": run[0].session_time_s,
                    "end_session_time_s": run[-1].session_time_s,
                }
            )

    for sample in ordered:
        if sample.brake >= threshold:
            run.append(sample)
        else:
            _flush()
            run = []

    _flush()

    return zones
