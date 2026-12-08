"""F1 2024 UDP packet structure definitions.

All packets are little-endian. Packet header is common to all packets.
Reference: F1 2024 UDP Specification
"""

import struct
from dataclasses import dataclass, field
from typing import List, Optional


# Packet header format (29 bytes)
HEADER_FORMAT = "<HBBBBBQfIIBB"
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)

# Individual packet formats
CAR_TELEMETRY_FORMAT = "<HfffBbHBBHHBBBBBBHffffBBBB"
CAR_TELEMETRY_SIZE = struct.calcsize(CAR_TELEMETRY_FORMAT)

LAP_DATA_FORMAT = "<IIHHfffBBBBBBBbBBBfBBbBHHH"
LAP_DATA_SIZE = struct.calcsize(LAP_DATA_FORMAT)

CAR_STATUS_FORMAT = "<BBBBBfffHHBBHBbBffffffBB"
CAR_STATUS_SIZE = struct.calcsize(CAR_STATUS_FORMAT)

SESSION_FORMAT = "<BbBBHBbBHHBBBBBBBIIBBBbBB"  # Partial - key fields only
SESSION_SIZE = struct.calcsize(SESSION_FORMAT)


@dataclass
class PacketHeader:
    """Header for all F1 UDP packets."""
    packet_format: int           # 2024
    game_year: int               # Game year - last two digits
    game_major_version: int      # Game major version
    game_minor_version: int      # Game minor version
    packet_version: int          # Version of this packet type
    packet_id: int               # Identifier for packet type
    session_uid: int             # Unique identifier for session
    session_time: float          # Session timestamp
    frame_identifier: int        # Identifier for frame
    overall_frame_identifier: int # Overall frame identifier
    player_car_index: int        # Index of player's car
    secondary_player_car_index: int  # Index of secondary player's car (255 if no second player)

    @classmethod
    def from_bytes(cls, data: bytes) -> "PacketHeader":
        """Parse header from bytes."""
        values = list(struct.unpack(HEADER_FORMAT, data[:HEADER_SIZE]))
        # session_uid is unsigned in the wire format but stored as a signed
        # bigint in Postgres; reinterpret the top half of the range as
        # negative so every value fits (it's only ever compared/stored, never
        # used arithmetically).
        session_uid_index = 6
        if values[session_uid_index] >= 2**63:
            values[session_uid_index] -= 2**64
        return cls(*values)


@dataclass
class CarTelemetryData:
    """Telemetry data for a single car."""
    speed: int                   # Speed in km/h
    throttle: float              # Throttle (0.0 to 1.0)
    steer: float                 # Steering (-1.0 left to 1.0 right)
    brake: float                 # Brake (0.0 to 1.0)
    clutch: int                  # Clutch (0 to 100)
    gear: int                    # Gear (-1 = reverse, 0 = neutral, 1-8)
    engine_rpm: int              # Engine RPM
    drs: int                     # DRS (0 = off, 1 = on)
    rev_lights_percent: int      # Rev lights percentage
    rev_lights_bit_value: int    # Rev lights bit value
    brakes_temperature: List[int]  # Brakes temperature (4 wheels) [RL, RR, FL, FR]
    tyres_surface_temperature: List[int]  # Tyres surface temp (4 wheels)
    tyres_inner_temperature: List[int]    # Tyres inner temp (4 wheels)
    engine_temperature: int      # Engine temperature
    tyres_pressure: List[float]  # Tyres pressure (4 wheels)
    surface_type: List[int]      # Surface type for each wheel

    @classmethod
    def from_bytes(cls, data: bytes) -> "CarTelemetryData":
        """Parse car telemetry from bytes."""
        # Unpack the fixed format part
        base = struct.unpack("<HfffBbHBBH", data[:22])

        speed = base[0]
        throttle = base[1]
        steer = base[2]
        brake = base[3]
        clutch = base[4]
        gear = base[5]
        engine_rpm = base[6]
        drs = base[7]
        rev_lights_percent = base[8]
        rev_lights_bit_value = base[9]

        offset = 22
        brakes_temp = list(struct.unpack("<HHHH", data[offset:offset+8]))
        offset += 8

        tyres_surface = list(struct.unpack("<BBBB", data[offset:offset+4]))
        offset += 4

        tyres_inner = list(struct.unpack("<BBBB", data[offset:offset+4]))
        offset += 4

        engine_temp = struct.unpack("<H", data[offset:offset+2])[0]
        offset += 2

        tyres_pressure = list(struct.unpack("<ffff", data[offset:offset+16]))
        offset += 16

        surface_type = list(struct.unpack("<BBBB", data[offset:offset+4]))

        return cls(
            speed=speed,
            throttle=throttle,
            steer=steer,
            brake=brake,
            clutch=clutch,
            gear=gear,
            engine_rpm=engine_rpm,
            drs=drs,
            rev_lights_percent=rev_lights_percent,
            rev_lights_bit_value=rev_lights_bit_value,
            brakes_temperature=brakes_temp,
            tyres_surface_temperature=tyres_surface,
            tyres_inner_temperature=tyres_inner,
            engine_temperature=engine_temp,
            tyres_pressure=tyres_pressure,
            surface_type=surface_type,
        )


