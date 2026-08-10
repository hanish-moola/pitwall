"""Telemetry ingestion pipeline: UDP packets -> canonical samples -> persistence.

See plan.md sections 26-29. The public entry point is
`TelemetryIngestionPipeline` in `pipeline.py`, which replaces the old
ad-hoc `TelemetryProcessor` in backend/main.py.
"""

from .pipeline import TelemetryIngestionPipeline

__all__ = ["TelemetryIngestionPipeline"]
