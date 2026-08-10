"""Canonical player telemetry sample.

One row = one player-car observation at one sample within one lap
(plan.md section 11). This is the stable analytical model that the
ingestion pipeline builds from the most recent values of each UDP
packet stream, and everything downstream (Parquet writer, lap summary,
trace builder, delta, braking analysis) depends only on this shape --
never on raw packet structures.
"""

from dataclasses import dataclass, asdict
from typing import Optional


@dataclass(slots=True)
class CanonicalTelemetrySample:
    lap_id: str
    sample_seq: int

    session_time_s: float
    frame_identifier: int
    overall_frame_identifier: int

    lap_distance_m: float

    speed_kph: int
    throttle: float
    brake: float
    steering: float
    clutch: float

    gear: int
    rpm: int
    drs: int

    world_x: float
    world_y: float
    world_z: float

    velocity_x: float
    velocity_y: float
    velocity_z: float

    g_lateral: float
    g_longitudinal: float
    g_vertical: float

    yaw: float
    pitch: float
    roll: float

    brake_temperature_fl: float
    brake_temperature_fr: float
    brake_temperature_rl: float
    brake_temperature_rr: float

    tyre_surface_temperature_fl: float
    tyre_surface_temperature_fr: float
    tyre_surface_temperature_rl: float
    tyre_surface_temperature_rr: float

    tyre_inner_temperature_fl: float
    tyre_inner_temperature_fr: float
    tyre_inner_temperature_rl: float
    tyre_inner_temperature_rr: float

    tyre_pressure_fl: float
    tyre_pressure_fr: float
    tyre_pressure_rl: float
    tyre_pressure_rr: float

    ers_energy_j: float
    fuel_kg: float

    wheel_speed_fl: Optional[float] = None
    wheel_speed_fr: Optional[float] = None
    wheel_speed_rl: Optional[float] = None
    wheel_speed_rr: Optional[float] = None

    wheel_slip_fl: Optional[float] = None
    wheel_slip_fr: Optional[float] = None
    wheel_slip_rl: Optional[float] = None
    wheel_slip_rr: Optional[float] = None

    suspension_position_fl: Optional[float] = None
    suspension_position_fr: Optional[float] = None
    suspension_position_rl: Optional[float] = None
    suspension_position_rr: Optional[float] = None

    suspension_velocity_fl: Optional[float] = None
    suspension_velocity_fr: Optional[float] = None
    suspension_velocity_rl: Optional[float] = None
    suspension_velocity_rr: Optional[float] = None

    ers_mode: Optional[int] = None

    def to_dict(self) -> dict:
        """Flat dict with exactly the dataclass field names.

        The Parquet writer and downstream analysis functions key off of
        these names directly, so do not rename fields here without
        updating them.
        """
        return asdict(self)
