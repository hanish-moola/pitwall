/**
 * Tyre temperatures heatmap widget
 */

import { useTyreTemps, useTyreCompound } from '../../hooks';
import { clsx } from 'clsx';

export function TyreTemps() {
  const temps = useTyreTemps();
  const { compoundName, compoundColor, age } = useTyreCompound();

  // Temperature color gradient (cold blue -> optimal green -> hot red)
  const getTempColor = (temp: number) => {
    if (temp < 70) return 'bg-blue-500';
    if (temp < 85) return 'bg-cyan-500';
    if (temp < 95) return 'bg-green-500';
    if (temp < 105) return 'bg-yellow-500';
    if (temp < 115) return 'bg-orange-500';
    return 'bg-red-500';
  };

  const TyreBox = ({
    temp,
    position,
  }: {
    temp: number;
    position: 'FL' | 'FR' | 'RL' | 'RR';
  }) => (
    <div
      className={clsx(
        'flex flex-col items-center justify-center rounded-lg p-3',
        getTempColor(temp)
      )}
    >
      <div className="text-xs text-white/80 font-medium">{position}</div>
      <div className="text-2xl font-bold text-white">{temp}°</div>
    </div>
  );

  return (
    <div className="h-full flex flex-col bg-f1-black rounded-lg p-4">
      {/* Header */}
      <div className="flex justify-between items-center mb-4">
        <div className="text-sm text-gray-400 uppercase tracking-wider">
          Tyre Temps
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

      {/* Car outline with tyres */}
      <div className="flex-1 flex items-center justify-center">
        <div className="relative w-full max-w-[200px]">
          {/* Car body silhouette */}
          <div className="absolute inset-x-8 inset-y-4 bg-gray-800/50 rounded-lg" />

          {/* Tyres grid */}
          <div className="relative grid grid-cols-2 gap-4">
            <TyreBox temp={temps.fl} position="FL" />
            <TyreBox temp={temps.fr} position="FR" />
            <TyreBox temp={temps.rl} position="RL" />
            <TyreBox temp={temps.rr} position="RR" />
          </div>
        </div>
      </div>

      {/* Legend */}
      <div className="flex justify-center gap-1 mt-4">
        <div className="flex items-center gap-1 text-xs text-gray-400">
          <div className="w-3 h-3 bg-blue-500 rounded" />
          <span>Cold</span>
        </div>
        <div className="flex items-center gap-1 text-xs text-gray-400">
          <div className="w-3 h-3 bg-green-500 rounded" />
          <span>Optimal</span>
        </div>
        <div className="flex items-center gap-1 text-xs text-gray-400">
          <div className="w-3 h-3 bg-red-500 rounded" />
          <span>Hot</span>
        </div>
      </div>
    </div>
  );
}