@dataclass
class LapData:
    """Lap data for a single car."""
    last_lap_time_ms: int        # Last lap time in milliseconds
    current_lap_time_ms: int     # Current lap time in milliseconds
    sector1_time_ms: int         # Sector 1 time in milliseconds
    sector1_time_minutes: int    # Sector 1 whole minute part
    sector2_time_ms: int         # Sector 2 time in milliseconds
    sector2_time_minutes: int    # Sector 2 whole minute part
    delta_to_car_in_front_ms: int  # Delta to car in front
    delta_to_race_leader_ms: int   # Delta to race leader
    lap_distance: float          # Distance through lap in metres
    total_distance: float        # Total distance in session
    safety_car_delta: float      # Delta in seconds for safety car
    car_position: int            # Car race position
    current_lap_num: int         # Current lap number
    pit_status: int              # 0 = none, 1 = pitting, 2 = in pit area
    num_pit_stops: int           # Number of pit stops
    sector: int                  # 0 = sector1, 1 = sector2, 2 = sector3
    current_lap_invalid: int     # Current lap invalid (0 = valid, 1 = invalid)
    penalties: int               # Accumulated time penalties in seconds
    total_warnings: int          # Total number of warnings
    corner_cutting_warnings: int # Number of corner cutting warnings
    num_unserved_drive_through: int
    num_unserved_stop_go: int
    grid_position: int           # Grid position
    driver_status: int           # Status of driver
    result_status: int           # Result status
    pit_lane_timer_active: int   # Pit lane timer active
    pit_lane_time_in_lane_ms: int
    pit_stop_timer_ms: int
    pit_stop_should_serve_pen: int

    @classmethod
    def from_bytes(cls, data: bytes) -> "LapData":
        """Parse lap data from bytes."""
        # Full lap data struct is 50 bytes per car in F1 2024
        values = struct.unpack("<IIHBHBHHfffBBBBBBBBBBBBBBBHHB", data[:50])

        return cls(
            last_lap_time_ms=values[0],
            current_lap_time_ms=values[1],
            sector1_time_ms=values[2],
            sector1_time_minutes=values[3],
            sector2_time_ms=values[4],
            sector2_time_minutes=values[5],
            delta_to_car_in_front_ms=values[6],
            delta_to_race_leader_ms=values[7],
            lap_distance=values[8],
            total_distance=values[9],
            safety_car_delta=values[10],
            car_position=values[11],
            current_lap_num=values[12],
            pit_status=values[13],
            num_pit_stops=values[14],
            sector=values[15],
            current_lap_invalid=values[16],
            penalties=values[17],
            total_warnings=values[18],
            corner_cutting_warnings=values[19],
            num_unserved_drive_through=values[20],
            num_unserved_stop_go=values[21],
            grid_position=values[22],
            driver_status=values[23],
            result_status=values[24],
            pit_lane_timer_active=values[25],
            pit_lane_time_in_lane_ms=values[26],
            pit_stop_timer_ms=values[27],
            pit_stop_should_serve_pen=values[28],
        )


