"""Pyarrow schema for canonical player telemetry (plan.md sections 11, 13, 31).

One Parquet file holds one lap's ~60Hz canonical telemetry samples
(backend.telemetry.canonical.CanonicalTelemetrySample.to_dict()).

Field provenance:
- Always observed directly at the sample frame: session_time_s,
  frame_identifier, overall_frame_identifier, lap_distance_m, speed_kph,
  throttle, brake, steering, clutch, gear, rpm, drs, world/velocity/g/
  yaw/pitch/roll, brake/tyre temperatures & pressures, fuel_kg,
  ers_energy_j.
- Carried forward from the last packet of that stream when a source
  arrives less frequently than the sample clock (e.g. car status ->
  ers_mode, fuel_kg).
- Not currently captured by the UDP decoder (backend/udp/packets.py does
  not parse wheel speed, wheel slip, or suspension data yet): all
  wheel_speed_*, wheel_slip_*, suspension_position_*, suspension_velocity_*
  columns. These are nullable and will be populated once the decoder
  supports them, without a schema migration.

SCHEMA_VERSION must be bumped whenever a column is added, removed, or
its type changes, and persisted alongside each asset
(lap_telemetry_assets.schema_version).
"""

import pyarrow as pa

SCHEMA_VERSION = 1

_WHEEL_SUFFIXES = ("fl", "fr", "rl", "rr")


def _wheel_fields(prefix: str, dtype: pa.DataType, nullable: bool) -> list[pa.Field]:
    return [pa.field(f"{prefix}_{suffix}", dtype, nullable=nullable) for suffix in _WHEEL_SUFFIXES]


def build_schema() -> pa.Schema:
    """Build the flat pyarrow schema for one canonical telemetry sample row."""
    fields: list[pa.Field] = [
        pa.field("lap_id", pa.string(), nullable=False),
        pa.field("sample_seq", pa.int32(), nullable=False),
        pa.field("session_time_s", pa.float32(), nullable=False),
        pa.field("frame_identifier", pa.int32(), nullable=False),
        pa.field("overall_frame_identifier", pa.int32(), nullable=False),
        pa.field("lap_distance_m", pa.float32(), nullable=False),
        pa.field("speed_kph", pa.int16(), nullable=False),
        pa.field("throttle", pa.float32(), nullable=False),
        pa.field("brake", pa.float32(), nullable=False),
        pa.field("steering", pa.float32(), nullable=False),
        pa.field("clutch", pa.float32(), nullable=False),
        pa.field("gear", pa.int8(), nullable=False),
        pa.field("rpm", pa.int16(), nullable=False),
        pa.field("drs", pa.int8(), nullable=True),
        pa.field("world_x", pa.float32(), nullable=False),
        pa.field("world_y", pa.float32(), nullable=False),
        pa.field("world_z", pa.float32(), nullable=False),
        pa.field("velocity_x", pa.float32(), nullable=False),
        pa.field("velocity_y", pa.float32(), nullable=False),
        pa.field("velocity_z", pa.float32(), nullable=False),
        pa.field("g_lateral", pa.float32(), nullable=False),
        pa.field("g_longitudinal", pa.float32(), nullable=False),
        pa.field("g_vertical", pa.float32(), nullable=False),
        pa.field("yaw", pa.float32(), nullable=False),
        pa.field("pitch", pa.float32(), nullable=False),
        pa.field("roll", pa.float32(), nullable=False),
    ]

    fields += _wheel_fields("wheel_speed", pa.float32(), nullable=True)
    fields += _wheel_fields("wheel_slip", pa.float32(), nullable=True)
    fields += _wheel_fields("suspension_position", pa.float32(), nullable=True)
    fields += _wheel_fields("suspension_velocity", pa.float32(), nullable=True)
    fields += _wheel_fields("brake_temperature", pa.float32(), nullable=False)
    fields += _wheel_fields("tyre_surface_temperature", pa.float32(), nullable=False)
    fields += _wheel_fields("tyre_inner_temperature", pa.float32(), nullable=False)
    fields += _wheel_fields("tyre_pressure", pa.float32(), nullable=False)

    fields += [
        pa.field("ers_energy_j", pa.float32(), nullable=False),
        pa.field("ers_mode", pa.int8(), nullable=True),
        pa.field("fuel_kg", pa.float32(), nullable=False),
    ]

    return pa.schema(fields)
