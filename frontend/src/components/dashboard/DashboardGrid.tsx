/**
 * Dashboard grid layout using react-grid-layout
 */

import { useCallback } from 'react';
import GridLayout from 'react-grid-layout';
import 'react-grid-layout/css/styles.css';

import { useDashboardStore, widgetTypes } from '../../stores';
import type { WidgetConfig, WidgetType } from '../../types';
import {
  SpeedGauge,
  RPMGauge,
  TyreTemps,
  TyreDeg,
  LapTimes,
  Position,
  Fuel,
  ERS,
  Weather,
  TelemetryTrace,
} from '../telemetry';
import { RaceEngineer } from '../ai';

// Widget component map
const widgetComponents: Record<WidgetType, React.ComponentType> = {
  speed: SpeedGauge,
  rpm: RPMGauge,
  tyreTemps: TyreTemps,
  tyreDeg: TyreDeg,
  lapTimes: LapTimes,
  position: Position,
  fuel: Fuel,
  ers: ERS,
  weather: Weather,
  telemetryTrace: TelemetryTrace,
  raceEngineer: RaceEngineer,
};

interface DashboardGridProps {
  width?: number;
}

export function DashboardGrid({ width = 1200 }: DashboardGridProps) {
  const { layout, setLayout, isEditing, removeWidget } = useDashboardStore();

  // Convert our layout to react-grid-layout format
  const gridLayout = layout.map((widget) => ({
    i: widget.i,
    x: widget.x,
    y: widget.y,
    w: widget.w,
    h: widget.h,
    minW: widget.minW,
    minH: widget.minH,
  }));

  const handleLayoutChange = useCallback(
    (newLayout: GridLayout.Layout[]) => {
      const updatedWidgets: WidgetConfig[] = newLayout.map((item) => {
        const existing = layout.find((w) => w.i === item.i);
        return {
          i: item.i,
          x: item.x,
          y: item.y,
          w: item.w,
          h: item.h,
          type: existing?.type || 'speed',
          minW: existing?.minW,
          minH: existing?.minH,
        };
      });
      setLayout(updatedWidgets);
    },
    [layout, setLayout]
  );

  const renderWidget = (widget: WidgetConfig) => {
    const Component = widgetComponents[widget.type];
    if (!Component) return null;

    return (
      <div key={widget.i} className="relative group">
        {/* Widget content */}
        <div className="h-full w-full overflow-hidden">
          <Component />
        </div>

        {/* Edit mode overlay */}
        {isEditing && (
          <>
            {/* Drag handle indicator */}
            <div className="absolute top-0 left-0 right-0 h-6 bg-gradient-to-b from-f1-red/30 to-transparent cursor-move" />

            {/* Widget info */}
            <div className="absolute top-1 left-2 text-xs text-white/70">
              {widgetTypes[widget.type]?.name}
            </div>

            {/* Remove button */}
            <button
              onClick={() => removeWidget(widget.i)}
              className="absolute top-1 right-1 w-5 h-5 bg-red-600 text-white rounded-full
                         flex items-center justify-center text-xs opacity-0 group-hover:opacity-100
                         transition-opacity hover:bg-red-700"
            >
              ×
            </button>
          </>
        )}
      </div>
    );
  };

  return (
    <GridLayout
      className="layout"
      layout={gridLayout}
      cols={12}
      rowHeight={80}
      width={width}
      onLayoutChange={handleLayoutChange}
      isDraggable={isEditing}
      isResizable={isEditing}
      draggableHandle=".react-grid-item"
      compactType="vertical"
      preventCollision={false}
    >
      {layout.map(renderWidget)}
    </GridLayout>
  );
}