@dataclass
class CarStatusData:
    """Status data for a single car."""
    traction_control: int        # 0 = off, 1 = medium, 2 = full
    anti_lock_brakes: int        # 0 = off, 1 = on
    fuel_mix: int                # Fuel mix (0-3)
    front_brake_bias: int        # Front brake bias (percentage)
    pit_limiter_status: int      # Pit limiter (0 = off, 1 = on)
    fuel_in_tank: float          # Current fuel mass
    fuel_capacity: float         # Fuel capacity
    fuel_remaining_laps: float   # Fuel remaining in laps
    max_rpm: int                 # Max RPM
    idle_rpm: int                # Idle RPM
    max_gears: int               # Maximum gears
    drs_allowed: int             # 0 = not allowed, 1 = allowed
    drs_activation_distance: int # DRS activation distance
    actual_tyre_compound: int    # Actual tyre compound
    visual_tyre_compound: int    # Visual tyre compound
    tyres_age_laps: int          # Age of tyres in laps
    vehicle_fia_flags: int       # -1 = invalid, 0 = none, 1 = green, etc.
    engine_power_ice: float      # Engine power output ICE
    engine_power_mguk: float     # Engine power output MGU-K
    ers_store_energy: float      # ERS energy store in Joules
    ers_deploy_mode: int         # ERS deployment mode
    ers_harvested_this_lap_mguk: float
    ers_harvested_this_lap_mguh: float
    ers_deployed_this_lap: float
    network_paused: int          # Network paused

    @classmethod
    def from_bytes(cls, data: bytes) -> "CarStatusData":
        """Parse car status from bytes."""
        values = struct.unpack("<BBBBBfffHHBBHBBBbfffBfffB", data[:55])

        return cls(
            traction_control=values[0],
            anti_lock_brakes=values[1],
            fuel_mix=values[2],
            front_brake_bias=values[3],
            pit_limiter_status=values[4],
            fuel_in_tank=values[5],
            fuel_capacity=values[6],
            fuel_remaining_laps=values[7],
            max_rpm=values[8],
            idle_rpm=values[9],
            max_gears=values[10],
            drs_allowed=values[11],
            drs_activation_distance=values[12],
            actual_tyre_compound=values[13],
            visual_tyre_compound=values[14],
            tyres_age_laps=values[15],
            vehicle_fia_flags=values[16],
            engine_power_ice=values[17],
            engine_power_mguk=values[18],
            ers_store_energy=values[19],
            ers_deploy_mode=values[20],
            ers_harvested_this_lap_mguk=values[21],
            ers_harvested_this_lap_mguh=values[22],
            ers_deployed_this_lap=values[23],
            network_paused=values[24],
        )


