/**
 * Lap Review - pick a past session and lap, see stats + racing line minimap
 */

import { useState, useEffect } from 'react';
import { Minimap } from './Minimap';
import type { SessionResponse, LapResponse, TelemetryPointResponse } from '../../types';

export function LapReview() {
  const [sessions, setSessions] = useState<SessionResponse[]>([]);
  const [selectedSessionId, setSelectedSessionId] = useState<number | null>(null);
  const [laps, setLaps] = useState<LapResponse[]>([]);
  const [selectedLapId, setSelectedLapId] = useState<number | null>(null);
  const [telemetry, setTelemetry] = useState<TelemetryPointResponse[]>([]);
  const [colorBy, setColorBy] = useState<'speed' | 'throttle' | 'brake' | 'none'>('speed');
  const [loading, setLoading] = useState(false);

  // Load sessions on mount
  useEffect(() => {
    fetch('/api/sessions')
      .then((r) => r.json())
      .then((data) => {
        setSessions(data.sessions);
        if (data.sessions.length > 0) {
          setSelectedSessionId(data.sessions[0].id);
        }
      })
      .catch((err) => console.error('Error fetching sessions:', err));
  }, []);

  // Load laps when session changes
  useEffect(() => {
    if (selectedSessionId === null) return;
    setLaps([]);
    setSelectedLapId(null);
    fetch(`/api/laps/session/${selectedSessionId}`)
      .then((r) => r.json())
      .then((data: LapResponse[]) => {
        setLaps(data);
        if (data.length > 0) {
          setSelectedLapId(data[data.length - 1].id);
        }
      })
      .catch((err) => console.error('Error fetching laps:', err));
  }, [selectedSessionId]);

  // Load telemetry when lap changes
  useEffect(() => {
    if (selectedLapId === null) {
      setTelemetry([]);
      return;
    }
    setLoading(true);
    fetch(`/api/laps/${selectedLapId}/telemetry`)
      .then((r) => r.json())
      .then((data) => setTelemetry(data.telemetry))
      .catch((err) => console.error('Error fetching telemetry:', err))
      .finally(() => setLoading(false));
  }, [selectedLapId]);

  const selectedLap = laps.find((l) => l.id === selectedLapId);

  return (
    <div className="p-4 grid grid-cols-1 lg:grid-cols-[300px_1fr] gap-4">
      {/* Sidebar: session/lap pickers */}
      <div className="space-y-4">
        <div>
          <label className="text-xs text-gray-400 block mb-1">Session</label>
          <select
            className="w-full bg-f1-gray border border-gray-700 rounded px-2 py-1 text-sm"
            value={selectedSessionId ?? ''}
            onChange={(e) => setSelectedSessionId(Number(e.target.value))}
          >
            {sessions.map((s) => (
              <option key={s.id} value={s.id}>
                {s.track_name} — {new Date(s.created_at).toLocaleString()}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="text-xs text-gray-400 block mb-1">Lap</label>
          <div className="max-h-96 overflow-y-auto space-y-1">
            {laps.map((lap) => (
              <button
                key={lap.id}
                onClick={() => setSelectedLapId(lap.id)}
                className={`w-full text-left px-2 py-1 rounded text-sm flex justify-between ${
                  lap.id === selectedLapId
                    ? 'bg-f1-red text-white'
                    : 'bg-gray-800 text-gray-300 hover:bg-gray-700'
                }`}
              >
                <span>Lap {lap.lap_number}</span>
                <span className="font-mono">{lap.lap_time_str}</span>
              </button>
            ))}
            {laps.length === 0 && (
              <p className="text-xs text-gray-500">No laps recorded for this session yet.</p>
            )}
          </div>
        </div>

        <div>
          <label className="text-xs text-gray-400 block mb-1">Color racing line by</label>
          <div className="flex gap-1">
            {(['speed', 'throttle', 'brake'] as const).map((metric) => (
              <button
                key={metric}
                onClick={() => setColorBy(metric)}
                className={`flex-1 px-2 py-1 rounded text-xs ${
                  colorBy === metric
                    ? 'bg-f1-red text-white'
                    : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
                }`}
              >
                {metric[0].toUpperCase() + metric.slice(1)}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Main: minimap + stats */}
      <div className="bg-f1-black rounded-lg p-4">
        {selectedLap && (
          <div className="flex justify-between items-center mb-4">
            <div>
              <h3 className="text-lg font-bold text-white">
                Lap {selectedLap.lap_number} — {selectedLap.lap_time_str}
              </h3>
              <p className="text-xs text-gray-500">
                {selectedLap.tyre_compound_name} · P{selectedLap.position || '-'}
                {!selectedLap.is_valid && (
                  <span className="text-f1-red ml-2">Invalid lap</span>
                )}
              </p>
            </div>
          </div>
        )}

        {loading ? (
          <div className="h-[500px] flex items-center justify-center text-gray-400">
            Loading telemetry...
          </div>
        ) : (
          <div className="flex justify-center">
            <Minimap telemetry={telemetry} colorBy={colorBy} width={500} height={500} />
          </div>
        )}
      </div>
    </div>
  );
}
