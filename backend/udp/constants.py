"""F1 2024 UDP telemetry constants and enums."""

from enum import IntEnum


class PacketId(IntEnum):
    """F1 2024 packet type identifiers."""
    MOTION = 0
    SESSION = 1
    LAP_DATA = 2
    EVENT = 3
    PARTICIPANTS = 4
    CAR_SETUPS = 5
    CAR_TELEMETRY = 6
    CAR_STATUS = 7
    FINAL_CLASSIFICATION = 8
    LOBBY_INFO = 9
    CAR_DAMAGE = 10
    SESSION_HISTORY = 11
    TYRE_SETS = 12
    MOTION_EX = 13
    TIME_TRIAL = 14


class SessionType(IntEnum):
    """Session type identifiers."""
    UNKNOWN = 0
    P1 = 1
    P2 = 2
    P3 = 3
    SHORT_P = 4
    Q1 = 5
    Q2 = 6
    Q3 = 7
    SHORT_Q = 8
    OSQ = 9
    R = 10
    R2 = 11
    R3 = 12
    TIME_TRIAL = 13


class Weather(IntEnum):
    """Weather conditions."""
    CLEAR = 0
    LIGHT_CLOUD = 1
    OVERCAST = 2
    LIGHT_RAIN = 3
    HEAVY_RAIN = 4
    STORM = 5


class TyreCompound(IntEnum):
    """Tyre compound identifiers."""
    C5 = 16
    C4 = 17
    C3 = 18
    C2 = 19
    C1 = 20
    C0 = 21
    INTER = 7
    WET = 8


class VisualTyreCompound(IntEnum):
    """Visual tyre compound (what's shown in game)."""
    SOFT = 16
    MEDIUM = 17
    HARD = 18
    INTER = 7
    WET = 8


class DriverStatus(IntEnum):
    """Driver status in session."""
    IN_GARAGE = 0
    FLYING_LAP = 1
    IN_LAP = 2
    OUT_LAP = 3
    ON_TRACK = 4


class ResultStatus(IntEnum):
    """Result status for driver."""
    INVALID = 0
    INACTIVE = 1
    ACTIVE = 2
    FINISHED = 3
    DNF = 4
    DSQ = 5
    NOT_CLASSIFIED = 6
    RETIRED = 7


class SafetyCarStatus(IntEnum):
    """Safety car status."""
    NO_SAFETY_CAR = 0
    FULL_SAFETY_CAR = 1
    VIRTUAL_SAFETY_CAR = 2
    FORMATION_LAP = 3


class ERSDeployMode(IntEnum):
    """ERS deployment mode."""
    NONE = 0
    MEDIUM = 1
    HOTLAP = 2
    OVERTAKE = 3


class FuelMix(IntEnum):
    """Fuel mix setting."""
    LEAN = 0
    STANDARD = 1
    RICH = 2
    MAX = 3


# Track names by track ID
TRACKS = {
    0: "Melbourne",
    1: "Paul Ricard",
    2: "Shanghai",
    3: "Sakhir",
    4: "Catalunya",
    5: "Monaco",
    6: "Montreal",
    7: "Silverstone",
    8: "Hockenheim",
    9: "Hungaroring",
    10: "Spa",
    11: "Monza",
    12: "Singapore",
    13: "Suzuka",
    14: "Abu Dhabi",
    15: "Texas",
    16: "Brazil",
    17: "Austria",
    18: "Sochi",
    19: "Mexico",
    20: "Baku",
    21: "Sakhir Short",
    22: "Silverstone Short",
    23: "Texas Short",
    24: "Suzuka Short",
    25: "Hanoi",
    26: "Zandvoort",
    27: "Imola",
    28: "Portimao",
    29: "Jeddah",
    30: "Miami",
    31: "Las Vegas",
    32: "Losail",
}

# Team names by team ID
TEAMS = {
    0: "Mercedes",
    1: "Ferrari",
    2: "Red Bull Racing",
    3: "Williams",
    4: "Aston Martin",
    5: "Alpine",
    6: "RB",
    7: "Haas",
    8: "McLaren",
    9: "Sauber",
}

# Tyre compound display names
TYRE_COMPOUND_NAMES = {
    16: "C5 (Soft)",
    17: "C4 (Medium)",
    18: "C3 (Hard)",
    19: "C2",
    20: "C1",
    21: "C0",
    7: "Intermediate",
    8: "Wet",
}

# Visual compound colors (for UI)
TYRE_COLORS = {
    16: "#FF0000",  # Soft - Red
    17: "#FFFF00",  # Medium - Yellow
    18: "#FFFFFF",  # Hard - White
    7: "#00FF00",   # Inter - Green
    8: "#0000FF",   # Wet - Blue
}
