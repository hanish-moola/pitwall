/**
 * Speed display widget
 */

import { useSpeedRPM } from '../../hooks';

export function SpeedGauge() {
  const { speed, gear } = useSpeedRPM();

  return (
    <div className="h-full flex flex-col items-center justify-center bg-f1-black rounded-lg p-4">
      <div className="text-6xl font-bold text-white tabular-nums">
        {speed}
      </div>
      <div className="text-sm text-gray-400 uppercase tracking-wider">km/h</div>
      <div className="mt-4 flex items-center gap-2">
        <span className="text-gray-400 text-sm">Gear</span>
        <span className="text-3xl font-bold text-f1-red">
          {gear === -1 ? 'R' : gear === 0 ? 'N' : gear}
        </span>
      </div>
    </div>
  );
}
