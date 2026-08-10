"""Stream a synthetic F1 telemetry lap over UDP to the real receiver.

Builds actual F1-2024-shaped UDP packets (same binary layout the game
sends) and fires them at 127.0.0.1:20777 so the full real pipeline --
UDP receiver -> decoder -> ingestion -> WebSocket broadcast -> the
live dashboard -- runs exactly as it would with the game running.
Handy for grabbing screenshots or demoing without F1 26 open.

Run with:
    poetry run python -m backend.scripts.demo_udp_sender
"""

import asyncio
import math
import socket
import time

from backend.udp.packets import HEADER_FORMAT
import struct

HOST = "127.0.0.1"
PORT = 20777
HZ = 20

TRACK_ID = 3  # Sakhir
TOTAL_LAPS = 56
LAP_LENGTH_S = 92.0  # seconds per simulated lap
SESSION_UID = 999999

# A handful of braking zones through the lap (fraction of lap 0-1, duration s)
BRAKE_ZONES = [(0.06, 3.0), (0.22, 2.2), (0.38, 1.6), (0.55, 3.4), (0.74, 2.0), (0.90, 2.6)]
DRS_ZONES = [(0.28, 0.10), (0.60, 0.14)]


def pack_header(packet_id: int, session_time: float, frame: int) -> bytes:
    return struct.pack(
        HEADER_FORMAT,
        2024,  # packet_format
        26,  # game_year
        1,  # game_major_version
        0,  # game_minor_version
        1,  # packet_version
        packet_id,
        SESSION_UID,
        session_time,
        frame,
        frame,
        0,  # player_car_index
        255,  # secondary_player_car_index
    )


def pack_session(session_time: float, frame: int) -> bytes:
    header = pack_header(1, session_time, frame)
    part1 = struct.pack(
        "<BbbBHBbBHHBBBBBB",
        0,  # weather (clear)
        29,  # track_temperature
        24,  # air_temperature
        TOTAL_LAPS,
        5412,  # track_length
        10,  # session_type (Race)
        TRACK_ID,
        0,  # formula
        3600,  # session_time_left
        7200,  # session_duration
        80,  # pit_speed_limit
        0,  # game_paused
        0,  # is_spectating
        255,  # spectator_car_index
        0,  # sli_pro_native_support
        0,  # num_marshal_zones
    )
    part2 = struct.pack("<BBB", 0, 0, 0)  # safety_car_status, network_game, num_weather_forecast
    part3 = struct.pack(
        "<BBIIIBBBBBBBBBBBB",
        0, 0, 0, 0, 0,
        0, 0, 0,
        1, 1, 1, 1, 1, 1, 1, 0, 0,
    )
    return header + part1 + part2 + part3


def pack_car_telemetry(session_time, frame, speed, throttle, brake, gear, rpm, drs, rev_pct,
                        brake_temps, tyre_surf, tyre_inner) -> bytes:
    header = pack_header(6, session_time, frame)
    base = struct.pack(
        "<HfffBbHBBH",
        int(speed), throttle, 0.0, brake, 0, gear, int(rpm), drs, int(rev_pct), 0,
    )
    brakes = struct.pack("<HHHH", *[int(t) for t in brake_temps])
    surf = struct.pack("<BBBB", *[int(t) for t in tyre_surf])
    inner = struct.pack("<BBBB", *[int(t) for t in tyre_inner])
    engine_temp = struct.pack("<H", 105)
    pressure = struct.pack("<ffff", 22.5, 22.5, 22.3, 22.3)
    surface_type = struct.pack("<BBBB", 0, 0, 0, 0)
    car = base + brakes + surf + inner + engine_temp + pressure + surface_type
    mfd = struct.pack("<BBB", 255, 255, gear + 1 if gear < 8 else gear)
    return header + car + mfd


def pack_lap_data(session_time, frame, current_ms, last_ms, s1_ms, s2_ms, lap_num, position,
                   sector, invalid, gap_leader_ms, gap_ahead_ms) -> bytes:
    header = pack_header(2, session_time, frame)
    car = struct.pack(
        "<IIHBHBHHfffBBBBBBBBBBBBBBBHHB",
        int(last_ms), int(current_ms),
        int(s1_ms) & 0xFFFF, 0,
        int(s2_ms) & 0xFFFF, 0,
        int(max(0, min(65535, gap_ahead_ms))),
        int(max(0, min(65535, gap_leader_ms))),
        1200.5, 3000.0, 0.0,
        position, lap_num, 0, 0, sector, invalid,
        0, 0, 0, 0, 0, position, 0, 0, 0, 0, 0, 0,
    )
    return header + car


