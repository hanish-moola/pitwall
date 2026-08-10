"""Seed the database with one realistic demo race session.

Generates a physics-lite synthetic telemetry stream (speed/throttle/brake
curves that actually brake for corners and accelerate down straights) and
feeds it through the real `TelemetryIngestionPipeline` -- the same code
path the UDP receiver uses -- so the resulting Postgres rows and Parquet
files are guaranteed to be shaped exactly like real game data.

The demo session tells a small story across 18 laps at Sakhir so every
part of the dashboard has something to show on first load:
  - Lap 1: an out-lap
  - Lap 6: a track-limits violation (invalid lap)
  - Laps 10-11: a pit stop (soft -> hard, in-lap/out-lap pace loss)
  - Lap 14: a mid-lap flashback (superseded attempt 1 + completed attempt 2)
  - Lap 17: the race's fastest lap

Run with:
    poetry run python -m backend.scripts.seed_demo_data
"""

import asyncio
import math
import random
from dataclasses import dataclass, replace

from backend.ingestion import TelemetryIngestionPipeline
from backend.storage import SessionRepository, async_session_factory

SAMPLE_HZ = 60
DT = 1.0 / SAMPLE_HZ

TRACK_ID = 3  # Sakhir
TRACK_LENGTH_M = 5412.0
TOP_SPEED_KPH = 335.0

NUM_LAPS = 18
INVALID_LAP = 6
PIT_LAP = 10
PIT_OUT_LAP = 11
FLASHBACK_LAP = 14
FASTEST_LAP = 17

SOFT, HARD = 16, 18  # TyreCompound / VisualTyreCompound values

FUEL_START_KG = 108.0
FUEL_BURN_PER_S = 1.7 / 91.0  # ~1.7kg per ~91s lap

RNG = random.Random(20260810)

# (position fraction 0-1, corner min speed kph, sigma in meters, steer direction)
CORNERS = [
    (0.03, 80, 60, -1),
    (0.11, 150, 90, 1),
    (0.19, 230, 110, -1),
    (0.29, 300, 160, 1),
    (0.38, 95, 55, -1),
    (0.47, 190, 85, 1),
    (0.57, 270, 130, -1),
    (0.68, 115, 65, 1),
    (0.80, 210, 95, -1),
    (0.90, 75, 50, 1),
    (0.965, 140, 70, -1),
]


def _circular_delta(a: float, b: float, length: float) -> float:
    d = abs(a - b)
    return min(d, length - d)


def _target_speed_kph(distance: float, length: float) -> float:
    best = TOP_SPEED_KPH
    for frac, min_speed, sigma, _ in CORNERS:
        center = frac * length
        d = _circular_delta(distance, center, length)
        dip = (TOP_SPEED_KPH - min_speed) * math.exp(-(d * d) / (2 * sigma * sigma))
        best = min(best, TOP_SPEED_KPH - dip)
    return max(best, 60.0)


def _corner_weight_and_dir(distance: float, length: float) -> tuple[float, int]:
    best_w, best_dir = 0.0, 1
    for frac, _min_speed, sigma, direction in CORNERS:
        center = frac * length
        d = _circular_delta(distance, center, length)
        w = math.exp(-(d * d) / (2 * sigma * sigma))
        if w > best_w:
            best_w, best_dir = w, direction
    return best_w, best_dir


@dataclass
class CarState:
    speed_kph: float = 90.0
    fuel_kg: float = FUEL_START_KG
    ers_j: float = 4_000_000.0
    tyre_surf: float = 75.0
    brake_temp: float = 320.0


