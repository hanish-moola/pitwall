/**
 * Zustand store for real-time telemetry data
 */

import { create } from 'zustand';
import type {
  CarTelemetryData,
  LapDataItem,
  CarStatusData,
  CarDamageData,
  SessionData,
} from '../types';

interface TelemetryState {
  // Connection status
  isConnected: boolean;
  setConnected: (connected: boolean) => void;

  // Player car index
  playerCarIndex: number;
  setPlayerCarIndex: (index: number) => void;

  // Session data
  session: SessionData | null;
  setSession: (session: SessionData) => void;

  // Player telemetry (from player car)
  telemetry: CarTelemetryData | null;
  setTelemetry: (telemetry: CarTelemetryData) => void;

  // Player lap data
  lapData: LapDataItem | null;
  setLapData: (lapData: LapDataItem) => void;

  // Best valid lap seen this session (client-tracked, ms)
  bestLapMs: number | null;

  // Player car status
  carStatus: CarStatusData | null;
  setCarStatus: (carStatus: CarStatusData) => void;

  // Player car damage
  carDamage: CarDamageData | null;
  setCarDamage: (carDamage: CarDamageData) => void;

  // Historical telemetry for traces (limited buffer)
  telemetryHistory: {
    timestamp: number;
    speed: number;
    throttle: number;
    brake: number;
    gear: number;
  }[];
  maxHistoryLength: number;
  addToHistory: (point: {
    timestamp: number;
    speed: number;
    throttle: number;
    brake: number;
    gear: number;
  }) => void;
  clearHistory: () => void;

  // Reset all state
  reset: () => void;
}

const initialState = {
  isConnected: false,
  playerCarIndex: 0,
  session: null,
  telemetry: null,
  lapData: null,
  bestLapMs: null,
  carStatus: null,
  carDamage: null,
  telemetryHistory: [],
  maxHistoryLength: 300, // ~5 seconds at 60Hz
};

export const useTelemetryStore = create<TelemetryState>((set, get) => ({
  ...initialState,

  setConnected: (connected) => set({ isConnected: connected }),

  setPlayerCarIndex: (index) => set({ playerCarIndex: index }),

  setSession: (session) => set({ session }),

  setTelemetry: (telemetry) => {
    set({ telemetry });

    // Add to history for telemetry traces
    const state = get();
    const point = {
      timestamp: Date.now(),
      speed: telemetry.speed,
      throttle: telemetry.throttle,
      brake: telemetry.brake,
      gear: telemetry.gear,
    };
    state.addToHistory(point);
  },

  setLapData: (lapData) => {
    const prev = get().lapData;
    const isNewCompletedLap =
      lapData.last_lap_time_ms > 0 && lapData.last_lap_time_ms !== prev?.last_lap_time_ms;
    set((state) => ({
      lapData,
      bestLapMs:
        isNewCompletedLap && (state.bestLapMs === null || lapData.last_lap_time_ms < state.bestLapMs)
          ? lapData.last_lap_time_ms
          : state.bestLapMs,
    }));
  },

  setCarStatus: (carStatus) => set({ carStatus }),

  setCarDamage: (carDamage) => set({ carDamage }),

  addToHistory: (point) =>
    set((state) => {
      const newHistory = [...state.telemetryHistory, point];
      if (newHistory.length > state.maxHistoryLength) {
        newHistory.shift();
      }
      return { telemetryHistory: newHistory };
    }),

  clearHistory: () => set({ telemetryHistory: [] }),

  reset: () => set(initialState),
}));

// Selectors for common derived data
export const selectPlayerTelemetry = (state: TelemetryState) => state.telemetry;
export const selectPlayerLapData = (state: TelemetryState) => state.lapData;
export const selectSession = (state: TelemetryState) => state.session;

export const selectTyreTemps = (state: TelemetryState) => {
  if (!state.telemetry) return null;
  return {
    fl: state.telemetry.tyres_surface_temperature[2],
    fr: state.telemetry.tyres_surface_temperature[3],
    rl: state.telemetry.tyres_surface_temperature[0],
    rr: state.telemetry.tyres_surface_temperature[1],
  };
};

export const selectTyreWear = (state: TelemetryState) => {
  if (!state.carDamage) return null;
  return {
    fl: state.carDamage.tyres_wear[2],
    fr: state.carDamage.tyres_wear[3],
    rl: state.carDamage.tyres_wear[0],
    rr: state.carDamage.tyres_wear[1],
  };
};

export const selectFuel = (state: TelemetryState) => {
  if (!state.carStatus) return null;
  return {
    inTank: state.carStatus.fuel_in_tank,
    lapsRemaining: state.carStatus.fuel_remaining_laps,
    capacity: state.carStatus.fuel_capacity,
  };
};

export const selectERS = (state: TelemetryState) => {
  if (!state.carStatus) return null;
  const maxEnergy = 4000000; // 4 MJ
  return {
    stored: state.carStatus.ers_store_energy,
    percent: (state.carStatus.ers_store_energy / maxEnergy) * 100,
    deployMode: state.carStatus.ers_deploy_mode,
  };
};
