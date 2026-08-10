/**
 * Zustand store for dashboard layout and configuration
 */

import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { WidgetConfig, DashboardLayout, WidgetType } from '../types';

interface DashboardState {
  // Current layout
  layout: WidgetConfig[];
  setLayout: (layout: WidgetConfig[]) => void;

  // Saved layouts
  savedLayouts: DashboardLayout[];
  saveLayout: (name: string) => void;
  loadLayout: (id: string) => void;
  deleteLayout: (id: string) => void;

  // Widget management
  addWidget: (type: WidgetType) => void;
  removeWidget: (id: string) => void;

  // Edit mode
  isEditing: boolean;
  setEditing: (editing: boolean) => void;
}

// Default dashboard layout
const defaultLayout: WidgetConfig[] = [
  { i: 'speed', x: 0, y: 0, w: 2, h: 2, type: 'speed', minW: 2, minH: 2 },
  { i: 'rpm', x: 2, y: 0, w: 2, h: 2, type: 'rpm', minW: 2, minH: 2 },
  { i: 'tyreTemps', x: 4, y: 0, w: 3, h: 3, type: 'tyreTemps', minW: 3, minH: 3 },
  { i: 'tyreDeg', x: 7, y: 0, w: 3, h: 3, type: 'tyreDeg', minW: 3, minH: 3 },
  { i: 'lapTimes', x: 0, y: 2, w: 4, h: 2, type: 'lapTimes', minW: 3, minH: 2 },
  { i: 'position', x: 4, y: 3, w: 2, h: 2, type: 'position', minW: 2, minH: 2 },
  { i: 'fuel', x: 6, y: 3, w: 2, h: 2, type: 'fuel', minW: 2, minH: 2 },
  { i: 'ers', x: 8, y: 3, w: 2, h: 2, type: 'ers', minW: 2, minH: 2 },
  { i: 'telemetryTrace', x: 0, y: 4, w: 6, h: 3, type: 'telemetryTrace', minW: 4, minH: 3 },
];

export const useDashboardStore = create<DashboardState>()(
  persist(
    (set, get) => ({
      layout: defaultLayout,

      setLayout: (layout) => set({ layout }),

      savedLayouts: [],

      saveLayout: (name) => {
        const id = `layout-${Date.now()}`;
        const newLayout: DashboardLayout = {
          id,
          name,
          widgets: [...get().layout],
        };
        set((state) => ({
          savedLayouts: [...state.savedLayouts, newLayout],
        }));
      },

      loadLayout: (id) => {
        const layout = get().savedLayouts.find((l) => l.id === id);
        if (layout) {
          set({ layout: layout.widgets });
        }
      },

      deleteLayout: (id) => {
        set((state) => ({
          savedLayouts: state.savedLayouts.filter((l) => l.id !== id),
        }));
      },

      addWidget: (type) => {
        const id = `${type}-${Date.now()}`;
        const newWidget: WidgetConfig = {
          i: id,
          x: 0,
          y: Infinity, // Will be placed at the bottom
          w: 2,
          h: 2,
          type,
          minW: 2,
          minH: 2,
        };
        set((state) => ({
          layout: [...state.layout, newWidget],
        }));
      },

      removeWidget: (id) => {
        set((state) => ({
          layout: state.layout.filter((w) => w.i !== id),
        }));
      },

      isEditing: false,

      setEditing: (editing) => set({ isEditing: editing }),
    }),
    {
      name: 'f1-dashboard-storage',
      partialize: (state) => ({
        layout: state.layout,
        savedLayouts: state.savedLayouts,
      }),
    }
  )
);

// Widget type metadata
export const widgetTypes: Record<
  WidgetType,
  { name: string; description: string; defaultSize: { w: number; h: number } }
> = {
  speed: {
    name: 'Speed',
    description: 'Current speed in km/h',
    defaultSize: { w: 2, h: 2 },
  },
  rpm: {
    name: 'RPM',
    description: 'Engine RPM gauge',
    defaultSize: { w: 2, h: 2 },
  },
  tyreTemps: {
    name: 'Tyre Temperatures',
    description: 'Surface temperature heatmap',
    defaultSize: { w: 3, h: 3 },
  },
  tyreDeg: {
    name: 'Tyre Degradation',
    description: 'Tyre wear percentages',
    defaultSize: { w: 3, h: 3 },
  },
  lapTimes: {
    name: 'Lap Times',
    description: 'Current, last, and best lap times',
    defaultSize: { w: 4, h: 2 },
  },
  position: {
    name: 'Position',
    description: 'Race position and gaps',
    defaultSize: { w: 2, h: 2 },
  },
  fuel: {
    name: 'Fuel',
    description: 'Fuel remaining and laps',
    defaultSize: { w: 2, h: 2 },
  },
  ers: {
    name: 'ERS',
    description: 'Energy store and deploy mode',
    defaultSize: { w: 2, h: 2 },
  },
  weather: {
    name: 'Weather',
    description: 'Track and air conditions',
    defaultSize: { w: 2, h: 2 },
  },
  telemetryTrace: {
    name: 'Telemetry Trace',
    description: 'Throttle, brake, speed over time',
    defaultSize: { w: 6, h: 3 },
  },
  raceEngineer: {
    name: 'Race Engineer',
    description: 'AI strategy assistant',
    defaultSize: { w: 4, h: 4 },
  },
};
