/**
 * Minimap - plots the car's racing line for a lap using stored world position data
 */

import { useMemo } from 'react';
import type { TelemetryPointResponse } from '../../types';

interface MinimapProps {
  telemetry: TelemetryPointResponse[];
  colorBy?: 'speed' | 'throttle' | 'brake' | 'none';
  width?: number;
  height?: number;
}

const PADDING = 20;

export function Minimap({
  telemetry,
  colorBy = 'speed',
  width = 500,
  height = 500,
}: MinimapProps) {
  const points = useMemo(
    () =>
      telemetry.filter(
        (p) => p.world_position_x !== null && p.world_position_z !== null
      ) as (TelemetryPointResponse & {
        world_position_x: number;
        world_position_z: number;
      })[],
    [telemetry]
  );

  const path = useMemo(() => {
    if (points.length === 0) return null;

    const xs = points.map((p) => p.world_position_x);
    const zs = points.map((p) => p.world_position_z);
    const minX = Math.min(...xs);
    const maxX = Math.max(...xs);
    const minZ = Math.min(...zs);
    const maxZ = Math.max(...zs);

    const rangeX = maxX - minX || 1;
    const rangeZ = maxZ - minZ || 1;
    const scale = Math.min(
      (width - PADDING * 2) / rangeX,
      (height - PADDING * 2) / rangeZ
    );

    const offsetX = (width - rangeX * scale) / 2;
    const offsetZ = (height - rangeZ * scale) / 2;

    const project = (x: number, z: number) => [
      offsetX + (x - minX) * scale,
      offsetZ + (z - minZ) * scale,
    ];

    const speeds = points.map((p) => p.speed);
    const maxSpeed = Math.max(...speeds, 1);

    return points.map((p, i) => {
      const [px, py] = project(p.world_position_x, p.world_position_z);
      let color = '#00D2BE';
      if (colorBy === 'speed') {
        const t = p.speed / maxSpeed;
        color = `hsl(${t * 130}, 90%, 55%)`; // red (slow) -> green (fast)
      } else if (colorBy === 'throttle') {
        color = `rgba(0, 210, 190, ${0.2 + p.throttle * 0.8})`;
      } else if (colorBy === 'brake') {
        color = p.brake > 0.05 ? '#E10600' : '#38383F';
      }
      return { x: px, y: py, color, key: i };
    });
  }, [points, width, height, colorBy]);

  if (!path || path.length < 2) {
    return (
      <div className="h-full flex items-center justify-center text-gray-500 text-sm">
        No position data recorded for this lap
      </div>
    );
  }

  const lineD = path.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.x} ${p.y}`).join(' ');
  const startPoint = path[0];

  return (
    <svg
      width={width}
      height={height}
      viewBox={`0 0 ${width} ${height}`}
      className="bg-f1-black rounded"
    >
      {/* Base track outline */}
      <path
        d={lineD}
        fill="none"
        stroke="#38383F"
        strokeWidth={6}
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Colored racing line segments */}
      {path.slice(1).map((p, i) => (
        <line
          key={p.key}
          x1={path[i].x}
          y1={path[i].y}
          x2={p.x}
          y2={p.y}
          stroke={p.color}
          strokeWidth={3}
          strokeLinecap="round"
        />
      ))}

      {/* Start/finish marker */}
      <circle cx={startPoint.x} cy={startPoint.y} r={5} fill="#FFF500" stroke="#000" strokeWidth={1} />
    </svg>
  );
}
