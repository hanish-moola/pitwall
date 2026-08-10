/**
 * Telemetry trace chart (throttle, brake, speed over time)
 */

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  ResponsiveContainer,
  Legend,
} from 'recharts';
import { useTelemetryHistory } from '../../hooks';

export function TelemetryTrace() {
  const history = useTelemetryHistory();

  // Transform data for chart
  const data = history.map((point, index) => ({
    time: index,
    throttle: point.throttle * 100,
    brake: point.brake * 100,
    speed: point.speed,
    gear: point.gear,
  }));

  return (
    <div className="h-full flex flex-col bg-f1-black rounded-lg p-4">
      {/* Header */}
      <div className="text-sm text-gray-400 uppercase tracking-wider mb-2">
        Telemetry Trace
      </div>

      {/* Chart */}
      <div className="flex-1 min-h-0">
        {data.length > 0 ? (
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data} margin={{ top: 5, right: 5, bottom: 5, left: -20 }}>
              <XAxis
                dataKey="time"
                tick={false}
                axisLine={{ stroke: '#38383F' }}
              />
              <YAxis
                yAxisId="percent"
                domain={[0, 100]}
                tick={{ fill: '#888', fontSize: 10 }}
                axisLine={{ stroke: '#38383F' }}
                tickLine={false}
              />
              <YAxis
                yAxisId="speed"
                orientation="right"
                domain={[0, 350]}
                tick={{ fill: '#888', fontSize: 10 }}
                axisLine={{ stroke: '#38383F' }}
                tickLine={false}
              />
              <Legend
                wrapperStyle={{ fontSize: '10px' }}
                iconType="line"
                iconSize={8}
              />
              <Line
                yAxisId="percent"
                type="monotone"
                dataKey="throttle"
                stroke="#22C55E"
                strokeWidth={1.5}
                dot={false}
                name="Throttle %"
                isAnimationActive={false}
              />
              <Line
                yAxisId="percent"
                type="monotone"
                dataKey="brake"
                stroke="#EF4444"
                strokeWidth={1.5}
                dot={false}
                name="Brake %"
                isAnimationActive={false}
              />
              <Line
                yAxisId="speed"
                type="monotone"
                dataKey="speed"
                stroke="#3B82F6"
                strokeWidth={1.5}
                dot={false}
                name="Speed km/h"
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <div className="h-full flex items-center justify-center text-gray-500">
            Waiting for telemetry data...
          </div>
        )}
      </div>
    </div>
  );
}
