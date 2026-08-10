/**
 * F1 Telemetry TypeScript Types
 */

// WebSocket message types
export interface WebSocketMessage<T = unknown> {
  channel: string;
  data: T;
}

// Session data
export interface SessionData {
  weather: number;
  track_temperature: number;
  air_temperature: number;
  total_laps: number;
  track_length: number;
  session_type: number;
  track_id: number;
  safety_car_status: number;
  session_time: number;
  frame_id: number;
}

// Car telemetry data
export interface CarTelemetryData {
  speed: number;
  throttle: number;
  steer: number;
  brake: number;
  clutch: number;
  gear: number;
  engine_rpm: number;
  drs: number;
  rev_lights_percent: number;
  brakes_temperature: number[];
  tyres_surface_temperature: number[];
  tyres_inner_temperature: number[];
  engine_temperature: number;
  tyres_pressure: number[];
}

export interface TelemetryPacket {
  cars: CarTelemetryData[];
  player_car_index: number;
  suggested_gear: number;
  session_time: number;
  frame_id: number;
}

// Lap data
export interface LapDataItem {
  last_lap_time_ms: number;
  current_lap_time_ms: number;
  sector1_time_ms: number;
  sector2_time_ms: number;
  lap_distance: number;
  total_distance: number;
  car_position: number;
  current_lap_num: number;
  pit_status: number;
  num_pit_stops: number;
  sector: number;
  current_lap_invalid: number;
  delta_to_car_in_front_ms: number;
  delta_to_race_leader_ms: number;
}

export interface LapDataPacket {
  cars: LapDataItem[];
  player_car_index: number;
  session_time: number;
  frame_id: number;
}

// Car status
export interface CarStatusData {
  fuel_mix: number;
  fuel_in_tank: number;
  fuel_capacity: number;
  fuel_remaining_laps: number;
  drs_allowed: number;
  actual_tyre_compound: number;
  visual_tyre_compound: number;
  tyres_age_laps: number;
  ers_store_energy: number;
  ers_deploy_mode: number;
}

export interface CarStatusPacket {
  cars: CarStatusData[];
  player_car_index: number;
  session_time: number;
  frame_id: number;
}

// Car damage
export interface CarDamageData {
  tyres_wear: number[];
  tyres_damage: number[];
  brakes_damage: number[];
  front_left_wing_damage: number;
  front_right_wing_damage: number;
  rear_wing_damage: number;
  floor_damage: number;
  diffuser_damage: number;
  sidepod_damage: number;
}

export interface CarDamagePacket {
  cars: CarDamageData[];
  player_car_index: number;
  session_time: number;
  frame_id: number;
}

// API response types
export interface SessionResponse {
  id: number;
  session_uid: number;
  session_type: number;
  track_id: number;
  track_name: string;
  total_laps: number;
  weather: number;
  track_temperature: number;
  air_temperature: number;
  created_at: string;
  ended_at: string | null;
}

export interface LapResponse {
  id: number;
  session_id: number;
  lap_number: number;
  lap_time_ms: number;
  lap_time_str: string;
  sector1_time_ms: number;
  sector2_time_ms: number;
  sector3_time_ms: number;
  is_valid: boolean;
  is_personal_best: boolean;
  tyre_compound: number;
  tyre_compound_name: string;
  tyre_age_laps: number;
  fuel_in_tank: number;
  position: number;
}

export interface TelemetryPointResponse {
  lap_distance: number;
  session_time: number;
  speed: number;
  throttle: number;
  brake: number;
  steer: number;
  gear: number;
  engine_rpm: number;
  drs: number;
  tyre_temps: Record<string, number> | null;
  tyre_wear: Record<string, number> | null;
  world_position_x: number | null;
  world_position_z: number | null;
}

// Dashboard types
export interface DashboardLayout {
  id: string;
  name: string;
  widgets: WidgetConfig[];
}

export interface WidgetConfig {
  i: string;
  x: number;
  y: number;
  w: number;
  h: number;
  type: WidgetType;
  minW?: number;
  minH?: number;
}

export type WidgetType =
  | 'speed'
  | 'rpm'
  | 'tyreTemps'
  | 'tyreDeg'
  | 'lapTimes'
  | 'position'
  | 'fuel'
  | 'ers'
  | 'weather'
  | 'telemetryTrace'
  | 'raceEngineer';

// AI types
export interface AIContext {
  session: {
    type: string;
    track: string;
    current_lap: number;
    total_laps: number;
    weather: string;
    track_temp: number;
    air_temp: number;
    safety_car: boolean;
  };
  position: {
    position: number;
    gap_to_leader: number | null;
    gap_ahead: number | null;
  };
  tyres: {
    compound: string;
    age: number;
    wear: Record<string, number>;
    surface_temp: Record<string, number>;
  };
  fuel: {
    remaining: number;
    laps_remaining: number;
  };
  ers: {
    store_percent: number;
    mode: string;
  };
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
}
