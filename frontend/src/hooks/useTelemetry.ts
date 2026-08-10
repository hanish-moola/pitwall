/**
 * Custom hooks for accessing telemetry data
 */

import { useTelemetryStore } from '../stores';

/**
 * Hook for accessing current speed and RPM
 */
export function useSpeedRPM() {
  const telemetry = useTelemetryStore((state) => state.telemetry);

  return {
    speed: telemetry?.speed ?? 0,
    rpm: telemetry?.engine_rpm ?? 0,
    gear: telemetry?.gear ?? 0,
    throttle: telemetry?.throttle ?? 0,
    brake: telemetry?.brake ?? 0,
  };
}

/**
 * Hook for accessing tyre temperatures
 */
export function useTyreTemps() {
  const telemetry = useTelemetryStore((state) => state.telemetry);

  if (!telemetry) {
    return { fl: 0, fr: 0, rl: 0, rr: 0 };
  }

  const temps = telemetry.tyres_surface_temperature;
  return {
    rl: temps[0] ?? 0,
    rr: temps[1] ?? 0,
    fl: temps[2] ?? 0,
    fr: temps[3] ?? 0,
  };
}

/**
 * Hook for accessing tyre wear
 */
export function useTyreWear() {
  const carDamage = useTelemetryStore((state) => state.carDamage);

  if (!carDamage) {
    return { fl: 0, fr: 0, rl: 0, rr: 0 };
  }

  const wear = carDamage.tyres_wear;
  return {
    rl: wear[0] ?? 0,
    rr: wear[1] ?? 0,
    fl: wear[2] ?? 0,
    fr: wear[3] ?? 0,
  };
}

/**
 * Hook for accessing lap times
 */
export function useLapTimes() {
  const lapData = useTelemetryStore((state) => state.lapData);
  const bestLapMs = useTelemetryStore((state) => state.bestLapMs);

  return {
    currentLapTime: lapData?.current_lap_time_ms ?? 0,
    lastLapTime: lapData?.last_lap_time_ms ?? 0,
    bestLapTime: bestLapMs ?? 0,
    currentLap: lapData?.current_lap_num ?? 0,
    sector: lapData?.sector ?? 0,
    sector1Time: lapData?.sector1_time_ms ?? 0,
    sector2Time: lapData?.sector2_time_ms ?? 0,
    isInvalid: lapData?.current_lap_invalid === 1,
  };
}

/**
 * Hook for accessing position data
 */
export function usePosition() {
  const lapData = useTelemetryStore((state) => state.lapData);

  return {
    position: lapData?.car_position ?? 0,
    gapToLeader: (lapData?.delta_to_race_leader_ms ?? 0) / 1000,
    gapAhead: (lapData?.delta_to_car_in_front_ms ?? 0) / 1000,
    pitStatus: lapData?.pit_status ?? 0,
    numPitStops: lapData?.num_pit_stops ?? 0,
  };
}

/**
 * Hook for accessing fuel data
 */
export function useFuel() {
  const carStatus = useTelemetryStore((state) => state.carStatus);

  return {
    inTank: carStatus?.fuel_in_tank ?? 0,
    lapsRemaining: carStatus?.fuel_remaining_laps ?? 0,
    capacity: carStatus?.fuel_capacity ?? 0,
    fuelMix: carStatus?.fuel_mix ?? 1,
  };
}

/**
 * Hook for accessing ERS data
 */
export function useERS() {
  const carStatus = useTelemetryStore((state) => state.carStatus);
  const maxEnergy = 4000000; // 4 MJ

  const stored = carStatus?.ers_store_energy ?? 0;

  return {
    stored,
    percent: (stored / maxEnergy) * 100,
    deployMode: carStatus?.ers_deploy_mode ?? 0,
    deployModeName: getERSModeName(carStatus?.ers_deploy_mode ?? 0),
  };
}

/**
 * Hook for accessing session data
 */
