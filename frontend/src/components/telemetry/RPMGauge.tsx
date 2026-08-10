/**
 * RPM gauge widget with visual indicator
 */

import { useSpeedRPM } from '../../hooks';

export function RPMGauge() {
  const { rpm, throttle, brake } = useSpeedRPM();

  // Assume max RPM is around 15000
  const maxRPM = 15000;
  const rpmPercent = Math.min((rpm / maxRPM) * 100, 100);

  // Color based on RPM
  const getRPMColor = () => {
    if (rpmPercent > 90) return 'bg-red-500';
    if (rpmPercent > 75) return 'bg-yellow-500';
    return 'bg-green-500';
  };

  return (
    <div className="h-full flex flex-col bg-f1-black rounded-lg p-4">
      {/* RPM Display */}
      <div className="text-center mb-4">
        <div className="text-4xl font-bold text-white tabular-nums">
          {rpm.toLocaleString()}
        </div>
        <div className="text-sm text-gray-400 uppercase tracking-wider">RPM</div>
      </div>

      {/* RPM Bar */}
      <div className="w-full h-4 bg-gray-800 rounded-full overflow-hidden mb-4">
        <div
          className={`h-full transition-all duration-75 ${getRPMColor()}`}
          style={{ width: `${rpmPercent}%` }}
        />
      </div>

      {/* Throttle/Brake indicators */}
      <div className="grid grid-cols-2 gap-2">
        <div>
          <div className="text-xs text-gray-400 mb-1">Throttle</div>
          <div className="h-2 bg-gray-800 rounded-full overflow-hidden">
            <div
              className="h-full bg-green-500 transition-all duration-75"
              style={{ width: `${throttle * 100}%` }}
            />
          </div>
        </div>
        <div>
          <div className="text-xs text-gray-400 mb-1">Brake</div>
          <div className="h-2 bg-gray-800 rounded-full overflow-hidden">
            <div
              className="h-full bg-red-500 transition-all duration-75"
              style={{ width: `${brake * 100}%` }}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
