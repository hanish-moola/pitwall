/**
 * WebSocket connection status indicator
 */

import { clsx } from 'clsx';

interface ConnectionStatusProps {
  state: 'connecting' | 'connected' | 'disconnected' | 'error';
}

export function ConnectionStatus({ state }: ConnectionStatusProps) {
  const getStatusColor = () => {
    switch (state) {
      case 'connected':
        return 'bg-green-500';
      case 'connecting':
        return 'bg-yellow-500 animate-pulse';
      case 'error':
        return 'bg-red-500';
      default:
        return 'bg-gray-500';
    }
  };

  const getStatusText = () => {
    switch (state) {
      case 'connected':
        return 'Connected';
      case 'connecting':
        return 'Connecting...';
      case 'error':
        return 'Error';
      default:
        return 'Disconnected';
    }
  };

  return (
    <div className="flex items-center gap-2">
      <div className={clsx('w-2 h-2 rounded-full', getStatusColor())} />
      <span className="text-xs text-gray-400">{getStatusText()}</span>
    </div>
  );
}
