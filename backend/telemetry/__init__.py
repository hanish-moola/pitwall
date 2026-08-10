"""Canonical telemetry model and derived-data analysis functions.

Decouples the analytical storage schema from the raw F1 UDP packet design
(plan.md section 27). Everything downstream (Parquet writer, lap summaries,
distance-normalized traces, delta comparisons, corner/braking analysis)
consumes `CanonicalTelemetrySample`, never raw packet structures.
"""

from .canonical import CanonicalTelemetrySample

__all__ = ["CanonicalTelemetrySample"]
