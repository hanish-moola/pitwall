/**
 * Lap comparison view for analyzing multiple laps
 */

import { useState, useEffect } from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  ResponsiveContainer,
  Legend,
  Tooltip,
} from 'recharts';
import type { LapResponse, TelemetryPointResponse } from '../../types';

interface LapComparisonProps {
  lapIds?: number[];
}

const COLORS = ['#E10600', '#00D2BE', '#FFF500', '#0090FF', '#FF8700'];

export function LapComparison({ lapIds = [] }: LapComparisonProps) {
  const [laps, setLaps] = useState<LapResponse[]>([]);
  const [telemetry, setTelemetry] = useState<
    Record<number, TelemetryPointResponse[]>
  >({});
  const [loading, setLoading] = useState(false);
  const [selectedMetric, setSelectedMetric] = useState<
    'speed' | 'throttle' | 'brake'
  >('speed');

  useEffect(() => {
    if (lapIds.length < 2) return;

    const fetchComparison = async () => {
      setLoading(true);
      try {
        const response = await fetch(
          `/api/laps/compare?ids=${lapIds.join(',')}`
        );
        if (response.ok) {
          const data = await response.json();
          setLaps(data.laps);
          setTelemetry(data.telemetry);
        }
      } catch (error) {
        console.error('Error fetching comparison:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchComparison();
  }, [lapIds]);

  // Merge telemetry data for chart
  const chartData = (() => {
    if (Object.keys(telemetry).length === 0) return [];

    // Get all unique distances
    const allDistances = new Set<number>();
    Object.values(telemetry).forEach((points) => {
      points.forEach((p) => allDistances.add(Math.round(p.lap_distance / 10) * 10));
    });

    const sortedDistances = Array.from(allDistances).sort((a, b) => a - b);

    return sortedDistances.map((distance) => {
      const point: Record<string, number> = { distance };
      Object.entries(telemetry).forEach(([lapId, points]) => {
        const closest = points.reduce((prev, curr) =>
          Math.abs(curr.lap_distance - distance) <
          Math.abs(prev.lap_distance - distance)
            ? curr
            : prev
        );
        point[`lap_${lapId}_speed`] = closest.speed;
        point[`lap_${lapId}_throttle`] = closest.throttle * 100;
        point[`lap_${lapId}_brake`] = closest.brake * 100;
      });
      return point;
    });
  })();

  if (lapIds.length < 2) {
    return (
      <div className="h-full flex items-center justify-center bg-f1-black rounded-lg p-4">
        <div className="text-center text-gray-500">
          <p>Select at least 2 laps to compare</p>
        </div>
      </div>
    );
  }

  if (loading) {
    return (
      <div className="h-full flex items-center justify-center bg-f1-black rounded-lg p-4">
        <div className="text-center text-gray-400">Loading comparison...</div>
      </div>
    );
  }

  return (
    <div className="h-full flex flex-col bg-f1-black rounded-lg p-4">
      {/* Header */}
      <div className="flex justify-between items-center mb-4">
        <h3 className="text-lg font-bold text-white">Lap Comparison</h3>
        <div className="flex gap-2">
          {(['speed', 'throttle', 'brake'] as const).map((metric) => (
            <button
              key={metric}
              onClick={() => setSelectedMetric(metric)}
              className={`px-3 py-1 rounded text-sm ${
                selectedMetric === metric
                  ? 'bg-f1-red text-white'
                  : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
              }`}
            >
              {metric.charAt(0).toUpperCase() + metric.slice(1)}
            </button>
          ))}
        </div>
      </div>

      {/* Lap summaries */}
      <div className="grid grid-cols-5 gap-2 mb-4">
        {laps.map((lap, index) => (
          <div
            key={lap.id}
            className="p-2 rounded"
            style={{ borderLeft: `3px solid ${COLORS[index]}` }}
          >
            <div className="text-xs text-gray-400">Lap {lap.lap_number}</div>
            <div className="text-sm font-mono text-white">{lap.lap_time_str}</div>
            <div className="text-xs text-gray-500">{lap.tyre_compound_name}</div>
          </div>
        ))}
      </div>

      {/* Chart */}
      <div className="flex-1 min-h-0">
        {chartData.length > 0 ? (
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={chartData}>
              <XAxis
                dataKey="distance"
                tick={{ fill: '#888', fontSize: 10 }}
                axisLine={{ stroke: '#38383F' }}
                tickFormatter={(value) => `${(value / 1000).toFixed(1)}km`}
              />
              <YAxis
                tick={{ fill: '#888', fontSize: 10 }}
                axisLine={{ stroke: '#38383F' }}
                domain={selectedMetric === 'speed' ? [0, 350] : [0, 100]}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#15151E',
                  border: '1px solid #38383F',
                  borderRadius: '4px',
                }}
                labelFormatter={(value) => `${(value / 1000).toFixed(2)}km`}
              />
              <Legend />
              {laps.map((lap, index) => (
                <Line
                  key={lap.id}
                  type="monotone"
                  dataKey={`lap_${lap.id}_${selectedMetric}`}
                  stroke={COLORS[index]}
                  strokeWidth={1.5}
                  dot={false}
                  name={`Lap ${lap.lap_number}`}
                  isAnimationActive={false}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <div className="h-full flex items-center justify-center text-gray-500">
            No telemetry data available
          </div>
        )}
      </div>

      {/* Sector breakdown */}
      <div className="mt-4 border-t border-gray-800 pt-4">
        <h4 className="text-sm text-gray-400 mb-2">Sector Times</h4>
        <div className="grid grid-cols-4 gap-2 text-xs">
          <div className="text-gray-500">Lap</div>
          <div className="text-gray-500">S1</div>
          <div className="text-gray-500">S2</div>
          <div className="text-gray-500">S3</div>
          {laps.map((lap, index) => (
            <>
              <div
                key={`lap-${lap.id}`}
                className="font-mono"
                style={{ color: COLORS[index] }}
              >
                L{lap.lap_number}
              </div>
              <div key={`s1-${lap.id}`} className="font-mono text-gray-300">
                {formatSectorTime(lap.sector1_time_ms)}
              </div>
              <div key={`s2-${lap.id}`} className="font-mono text-gray-300">
                {formatSectorTime(lap.sector2_time_ms)}
              </div>
              <div key={`s3-${lap.id}`} className="font-mono text-gray-300">
                {formatSectorTime(lap.sector3_time_ms)}
              </div>
            </>
          ))}
        </div>
      </div>
    </div>
  );
}

function formatSectorTime(ms: number): string {
  if (!ms || ms <= 0) return '--.--.---';
  const seconds = (ms / 1000).toFixed(3);
  return seconds;
}
