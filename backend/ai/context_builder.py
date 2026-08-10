"""Context builder for aggregating telemetry data for AI analysis."""

from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field

from ..udp.constants import (
    TRACKS,
    TYRE_COMPOUND_NAMES,
    Weather,
    SessionType,
    ERSDeployMode,
)


@dataclass
class TelemetryContext:
    """Aggregated telemetry context for AI analysis."""

    # Session info
    session_type: int = 0
    track_id: int = -1
    current_lap: int = 0
    total_laps: int = 0
    weather: int = 0
    track_temperature: int = 25
    air_temperature: int = 25
    safety_car_status: int = 0

    # Position
    position: int = 0
    gap_to_leader_ms: int = 0
    gap_to_car_ahead_ms: int = 0

    # Tyres
    tyre_compound: int = 0
    tyre_age_laps: int = 0
    tyre_wear: Dict[str, float] = field(default_factory=dict)
    tyre_surface_temp: Dict[str, int] = field(default_factory=dict)
    tyre_inner_temp: Dict[str, int] = field(default_factory=dict)

    # Fuel
    fuel_in_tank: float = 0.0
    fuel_remaining_laps: float = 0.0

    # ERS
    ers_store_energy: float = 0.0
    ers_deploy_mode: int = 0

    # Lap times
    last_lap_time_ms: int = 0
    best_lap_time_ms: int = 0
    sector1_time_ms: int = 0
    sector2_time_ms: int = 0

    # Damage
    front_wing_damage: int = 0
    rear_wing_damage: int = 0


