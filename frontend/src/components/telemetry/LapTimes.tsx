/**
 * Lap times display widget
 */

import { useLapTimes, useSession, formatLapTime } from '../../hooks';
import { clsx } from 'clsx';

export function LapTimes() {
  const { currentLapTime, lastLapTime, currentLap, sector, sector1Time, sector2Time, isInvalid } =
    useLapTimes();
  const { totalLaps, sessionTypeName } = useSession();

  // Sector colors based on validity/completion
  const getSectorClass = (sectorNum: number, time: number) => {
    if (time > 0) return 'text-green-400'; // Completed
    if (sector === sectorNum - 1) return 'text-yellow-400'; // Current
    return 'text-gray-500'; // Not started
  };

  return (
    <div className="h-full flex flex-col bg-f1-black rounded-lg p-4">
      {/* Header */}
      <div className="flex justify-between items-center mb-4">
        <div className="text-sm text-gray-400 uppercase tracking-wider">
          Lap Times
        </div>
        <div className="text-sm text-white">
          Lap {currentLap}/{totalLaps || '--'}
        </div>
      </div>

      {/* Current lap time */}
      <div className="text-center mb-4">
        <div className="text-xs text-gray-400 mb-1">Current</div>
        <div
          className={clsx(
            'text-4xl font-bold tabular-nums',
            isInvalid ? 'text-red-400' : 'text-white'
          )}
        >
          {formatLapTime(currentLapTime)}
        </div>
        {isInvalid && (
          <div className="text-xs text-red-400 mt-1">INVALID LAP</div>
        )}
      </div>

      {/* Last lap */}
      <div className="text-center mb-4">
        <div className="text-xs text-gray-400 mb-1">Last Lap</div>
        <div className="text-2xl font-bold text-purple-400 tabular-nums">
          {formatLapTime(lastLapTime)}
        </div>
      </div>

      {/* Sectors */}
      <div className="grid grid-cols-3 gap-2">
        <div className="text-center">
          <div className="text-xs text-gray-400 mb-1">S1</div>
          <div className={clsx('text-sm font-mono', getSectorClass(1, sector1Time))}>
            {sector1Time > 0 ? formatLapTime(sector1Time).slice(2) : '--.--.---'}
          </div>
        </div>
        <div className="text-center">
          <div className="text-xs text-gray-400 mb-1">S2</div>
          <div className={clsx('text-sm font-mono', getSectorClass(2, sector2Time))}>
            {sector2Time > 0 ? formatLapTime(sector2Time).slice(2) : '--.--.---'}
          </div>
        </div>
        <div className="text-center">
          <div className="text-xs text-gray-400 mb-1">S3</div>
          <div className={clsx('text-sm font-mono', getSectorClass(3, 0))}>
            --.--.---
          </div>
        </div>
      </div>

      {/* Session type */}
      <div className="mt-auto pt-2 text-center">
        <span className="text-xs text-gray-500">{sessionTypeName}</span>
      </div>
    </div>
  );
}
