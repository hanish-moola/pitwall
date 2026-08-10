"""Holds the most recently observed values from each UDP packet stream for
the player's car, and builds CanonicalTelemetrySample rows from them
(plan.md section 27).

Wheel index convention used by the F1 UDP telemetry packet (and mirrored
by backend/udp/packets.py): index 0=RL, 1=RR, 2=FL, 3=FR.
"""

from dataclasses import dataclass, field
from typing import Optional

from backend.telemetry.canonical import CanonicalTelemetrySample

_RL, _RR, _FL, _FR = 0, 1, 2, 3


@dataclass
class CanonicalPlayerState:
    """Latest known player-car state from each packet stream."""

    motion: Optional[dict] = None
    telemetry: Optional[dict] = None
    status: Optional[dict] = None
    lap_data: Optional[dict] = None

    def is_ready(self) -> bool:
        """Whether enough streams have been observed to build a sample."""
        return (
            self.motion is not None
            and self.telemetry is not None
            and self.status is not None
            and self.lap_data is not None
        )

    def build_sample(
        self, lap_id: str, sample_seq: int, header: dict
    ) -> Optional[CanonicalTelemetrySample]:
        """Construct one canonical sample from the latest known state.

        Returns None if a required source stream has not been observed yet
        (e.g. right after a session starts, before the first Motion/Status
        packet arrives).
        """
        if not self.is_ready():
            return None

        t = self.telemetry
        m = self.motion
        s = self.status
        ld = self.lap_data

        brakes = t.get("brakes_temperature") or [0, 0, 0, 0]
        tyres_surf = t.get("tyres_surface_temperature") or [0, 0, 0, 0]
        tyres_inner = t.get("tyres_inner_temperature") or [0, 0, 0, 0]
        tyres_press = t.get("tyres_pressure") or [0.0, 0.0, 0.0, 0.0]

        return CanonicalTelemetrySample(
            lap_id=lap_id,
            sample_seq=sample_seq,
            session_time_s=header.get("session_time", 0.0),
            frame_identifier=header.get("frame_identifier", 0),
            overall_frame_identifier=header.get("overall_frame_identifier", 0),
            lap_distance_m=ld.get("lap_distance", 0.0),
            speed_kph=t.get("speed", 0),
            throttle=t.get("throttle", 0.0),
            brake=t.get("brake", 0.0),
            steering=t.get("steer", 0.0),
            clutch=(t.get("clutch", 0) or 0) / 100.0,
            gear=t.get("gear", 0),
            rpm=t.get("engine_rpm", 0),
            drs=t.get("drs", 0),
            world_x=m.get("world_position_x", 0.0),
            world_y=m.get("world_position_y", 0.0),
            world_z=m.get("world_position_z", 0.0),
            velocity_x=m.get("world_velocity_x", 0.0),
            velocity_y=m.get("world_velocity_y", 0.0),
            velocity_z=m.get("world_velocity_z", 0.0),
            g_lateral=m.get("g_force_lateral", 0.0),
            g_longitudinal=m.get("g_force_longitudinal", 0.0),
            g_vertical=m.get("g_force_vertical", 0.0),
            yaw=m.get("yaw", 0.0),
            pitch=m.get("pitch", 0.0),
            roll=m.get("roll", 0.0),
            brake_temperature_fl=brakes[_FL],
            brake_temperature_fr=brakes[_FR],
            brake_temperature_rl=brakes[_RL],
            brake_temperature_rr=brakes[_RR],
            tyre_surface_temperature_fl=tyres_surf[_FL],
            tyre_surface_temperature_fr=tyres_surf[_FR],
            tyre_surface_temperature_rl=tyres_surf[_RL],
            tyre_surface_temperature_rr=tyres_surf[_RR],
            tyre_inner_temperature_fl=tyres_inner[_FL],
            tyre_inner_temperature_fr=tyres_inner[_FR],
            tyre_inner_temperature_rl=tyres_inner[_RL],
            tyre_inner_temperature_rr=tyres_inner[_RR],
            tyre_pressure_fl=tyres_press[_FL],
            tyre_pressure_fr=tyres_press[_FR],
            tyre_pressure_rl=tyres_press[_RL],
            tyre_pressure_rr=tyres_press[_RR],
            ers_energy_j=s.get("ers_store_energy", 0.0),
            ers_mode=s.get("ers_deploy_mode"),
            fuel_kg=s.get("fuel_in_tank", 0.0),
        )