@dataclass
class SessionData:
    """Session information."""
    weather: int                 # Weather (0-5)
    track_temperature: int       # Track temp in celsius
    air_temperature: int         # Air temp in celsius
    total_laps: int              # Total laps in race
    track_length: int            # Track length in metres
    session_type: int            # Session type
    track_id: int                # Track ID (-1 for unknown)
    formula: int                 # Formula (0 = F1, 1 = F1 Classic, etc.)
    session_time_left: int       # Time left in session (seconds)
    session_duration: int        # Session duration (seconds)
    pit_speed_limit: int         # Pit speed limit in km/h
    game_paused: int             # Game paused
    is_spectating: int           # Is spectating
    spectator_car_index: int     # Car being spectated
    sli_pro_native_support: int  # SLI Pro support
    num_marshal_zones: int       # Number of marshal zones
    safety_car_status: int       # Safety car status
    network_game: int            # 0 = offline, 1 = online
    num_weather_forecast: int    # Number of weather forecast samples
    forecast_accuracy: int       # 0 = perfect, 1 = approx
    ai_difficulty: int           # AI difficulty (0-110)
    season_link_id: int          # Season link identifier
    weekend_link_id: int         # Weekend link identifier
    session_link_id: int         # Session link identifier
    pit_stop_window_ideal_lap: int
    pit_stop_window_latest_lap: int
    pit_stop_rejoin_position: int
    steering_assist: int
    braking_assist: int
    gearbox_assist: int
    pit_assist: int
    pit_release_assist: int
    ers_assist: int
    drs_assist: int
    dynamic_racing_line: int
    dynamic_racing_line_type: int

    @classmethod
    def from_bytes(cls, data: bytes, header: PacketHeader) -> "SessionData":
        """Parse session data from bytes.

        The packet has variable-length arrays (marshal zones, weather
        forecast samples) embedded between fixed fields, so it must be
        parsed with running offsets rather than one fixed struct.
        """
        offset = 0

        part1_format = "<BbbBHBbBHHBBBBBB"
        part1_size = struct.calcsize(part1_format)
        part1 = struct.unpack(part1_format, data[offset:offset + part1_size])
        offset += part1_size

        num_marshal_zones = part1[15]
        offset += num_marshal_zones * 5  # MarshalZone: float + int8

        part2_format = "<BBB"
        part2_size = struct.calcsize(part2_format)
        part2 = struct.unpack(part2_format, data[offset:offset + part2_size])
        offset += part2_size

        num_weather_forecast = part2[2]
        offset += num_weather_forecast * 8  # WeatherForecastSample

        part3_format = "<BBIIIBBBBBBBBBBBB"
        part3_size = struct.calcsize(part3_format)
        part3 = struct.unpack(part3_format, data[offset:offset + part3_size])

        return cls(
            weather=part1[0],
            track_temperature=part1[1],
            air_temperature=part1[2],
            total_laps=part1[3],
            track_length=part1[4],
            session_type=part1[5],
            track_id=part1[6],
            formula=part1[7],
            session_time_left=part1[8],
            session_duration=part1[9],
            pit_speed_limit=part1[10],
            game_paused=part1[11],
            is_spectating=part1[12],
            spectator_car_index=part1[13],
            sli_pro_native_support=part1[14],
            num_marshal_zones=num_marshal_zones,
            safety_car_status=part2[0],
            network_game=part2[1],
            num_weather_forecast=num_weather_forecast,
            forecast_accuracy=part3[0],
            ai_difficulty=part3[1],
            season_link_id=part3[2],
            weekend_link_id=part3[3],
            session_link_id=part3[4],
            pit_stop_window_ideal_lap=part3[5],
            pit_stop_window_latest_lap=part3[6],
            pit_stop_rejoin_position=part3[7],
            steering_assist=part3[8],
            braking_assist=part3[9],
            gearbox_assist=part3[10],
            pit_assist=part3[11],
            pit_release_assist=part3[12],
            ers_assist=part3[13],
            drs_assist=part3[14],
            dynamic_racing_line=part3[15],
            dynamic_racing_line_type=part3[16],
        )


@dataclass
class ParticipantData:
    """Data for a single participant."""
    ai_controlled: int           # Whether AI controlled
    driver_id: int               # Driver ID
    network_id: int              # Network ID
    team_id: int                 # Team ID
    my_team: int                 # My team flag
    race_number: int             # Race number
    nationality: int             # Nationality
    name: str                    # Driver name (48 chars max)
    your_telemetry: int          # Telemetry privacy setting
    show_online_names: int       # Show online names
    tech_level: int              # F1 World tech level
    platform: int                # Gaming platform

    @classmethod
    def from_bytes(cls, data: bytes) -> "ParticipantData":
        """Parse participant data from bytes."""
        values = struct.unpack("<BBBBBBBB48sBBBB", data[:60])

        name = values[8].decode('utf-8', errors='ignore').rstrip('\x00')

        return cls(
            ai_controlled=values[0],
            driver_id=values[1],
            network_id=values[2],
            team_id=values[3],
            my_team=values[4],
            race_number=values[5],
            nationality=values[6],
            name=name,
            your_telemetry=values[9],
            show_online_names=values[10],
            tech_level=values[11],
            platform=values[12],
        )