class ContextBuilder:
    """Builds context from live telemetry for AI consumption."""

    def __init__(self):
        self._context = TelemetryContext()
        self._last_update: Dict[str, float] = {}

    def update_session(self, data: dict):
        """Update session data."""
        self._context.session_type = data.get("session_type", 0)
        self._context.track_id = data.get("track_id", -1)
        self._context.total_laps = data.get("total_laps", 0)
        self._context.weather = data.get("weather", 0)
        self._context.track_temperature = data.get("track_temperature", 25)
        self._context.air_temperature = data.get("air_temperature", 25)
        self._context.safety_car_status = data.get("safety_car_status", 0)

    def update_lap_data(self, data: dict, player_index: int):
        """Update lap data for player car."""
        if "cars" not in data:
            return

        cars = data["cars"]
        if player_index >= len(cars):
            return

        player = cars[player_index]
        self._context.current_lap = player.get("current_lap_num", 0)
        self._context.position = player.get("car_position", 0)
        self._context.gap_to_leader_ms = player.get("delta_to_race_leader_ms", 0)
        self._context.gap_to_car_ahead_ms = player.get("delta_to_car_in_front_ms", 0)
        self._context.last_lap_time_ms = player.get("last_lap_time_ms", 0)
        self._context.sector1_time_ms = player.get("sector1_time_ms", 0)
        self._context.sector2_time_ms = player.get("sector2_time_ms", 0)

    def update_car_status(self, data: dict, player_index: int):
        """Update car status for player car."""
        if "cars" not in data:
            return

        cars = data["cars"]
        if player_index >= len(cars):
            return

        player = cars[player_index]
        self._context.tyre_compound = player.get("actual_tyre_compound", 0)
        self._context.tyre_age_laps = player.get("tyres_age_laps", 0)
        self._context.fuel_in_tank = player.get("fuel_in_tank", 0.0)
        self._context.fuel_remaining_laps = player.get("fuel_remaining_laps", 0.0)
        self._context.ers_store_energy = player.get("ers_store_energy", 0.0)
        self._context.ers_deploy_mode = player.get("ers_deploy_mode", 0)

    def update_car_telemetry(self, data: dict, player_index: int):
        """Update telemetry for player car."""
        if "cars" not in data:
            return

        cars = data["cars"]
        if player_index >= len(cars):
            return

        player = cars[player_index]

        # Tyre surface temperatures
        surface_temps = player.get("tyres_surface_temperature", [0, 0, 0, 0])
        self._context.tyre_surface_temp = {
            "rl": surface_temps[0] if len(surface_temps) > 0 else 0,
            "rr": surface_temps[1] if len(surface_temps) > 1 else 0,
            "fl": surface_temps[2] if len(surface_temps) > 2 else 0,
            "fr": surface_temps[3] if len(surface_temps) > 3 else 0,
        }

        # Tyre inner temperatures
        inner_temps = player.get("tyres_inner_temperature", [0, 0, 0, 0])
        self._context.tyre_inner_temp = {
            "rl": inner_temps[0] if len(inner_temps) > 0 else 0,
            "rr": inner_temps[1] if len(inner_temps) > 1 else 0,
            "fl": inner_temps[2] if len(inner_temps) > 2 else 0,
            "fr": inner_temps[3] if len(inner_temps) > 3 else 0,
        }

    def update_car_damage(self, data: dict, player_index: int):
        """Update damage data for player car."""
        if "cars" not in data:
            return

        cars = data["cars"]
        if player_index >= len(cars):
            return

        player = cars[player_index]

        # Tyre wear
        wear = player.get("tyres_wear", [0, 0, 0, 0])
        self._context.tyre_wear = {
            "rl": wear[0] if len(wear) > 0 else 0,
            "rr": wear[1] if len(wear) > 1 else 0,
            "fl": wear[2] if len(wear) > 2 else 0,
            "fr": wear[3] if len(wear) > 3 else 0,
        }

        # Wing damage
        self._context.front_wing_damage = max(
            player.get("front_left_wing_damage", 0),
            player.get("front_right_wing_damage", 0)
        )
        self._context.rear_wing_damage = player.get("rear_wing_damage", 0)

    def build_context(self) -> Dict[str, Any]:
        """Build context dictionary for AI consumption."""
        ctx = self._context

        # Weather name
        weather_names = {
            0: "Clear",
            1: "Light Cloud",
            2: "Overcast",
            3: "Light Rain",
            4: "Heavy Rain",
            5: "Storm",
        }

        # Session type name
        session_names = {
            0: "Unknown",
            1: "Practice 1",
            2: "Practice 2",
            3: "Practice 3",
            4: "Short Practice",
            5: "Q1",
            6: "Q2",
            7: "Q3",
            8: "Short Qualifying",
            9: "One-Shot Qualifying",
            10: "Race",
            11: "Race 2",
            12: "Race 3",
            13: "Time Trial",
        }

        # ERS mode names
        ers_modes = {
            0: "None",
            1: "Medium",
            2: "Hotlap",
            3: "Overtake",
        }

        return {
            "session": {
                "type": session_names.get(ctx.session_type, "Unknown"),
                "track": TRACKS.get(ctx.track_id, "Unknown"),
                "current_lap": ctx.current_lap,
                "total_laps": ctx.total_laps,
                "weather": weather_names.get(ctx.weather, "Clear"),
                "track_temp": ctx.track_temperature,
                "air_temp": ctx.air_temperature,
                "safety_car": ctx.safety_car_status > 0,
            },
            "position": {
                "position": ctx.position,
                "gap_to_leader": ctx.gap_to_leader_ms / 1000 if ctx.gap_to_leader_ms else None,
                "gap_ahead": ctx.gap_to_car_ahead_ms / 1000 if ctx.gap_to_car_ahead_ms else None,
            },
            "tyres": {
                "compound": TYRE_COMPOUND_NAMES.get(ctx.tyre_compound, "Unknown"),
                "age": ctx.tyre_age_laps,
                "wear": ctx.tyre_wear,
                "surface_temp": ctx.tyre_surface_temp,
                "inner_temp": ctx.tyre_inner_temp,
            },
            "fuel": {
                "remaining": ctx.fuel_in_tank,
                "laps_remaining": ctx.fuel_remaining_laps,
            },
            "ers": {
                "store_percent": (ctx.ers_store_energy / 4000000) * 100 if ctx.ers_store_energy else 0,
                "mode": ers_modes.get(ctx.ers_deploy_mode, "Standard"),
            },
            "lap_times": {
                "last_lap": ctx.last_lap_time_ms,
                "best_lap": ctx.best_lap_time_ms,
                "sector1": ctx.sector1_time_ms,
                "sector2": ctx.sector2_time_ms,
            },
            "damage": {
                "front_wing": ctx.front_wing_damage,
                "rear_wing": ctx.rear_wing_damage,
            },
        }

    def should_trigger_advice(self) -> Optional[str]:
        """Check if conditions warrant proactive advice.

        Returns:
            Trigger reason string or None
        """
        ctx = self._context

        # Check tyre wear
        if ctx.tyre_wear:
            max_wear = max(ctx.tyre_wear.values())
            if max_wear > 60:
                return f"critical_tyre_wear_{max_wear:.0f}%"
            if max_wear > 40:
                return f"pit_window_tyre_wear_{max_wear:.0f}%"

        # Check fuel
        if ctx.fuel_remaining_laps > 0 and ctx.fuel_remaining_laps < 3:
            return f"fuel_critical_{ctx.fuel_remaining_laps:.1f}_laps"

        # Check damage
        if ctx.front_wing_damage > 30 or ctx.rear_wing_damage > 30:
            return "wing_damage"

        # Check safety car
        if ctx.safety_car_status > 0:
            return "safety_car"

        return None


# Global context builder instance
context_builder = ContextBuilder()
