/**
 * Race position and gaps widget
 */

import { usePosition, formatGap } from '../../hooks';

export function Position() {
  const { position, gapToLeader, gapAhead, pitStatus, numPitStops } = usePosition();

  const getPitStatusText = () => {
    if (pitStatus === 1) return 'PITTING';
    if (pitStatus === 2) return 'IN PIT';
    return null;
  };

  const pitStatusText = getPitStatusText();

  return (
    <div className="h-full flex flex-col bg-f1-black rounded-lg p-4">
      {/* Header */}
      <div className="flex justify-between items-center mb-4">
        <div className="text-sm text-gray-400 uppercase tracking-wider">
          Position
        </div>
        {pitStatusText && (
          <div className="text-xs font-bold text-yellow-400 animate-pulse">
            {pitStatusText}
          </div>
        )}
      </div>

      {/* Position */}
      <div className="text-center flex-1 flex flex-col justify-center">
        <div className="text-6xl font-bold text-white">
          P{position || '--'}
        </div>
      </div>

      {/* Gaps */}
      <div className="grid grid-cols-2 gap-4 mt-4">
        <div className="text-center">
          <div className="text-xs text-gray-400 mb-1">To Leader</div>
          <div className="text-sm font-mono text-gray-300">
            {gapToLeader > 0 ? formatGap(gapToLeader) : '---.---'}
          </div>
        </div>
        <div className="text-center">
          <div className="text-xs text-gray-400 mb-1">To Car Ahead</div>
          <div className="text-sm font-mono text-gray-300">
            {gapAhead > 0 ? formatGap(gapAhead) : '---.---'}
          </div>
        </div>
      </div>

      {/* Pit stops */}
      <div className="text-center mt-4 pt-2 border-t border-gray-800">
        <span className="text-xs text-gray-500">Pit stops: {numPitStops}</span>
      </div>
    </div>
  );
}