@dataclass
class CarDamageData:
    """Damage data for a single car."""
    tyres_wear: List[float]      # Tyre wear (percentage, 4 wheels)
    tyres_damage: List[int]      # Tyre damage (percentage, 4 wheels)
    brakes_damage: List[int]     # Brakes damage (percentage, 4 wheels)
    front_left_wing_damage: int
    front_right_wing_damage: int
    rear_wing_damage: int
    floor_damage: int
    diffuser_damage: int
    sidepod_damage: int
    drs_fault: int
    ers_fault: int
    gear_box_damage: int
    engine_damage: int
    engine_mguh_wear: int
    engine_es_wear: int
    engine_ce_wear: int
    engine_ice_wear: int
    engine_mguk_wear: int
    engine_tc_wear: int
    engine_blown: int
    engine_seized: int

    @classmethod
    def from_bytes(cls, data: bytes) -> "CarDamageData":
        """Parse car damage data from bytes."""
        # Tyre wear (4 floats)
        tyres_wear = list(struct.unpack("<ffff", data[:16]))
        offset = 16

        # Tyre damage (4 bytes)
        tyres_damage = list(struct.unpack("<BBBB", data[offset:offset+4]))
        offset += 4

        # Brakes damage (4 bytes)
        brakes_damage = list(struct.unpack("<BBBB", data[offset:offset+4]))
        offset += 4

        # Rest of the damage data
        values = struct.unpack("<BBBBBBBBBBBBBBBBBBB", data[offset:offset+19])

        return cls(
            tyres_wear=tyres_wear,
            tyres_damage=tyres_damage,
            brakes_damage=brakes_damage,
            front_left_wing_damage=values[0],
            front_right_wing_damage=values[1],
            rear_wing_damage=values[2],
            floor_damage=values[3],
            diffuser_damage=values[4],
            sidepod_damage=values[5],
            drs_fault=values[6],
            ers_fault=values[7],
            gear_box_damage=values[8],
            engine_damage=values[9],
            engine_mguh_wear=values[10],
            engine_es_wear=values[11],
            engine_ce_wear=values[12],
            engine_ice_wear=values[13],
            engine_mguk_wear=values[14],
            engine_tc_wear=values[15],
            engine_blown=values[16],
            engine_seized=values[17],
        )


@dataclass
class MotionData:
    """Motion data for a single car."""
    world_position_x: float
    world_position_y: float
    world_position_z: float
    world_velocity_x: float
    world_velocity_y: float
    world_velocity_z: float
    world_forward_dir_x: int     # Normalized (divide by 32767)
    world_forward_dir_y: int
    world_forward_dir_z: int
    world_right_dir_x: int
    world_right_dir_y: int
    world_right_dir_z: int
    g_force_lateral: float
    g_force_longitudinal: float
    g_force_vertical: float
    yaw: float
    pitch: float
    roll: float

    @classmethod
    def from_bytes(cls, data: bytes) -> "MotionData":
        """Parse motion data from bytes."""
        values = struct.unpack("<ffffffhhhhhhffffff", data[:60])

        return cls(
            world_position_x=values[0],
            world_position_y=values[1],
            world_position_z=values[2],
            world_velocity_x=values[3],
            world_velocity_y=values[4],
            world_velocity_z=values[5],
            world_forward_dir_x=values[6],
            world_forward_dir_y=values[7],
            world_forward_dir_z=values[8],
            world_right_dir_x=values[9],
            world_right_dir_y=values[10],
            world_right_dir_z=values[11],
            g_force_lateral=values[12],
            g_force_longitudinal=values[13],
            g_force_vertical=values[14],
            yaw=values[15],
            pitch=values[16],
            roll=values[17],
        )
