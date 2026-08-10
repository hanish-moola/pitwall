/**
 * Tyre degradation/wear widget
 */

import { useTyreWear, useTyreCompound } from '../../hooks';
import { clsx } from 'clsx';

export function TyreDeg() {
  const wear = useTyreWear();
  const { compoundName, compoundColor, age } = useTyreCompound();

  // Wear color (green -> yellow -> red)
  const getWearColor = (wearPercent: number) => {
    if (wearPercent < 30) return 'bg-green-500';
    if (wearPercent < 50) return 'bg-yellow-500';
    if (wearPercent < 70) return 'bg-orange-500';
    return 'bg-red-500';
  };

  const getWearTextColor = (wearPercent: number) => {
    if (wearPercent < 30) return 'text-green-400';
    if (wearPercent < 50) return 'text-yellow-400';
    if (wearPercent < 70) return 'text-orange-400';
    return 'text-red-400';
  };

  const TyreBar = ({
    wearPercent,
    position,
  }: {
    wearPercent: number;
    position: 'FL' | 'FR' | 'RL' | 'RR';
  }) => {
    const remaining = Math.max(0, 100 - wearPercent);

    return (
      <div className="flex flex-col items-center">
        <div className="text-xs text-gray-400 mb-1">{position}</div>
        <div className="w-8 h-24 bg-gray-800 rounded-full overflow-hidden flex flex-col-reverse">
          <div
            className={clsx('transition-all duration-300', getWearColor(wearPercent))}
            style={{ height: `${remaining}%` }}
          />
        </div>
        <div className={clsx('text-sm font-bold mt-1', getWearTextColor(wearPercent))}>
          {wearPercent.toFixed(0)}%
        </div>
      </div>
    );
  };

  return (
    <div className="h-full flex flex-col bg-f1-black rounded-lg p-4">
      {/* Header */}
      <div className="flex justify-between items-center mb-4">
        <div className="text-sm text-gray-400 uppercase tracking-wider">
          Tyre Wear
        </div>
        <div className="flex items-center gap-2">
          <div
            className="w-3 h-3 rounded-full"
            style={{ backgroundColor: compoundColor }}
          />
          <span className="text-sm text-white">{compoundName}</span>
          <span className="text-xs text-gray-400">({age} laps)</span>
        </div>
      </div>

      {/* Tyre bars */}
      <div className="flex-1 flex items-center justify-center">
        <div className="grid grid-cols-4 gap-6">
          <TyreBar wearPercent={wear.fl} position="FL" />
          <TyreBar wearPercent={wear.fr} position="FR" />
          <TyreBar wearPercent={wear.rl} position="RL" />
          <TyreBar wearPercent={wear.rr} position="RR" />
        </div>
      </div>

      {/* Average wear */}
      <div className="text-center mt-4">
        <span className="text-xs text-gray-400">Avg wear: </span>
        <span
          className={clsx(
            'text-sm font-bold',
            getWearTextColor((wear.fl + wear.fr + wear.rl + wear.rr) / 4)
          )}
        >
          {((wear.fl + wear.fr + wear.rl + wear.rr) / 4).toFixed(1)}%
        </span>
      </div>
    </div>
  );
}
