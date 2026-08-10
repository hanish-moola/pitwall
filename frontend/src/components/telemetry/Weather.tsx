/**
 * Weather and track conditions widget
 */

import { useSession } from '../../hooks';

export function Weather() {
  const { weatherName, trackTemp, airTemp } = useSession();

  const getWeatherIcon = () => {
    switch (weatherName) {
      case 'Clear':
        return '☀️';
      case 'Light Cloud':
        return '🌤️';
      case 'Overcast':
        return '☁️';
      case 'Light Rain':
        return '🌧️';
      case 'Heavy Rain':
        return '⛈️';
      case 'Storm':
        return '🌩️';
      default:
        return '🌡️';
    }
  };

  return (
    <div className="h-full flex flex-col bg-f1-black rounded-lg p-4">
      {/* Header */}
      <div className="text-sm text-gray-400 uppercase tracking-wider mb-4">
        Conditions
      </div>

      {/* Weather */}
      <div className="text-center flex-1 flex flex-col justify-center">
        <div className="text-4xl mb-2">{getWeatherIcon()}</div>
        <div className="text-lg font-bold text-white">{weatherName}</div>
      </div>

      {/* Temperatures */}
      <div className="grid grid-cols-2 gap-4">
        <div className="text-center">
          <div className="text-xs text-gray-400 mb-1">Track</div>
          <div className="text-xl font-bold text-orange-400">{trackTemp}°C</div>
        </div>
        <div className="text-center">
          <div className="text-xs text-gray-400 mb-1">Air</div>
          <div className="text-xl font-bold text-cyan-400">{airTemp}°C</div>
        </div>
      </div>
    </div>
  );
}