def pack_car_status(session_time, frame, fuel_kg, fuel_laps, ers_energy, ers_mode, drs_allowed,
                     tyre_age) -> bytes:
    header = pack_header(7, session_time, frame)
    car = struct.pack(
        "<BBBBBfffHHBBHBBBbfffBfffB",
        1, 1, 1, 50, 0,
        fuel_kg, 110.0, fuel_laps,
        15000, 3000, 8,
        drs_allowed, 2000,
        16, 16, tyre_age,
        0,
        450.0, 120.0, ers_energy,
        ers_mode,
        0.0, 0.0, 0.0,
        0,
    )
    return header + car


def pack_car_damage(session_time, frame, wear) -> bytes:
    header = pack_header(10, session_time, frame)
    tyres_wear = struct.pack("<ffff", *wear)
    tyres_damage = struct.pack("<BBBB", 0, 0, 0, 0)
    brakes_damage = struct.pack("<BBBB", 0, 0, 0, 0)
    rest = struct.pack("<BBBBBBBBBBBBBBBBBBB", *([0] * 19))
    return header + tyres_wear + tyres_damage + brakes_damage + rest


def in_zone(phase: float, zones) -> bool:
    return any(z0 <= phase < z0 + dur / LAP_LENGTH_S for z0, dur in zones)


async def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setblocking(False)
    loop = asyncio.get_event_loop()

    print(f"Streaming synthetic F1 telemetry to {HOST}:{PORT} at {HZ}Hz. Ctrl+C to stop.")

    frame = 0
    start = time.monotonic()
    lap_start = start
    lap_num = 1
    best_lap_ms = None
    last_lap_ms = 0
    wear = [8.0, 9.0, 8.5, 9.5]
    fuel = 92.0

    async def send(data: bytes):
        await loop.sock_sendto(sock, data, (HOST, PORT))

    session_next = 0.0

    while True:
        now = time.monotonic()
        session_time = now - start
        lap_elapsed = now - lap_start
        phase = (lap_elapsed % LAP_LENGTH_S) / LAP_LENGTH_S

        if lap_elapsed >= LAP_LENGTH_S:
            last_lap_ms = int(LAP_LENGTH_S * 1000 + math.sin(lap_num) * 150)
            if best_lap_ms is None or last_lap_ms < best_lap_ms:
                best_lap_ms = last_lap_ms
            lap_num = min(TOTAL_LAPS, lap_num + 1)
            lap_start = now
            lap_elapsed = 0.0
            phase = 0.0
            wear = [min(95, w + 1.6) for w in wear]
            fuel = max(4.0, fuel - 1.6)

        braking = in_zone(phase, [(z, d) for z, d in BRAKE_ZONES])
        drs_zone = in_zone(phase, DRS_ZONES)

        # crude speed model: accelerate on straights, brake into corners
        corner_factor = 0.0
        for z0, dur in BRAKE_ZONES:
            dz = (phase - z0) * LAP_LENGTH_S
            if -0.5 < dz < dur + 1.5:
                corner_factor = max(corner_factor, 1.0 - abs(dz - dur / 2) / (dur / 2 + 1.5))
        speed = 320 - corner_factor * 230 + 15 * math.sin(phase * 40)
        speed = max(70, min(335, speed))
        throttle = 0.15 if braking else min(1.0, 0.5 + phase * 3 % 1.0)
        brake = 0.75 if braking else 0.0
        gear = max(2, min(8, round(speed / 42)))
        rpm = 9000 + (speed / 335) * 6300
        rev_pct = max(0, min(100, (rpm - 10500) / (15000 - 10500) * 100))
        drs = 1 if (drs_zone and not braking) else 0

        brake_base = 280 if not braking else 780
        brake_temps = [brake_base + 40 * math.sin(session_time * 3 + i) for i in range(4)]
        tyre_surf = [92 + 6 * math.sin(session_time * 0.7 + i) + wear[i] * 0.15 for i in range(4)]
        tyre_inner = [t + 6 for t in tyre_surf]

        gap_leader_ms = 8200 + lap_num * 90
        gap_ahead_ms = 900 + int(60 * math.sin(session_time))
        current_ms = int(lap_elapsed * 1000)
        ers_energy = 2_300_000 + 1_500_000 * (0.5 + 0.5 * math.sin(session_time * 0.5))
        ers_mode = 3 if drs else 1

        await send(pack_car_telemetry(
            session_time, frame, speed, throttle, brake, gear, rpm, drs, rev_pct,
            brake_temps, tyre_surf, tyre_inner,
        ))
        await send(pack_lap_data(
            session_time, frame, current_ms, last_lap_ms, 26800, 31200, lap_num, 4,
            0 if phase < 0.33 else (1 if phase < 0.66 else 2), 0,
            gap_leader_ms, gap_ahead_ms,
        ))
        await send(pack_car_status(
            session_time, frame, fuel, max(0.0, (fuel - 4) / 1.6), ers_energy, ers_mode,
            1 if drs_zone else 0, lap_num,
        ))
        await send(pack_car_damage(session_time, frame, wear))

        if session_time >= session_next:
            await send(pack_session(session_time, frame))
            session_next = session_time + 2.0

        frame += 1
        await asyncio.sleep(1 / HZ)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