def _simulate_tick(state: CarState, distance: float, length: float) -> tuple[dict, float]:
    """Advance the car by one tick, returning the tick's telemetry and new distance."""
    target = _target_speed_kph(distance, length)
    lookahead_m = max(25.0, state.speed_kph / 3.6 * 1.1)
    ahead = _target_speed_kph(min(distance + lookahead_m, length - 0.01), length)
    effective_target = min(target, ahead)

    if state.speed_kph < effective_target - 2:
        throttle, brake = 1.0, 0.0
        accel = 7.5 * (1.0 - state.speed_kph / TOP_SPEED_KPH * 0.4)
    elif state.speed_kph > effective_target + 2:
        throttle = 0.0
        deficit = state.speed_kph - effective_target
        brake = min(1.0, 0.2 + deficit / 50.0)
        accel = -brake * 42.0
    else:
        throttle, brake = 0.35, 0.0
        accel = 0.0

    speed_mps = max(state.speed_kph / 3.6 + accel * DT, 20 / 3.6)
    state.speed_kph = min(speed_mps * 3.6, TOP_SPEED_KPH)
    distance_next = distance + speed_mps * DT

    weight, direction = _corner_weight_and_dir(distance, length)
    steer = max(-1.0, min(1.0, direction * weight * 1.05))
    gear = max(1, min(8, int(state.speed_kph // 42) + 1))
    rpm = int(4200 + ((state.speed_kph % 42) / 42.0) * 7600)
    drs = 1 if (throttle >= 1.0 and state.speed_kph > 260 and target > 300) else 0

    g_lat = steer * (state.speed_kph / TOP_SPEED_KPH) * 4.8
    g_lon = accel / 9.81
    g_vert = 1.0 + weight * RNG.uniform(-0.1, 0.15)

    tyre_target = 78 + weight * 42 + brake * 22
    state.tyre_surf += (tyre_target - state.tyre_surf) * 0.015
    tyre_inner = state.tyre_surf + 8.0
    tyre_press = 22.6 + (state.tyre_surf - 80) * 0.012

    brake_target = 280 + 780 * brake
    state.brake_temp += (brake_target - state.brake_temp) * 0.06

    state.fuel_kg = max(0.0, state.fuel_kg - FUEL_BURN_PER_S * DT)
    ers_delta = 0.0
    if throttle > 0.5 and state.speed_kph > 90:
        ers_delta -= 130_000 * DT
    if brake > 0.3:
        ers_delta += 210_000 * DT
    state.ers_j = min(4_000_000.0, max(0.0, state.ers_j + ers_delta))

    tick = {
        "distance": distance,
        "speed": round(state.speed_kph),
        "throttle": throttle,
        "brake": brake,
        "steer": steer,
        "gear": gear,
        "rpm": rpm,
        "drs": drs,
        "g_lat": g_lat,
        "g_lon": g_lon,
        "g_vert": g_vert,
        "fuel": state.fuel_kg,
        "ers": state.ers_j,
        "tyre_surf": state.tyre_surf,
        "tyre_inner": tyre_inner,
        "tyre_press": tyre_press,
        "brake_temp": state.brake_temp,
    }
    return tick, distance_next


def _gen_lap_ticks(state: CarState, length: float) -> list[dict]:
    ticks = []
    distance = 0.0
    while distance < length:
        tick, distance = _simulate_tick(state, distance, length)
        ticks.append(tick)
    return ticks


def _gen_lap_ticks_with_flashback(
    state: CarState, length: float, flashback_frac: float = 0.4, rewind_ticks: int = 12
) -> tuple[list[dict], list[dict]]:
    """Like _gen_lap_ticks, but rewinds car state partway through to mimic a flashback."""
    ticks_pre: list[dict] = []
    distance = 0.0
    snapshot: tuple[float, CarState] | None = None
    snapshot_tick_index: int | None = None

    while distance < length:
        tick, distance = _simulate_tick(state, distance, length)
        ticks_pre.append(tick)
        if snapshot is None and distance >= length * flashback_frac:
            snapshot = (distance, replace(state))
            snapshot_tick_index = len(ticks_pre)
        if snapshot_tick_index is not None and len(ticks_pre) >= snapshot_tick_index + rewind_ticks:
            break

    assert snapshot is not None
    distance, restored = snapshot
    state.speed_kph = restored.speed_kph
    state.fuel_kg = restored.fuel_kg
    state.ers_j = restored.ers_j
    state.tyre_surf = restored.tyre_surf
    state.brake_temp = restored.brake_temp

    ticks_post: list[dict] = []
    while distance < length:
        tick, distance = _simulate_tick(state, distance, length)
        ticks_post.append(tick)

    return ticks_pre, ticks_post


def _build_lap_plan() -> list[dict]:
    """Per-lap story: lap time, sector splits, and validity."""
    base_ms = 92_000
    plan = []
    for lap in range(1, NUM_LAPS + 1):
        fuel_bonus_ms = int((lap - 1) * 45)
        stint_lap = lap if lap <= PIT_LAP else lap - PIT_OUT_LAP + 1
        degradation_ms = int(stint_lap * 70)

        lap_time_ms = base_ms + degradation_ms - fuel_bonus_ms + RNG.randint(-200, 200)
        if lap == 1:
            lap_time_ms += 1500
        if lap == PIT_LAP:
            lap_time_ms += 9500
        if lap == PIT_OUT_LAP:
            lap_time_ms += 8000
        if lap == FASTEST_LAP:
            lap_time_ms = base_ms - fuel_bonus_ms - 900

        sector_1 = int(lap_time_ms * 0.29)
        sector_2 = int(lap_time_ms * 0.34)
        plan.append(
            {
                "lap_time_ms": lap_time_ms,
                "sector1": sector_1,
                "sector2": sector_2,
                "invalid": 1 if lap == INVALID_LAP else 0,
            }
        )
    return plan


def _session_packet(session_uid: int) -> dict:
    return {
        "type": "session",
        "header": {
            "session_uid": session_uid,
            "session_time": 0.0,
            "frame_identifier": 0,
            "overall_frame_identifier": 0,
            "player_car_index": 0,
            "game_year": 25,
            "packet_format": 2025,
            "packet_version": 1,
        },
        "data": {
            "weather": 0,
            "track_temperature": 38,
            "air_temperature": 27,
            "total_laps": NUM_LAPS,
            "track_length": int(TRACK_LENGTH_M),
            "session_type": 10,  # race
            "track_id": TRACK_ID,
            "formula": 0,
            "ai_difficulty": 90,
        },
    }


def _tick_packets(
    *,
    session_uid: int,
    session_time: float,
    frame: int,
    overall_frame: int,
    lap_number: int,
    tick: dict,
    tyre_compound: int,
    tyre_age: int,
    car_position: int,
    last_lap_time_ms: int = 0,
    sector1_time_ms: int = 0,
    sector2_time_ms: int = 0,
    invalid: int = 0,
) -> list[dict]:
    header = {
        "session_uid": session_uid,
        "session_time": session_time,
        "frame_identifier": frame,
        "overall_frame_identifier": overall_frame,
        "player_car_index": 0,
    }

    lap_data_car = {
        "current_lap_num": lap_number,
        "last_lap_time_ms": last_lap_time_ms,
        "sector1_time_ms": sector1_time_ms,
        "sector2_time_ms": sector2_time_ms,
        "lap_distance": tick["distance"],
        "current_lap_invalid": invalid,
        "car_position": car_position,
    }

    status_car = {
        "actual_tyre_compound": tyre_compound,
        "visual_tyre_compound": tyre_compound,
        "tyres_age_laps": tyre_age,
        "fuel_in_tank": tick["fuel"],
        "ers_store_energy": tick["ers"],
        "ers_deploy_mode": 2,
    }

    motion_car = {
        "world_position_x": tick["distance"],
        "world_position_y": 0.0,
        "world_position_z": 0.0,
        "world_velocity_x": tick["speed"] / 3.6,
        "world_velocity_y": 0.0,
        "world_velocity_z": 0.0,
        "g_force_lateral": tick["g_lat"],
        "g_force_longitudinal": tick["g_lon"],
        "g_force_vertical": tick["g_vert"],
        "yaw": 0.0,
        "pitch": 0.0,
        "roll": 0.0,
    }

    surf, inner, press = tick["tyre_surf"], tick["tyre_inner"], tick["tyre_press"]
    brake_t = tick["brake_temp"]
    telemetry_car = {
        "speed": tick["speed"],
        "throttle": tick["throttle"],
        "steer": tick["steer"],
        "brake": tick["brake"],
        "clutch": 0,
        "gear": tick["gear"],
        "engine_rpm": tick["rpm"],
        "drs": tick["drs"],
        # wheel order: RL, RR, FL, FR (front runs hotter under braking)
        "brakes_temperature": [brake_t + 140, brake_t + 140, brake_t, brake_t],
        "tyres_surface_temperature": [surf, surf, surf + 4, surf + 4],
        "tyres_inner_temperature": [inner, inner, inner + 4, inner + 4],
        "tyres_pressure": [press, press, press + 0.3, press + 0.3],
    }

    return [
        {"type": "lap_data", "header": header, "data": {"cars": [lap_data_car]}},
        {"type": "car_status", "header": header, "data": {"cars": [status_car]}},
        {"type": "motion", "header": header, "data": {"cars": [motion_car]}},
        {"type": "car_telemetry", "header": header, "data": {"cars": [telemetry_car]}},
    ]


async def seed_demo_session() -> None:
    pipeline = TelemetryIngestionPipeline()
    session_uid = RNG.randint(10**12, 10**13 - 1)
    plan = _build_lap_plan()
    state = CarState()

    frame = 0
    overall_frame = 0
    session_time = 0.0

    await pipeline.process_packet(_session_packet(session_uid))
    session_id = pipeline.current_session_id
    assert session_id is not None

    tyre_compound = SOFT
    tyre_age = 0

    async def emit(tick: dict, lap_number: int, **lap_data_extra) -> None:
        nonlocal frame, overall_frame, session_time
        car_position = 7 if lap_number in (PIT_LAP, PIT_OUT_LAP) else 4
        packets = _tick_packets(
            session_uid=session_uid,
            session_time=session_time,
            frame=frame,
            overall_frame=overall_frame,
            lap_number=lap_number,
            tick=tick,
            tyre_compound=tyre_compound,
            tyre_age=tyre_age,
            car_position=car_position,
            **lap_data_extra,
        )
        for pkt in packets:
            await pipeline.process_packet(pkt)
        frame += 1
        overall_frame += 1
        session_time += DT

    for lap_number in range(1, NUM_LAPS + 1):
        if lap_number == FLASHBACK_LAP:
            ticks_pre, ticks_post = _gen_lap_ticks_with_flashback(state, TRACK_LENGTH_M)
            for i, tick in enumerate(ticks_pre):
                if i == len(ticks_pre) - 1:
                    frame -= 12  # induces a flashback rewind on this tick
                await emit(tick, lap_number)
            for tick in ticks_post:
                await emit(tick, lap_number)
            final_tick = ticks_post[-1]
        else:
            ticks = _gen_lap_ticks(state, TRACK_LENGTH_M)
            for tick in ticks:
                await emit(tick, lap_number)
            final_tick = ticks[-1]

        if lap_number == PIT_LAP:
            tyre_compound, tyre_age = HARD, 0
        else:
            tyre_age += 1

        lap_plan = plan[lap_number - 1]
        boundary_tick = dict(final_tick)
        boundary_tick["distance"] = 0.0
        await emit(
            boundary_tick,
            lap_number + 1,
            last_lap_time_ms=lap_plan["lap_time_ms"],
            sector1_time_ms=lap_plan["sector1"],
            sector2_time_ms=lap_plan["sector2"],
            invalid=lap_plan["invalid"],
        )

    async with async_session_factory() as db:
        repo = SessionRepository(db)
        await repo.end_session(session_id)
        await db.commit()

    print(f"Seeded demo session {session_id} ({NUM_LAPS} laps, {pipeline.laps_finalized} lap rows, "
          f"{pipeline.flashbacks_detected} flashback) at Sakhir.")


if __name__ == "__main__":
    asyncio.run(seed_demo_session())
