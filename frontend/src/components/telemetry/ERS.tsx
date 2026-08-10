/**
 * ERS (Energy Recovery System) status widget
 */

import { useERS } from '../../hooks';
import { clsx } from 'clsx';

export function ERS() {
  const { percent, deployModeName, deployMode } = useERS();

  // Color based on ERS level
  const getERSColor = () => {
    if (percent > 75) return 'bg-green-500';
    if (percent > 50) return 'bg-yellow-500';
    if (percent > 25) return 'bg-orange-500';
    return 'bg-red-500';
  };

  const getModeColor = () => {
    switch (deployMode) {
      case 0:
        return 'text-gray-400'; // None
      case 1:
        return 'text-green-400'; // Medium
      case 2:
        return 'text-yellow-400'; // Hotlap
      case 3:
        return 'text-red-400'; // Overtake
      default:
        return 'text-gray-400';
    }
  };

  return (
    <div className="h-full flex flex-col bg-f1-black rounded-lg p-4">
      {/* Header */}
      <div className="text-sm text-gray-400 uppercase tracking-wider mb-4">
        ERS
      </div>

      {/* ERS percentage */}
      <div className="text-center flex-1 flex flex-col justify-center">
        <div className="text-4xl font-bold text-white tabular-nums">
          {percent.toFixed(0)}%
        </div>
        <div className="text-sm text-gray-400">Energy Store</div>
      </div>

      {/* ERS bar */}
      <div className="w-full h-3 bg-gray-800 rounded-full overflow-hidden mb-4">
        <div
          className={clsx('h-full transition-all duration-300', getERSColor())}
          style={{ width: `${percent}%` }}
        />
      </div>

      {/* Deploy mode */}
      <div className="text-center">
        <div className="text-xs text-gray-400 mb-1">Deploy Mode</div>
        <div className={clsx('text-xl font-bold', getModeColor())}>
          {deployModeName}
        </div>
      </div>

      {/* Mode indicator bar */}
      <div className="flex justify-center gap-1 mt-2">
        {[0, 1, 2, 3].map((mode) => (
          <div
            key={mode}
            className={clsx(
              'w-6 h-1 rounded',
              mode === deployMode ? 'bg-f1-red' : 'bg-gray-700'
            )}
          />
        ))}
      </div>
    </div>
  );
}
