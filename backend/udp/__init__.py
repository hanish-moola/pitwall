"""UDP telemetry module for F1 game data."""

from .receiver import UDPReceiver
from .decoder import PacketDecoder, decoder
from .packets import (
    PacketHeader,
    CarTelemetryData,
    LapData,
    CarStatusData,
    SessionData,
    ParticipantData,
    CarDamageData,
    MotionData,
)
from .constants import (
    PacketId,
    SessionType,
    Weather,
    TyreCompound,
    VisualTyreCompound,
    DriverStatus,
    ResultStatus,
    SafetyCarStatus,
    ERSDeployMode,
    FuelMix,
    TRACKS,
    TEAMS,
    TYRE_COMPOUND_NAMES,
    TYRE_COLORS,
)

__all__ = [
    "UDPReceiver",
    "PacketDecoder",
    "decoder",
    "PacketHeader",
    "CarTelemetryData",
    "LapData",
    "CarStatusData",
    "SessionData",
    "ParticipantData",
    "CarDamageData",
    "MotionData",
    "PacketId",
    "SessionType",
    "Weather",
    "TyreCompound",
    "VisualTyreCompound",
    "DriverStatus",
    "ResultStatus",
    "SafetyCarStatus",
    "ERSDeployMode",
    "FuelMix",
    "TRACKS",
    "TEAMS",
    "TYRE_COMPOUND_NAMES",
    "TYRE_COLORS",
]
