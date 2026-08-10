/**
 * Fuel status widget
 */

import { useFuel } from '../../hooks';
import { clsx } from 'clsx';

export function Fuel() {
  const { inTank, lapsRemaining, capacity } = useFuel();

  const fuelPercent = capacity > 0 ? (inTank / capacity) * 100 : 0;

  // Color based on fuel level
  const getFuelColor = () => {
    if (lapsRemaining < 3) return 'bg-red-500';
    if (lapsRemaining < 5) return 'bg-orange-500';
    if (lapsRemaining < 10) return 'bg-yellow-500';
    return 'bg-green-500';
  };

  const getTextColor = () => {
    if (lapsRemaining < 3) return 'text-red-400';
    if (lapsRemaining < 5) return 'text-orange-400';
    if (lapsRemaining < 10) return 'text-yellow-400';
    return 'text-green-400';
  };

  return (
    <div className="h-full flex flex-col bg-f1-black rounded-lg p-4">
      {/* Header */}
      <div className="text-sm text-gray-400 uppercase tracking-wider mb-4">
        Fuel
      </div>

      {/* Fuel remaining */}
      <div className="text-center flex-1 flex flex-col justify-center">
        <div className={clsx('text-4xl font-bold tabular-nums', getTextColor())}>
          {inTank.toFixed(1)}
        </div>
        <div className="text-sm text-gray-400">kg remaining</div>
      </div>

      {/* Fuel bar */}
      <div className="w-full h-3 bg-gray-800 rounded-full overflow-hidden mb-4">
        <div
          className={clsx('h-full transition-all duration-300', getFuelColor())}
          style={{ width: `${fuelPercent}%` }}
        />
      </div>

      {/* Laps remaining */}
      <div className="text-center">
        <div className="text-xs text-gray-400 mb-1">Laps Remaining</div>
        <div className={clsx('text-2xl font-bold', getTextColor())}>
          {lapsRemaining.toFixed(1)}
        </div>
      </div>

      {/* Warning */}
      {lapsRemaining < 5 && lapsRemaining > 0 && (
        <div className="mt-2 text-center">
          <span className="text-xs text-orange-400 animate-pulse">
            LOW FUEL WARNING
          </span>
        </div>
      )}
    </div>
  );
}