export function useSession() {
  const session = useTelemetryStore((state) => state.session);

  return {
    weather: session?.weather ?? 0,
    weatherName: getWeatherName(session?.weather ?? 0),
    trackTemp: session?.track_temperature ?? 0,
    airTemp: session?.air_temperature ?? 0,
    totalLaps: session?.total_laps ?? 0,
    trackId: session?.track_id ?? -1,
    sessionType: session?.session_type ?? 0,
    sessionTypeName: getSessionTypeName(session?.session_type ?? 0),
  };
}

/**
 * Hook for accessing tyre compound info
 */
export function useTyreCompound() {
  const carStatus = useTelemetryStore((state) => state.carStatus);

  return {
    compound: carStatus?.actual_tyre_compound ?? 0,
    visual: carStatus?.visual_tyre_compound ?? 0,
    age: carStatus?.tyres_age_laps ?? 0,
    compoundName: getCompoundName(carStatus?.visual_tyre_compound ?? 0),
    compoundColor: getCompoundColor(carStatus?.visual_tyre_compound ?? 0),
  };
}

/**
 * Hook for telemetry history (for traces)
 */
export function useTelemetryHistory() {
  return useTelemetryStore((state) => state.telemetryHistory);
}

// Helper functions
function getWeatherName(weather: number): string {
  const names: Record<number, string> = {
    0: 'Clear',
    1: 'Light Cloud',
    2: 'Overcast',
    3: 'Light Rain',
    4: 'Heavy Rain',
    5: 'Storm',
  };
  return names[weather] ?? 'Unknown';
}

function getSessionTypeName(type: number): string {
  const names: Record<number, string> = {
    0: 'Unknown',
    1: 'Practice 1',
    2: 'Practice 2',
    3: 'Practice 3',
    4: 'Short Practice',
    5: 'Q1',
    6: 'Q2',
    7: 'Q3',
    8: 'Short Qualifying',
    9: 'One-Shot Qualifying',
    10: 'Race',
    11: 'Race 2',
    12: 'Race 3',
    13: 'Time Trial',
  };
  return names[type] ?? 'Unknown';
}

function getERSModeName(mode: number): string {
  const names: Record<number, string> = {
    0: 'None',
    1: 'Medium',
    2: 'Hotlap',
    3: 'Overtake',
  };
  return names[mode] ?? 'Unknown';
}

function getCompoundName(visual: number): string {
  const names: Record<number, string> = {
    16: 'Soft',
    17: 'Medium',
    18: 'Hard',
    7: 'Intermediate',
    8: 'Wet',
  };
  return names[visual] ?? 'Unknown';
}

function getCompoundColor(visual: number): string {
  const colors: Record<number, string> = {
    16: '#FF0000', // Soft - Red
    17: '#FFF200', // Medium - Yellow
    18: '#FFFFFF', // Hard - White
    7: '#39B54A',  // Inter - Green
    8: '#0072BC',  // Wet - Blue
  };
  return colors[visual] ?? '#888888';
}

/**
 * Format milliseconds to lap time string
 */
export function formatLapTime(ms: number): string {
  if (!ms || ms <= 0) return '--:--.---';
  const minutes = Math.floor(ms / 60000);
  const seconds = ((ms % 60000) / 1000).toFixed(3);
  return `${minutes}:${seconds.padStart(6, '0')}`;
}

/**
 * Format a delta in milliseconds as a signed seconds string, e.g. "-0.212"
 */
export function formatDeltaMs(ms: number): string {
  const seconds = ms / 1000;
  const sign = seconds < 0 ? '−' : '+';
  return `${sign}${Math.abs(seconds).toFixed(3)}`;
}

/**
 * Format seconds to gap string
 */
export function formatGap(seconds: number): string {
  if (!seconds || seconds <= 0) return '--.---';
  if (seconds >= 60) {
    const mins = Math.floor(seconds / 60);
    const secs = (seconds % 60).toFixed(1);
    return `+${mins}:${secs.padStart(4, '0')}`;
  }
  return `+${seconds.toFixed(3)}`;
}
