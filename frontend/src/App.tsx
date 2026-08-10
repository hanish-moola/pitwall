/**
 * Main App component
 */

import { useState, useEffect, useRef } from 'react';
import { useWebSocket } from './hooks';
import { DashboardGrid, DashboardToolbar } from './components/dashboard';
import { ClassicDashboard } from './components/classic';
import { ConnectionStatus } from './components/ConnectionStatus';
import { LapReview } from './components/analysis';

function App() {
  const { connectionState } = useWebSocket();
  const [width, setWidth] = useState(1200);
  const [view, setView] = useState<'classic' | 'custom' | 'review'>('classic');
  const containerRef = useRef<HTMLDivElement>(null);

  // Track container width for grid layout
  useEffect(() => {
    const updateWidth = () => {
      if (containerRef.current) {
        setWidth(containerRef.current.offsetWidth - 32); // Account for padding
      }
    };

    updateWidth();
    window.addEventListener('resize', updateWidth);
    return () => window.removeEventListener('resize', updateWidth);
  }, []);

  return (
    <div className="min-h-screen bg-f1-black text-white">
      {/* Header */}
      <header className="bg-f1-gray border-b border-gray-700">
        <div className="px-4 py-3 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <h1 className="text-xl font-bold text-f1-red">F1 Telemetry</h1>
            <span className="text-sm text-gray-400">Real-time Dashboard</span>
            <nav className="flex gap-1 ml-4">
              <button
                onClick={() => setView('classic')}
                className={`px-3 py-1 rounded text-sm ${
                  view === 'classic'
                    ? 'bg-f1-red text-white'
                    : 'bg-gray-800 text-gray-300 hover:bg-gray-700'
                }`}
              >
                Dashboard
              </button>
              <button
                onClick={() => setView('custom')}
                className={`px-3 py-1 rounded text-sm ${
                  view === 'custom'
                    ? 'bg-f1-red text-white'
                    : 'bg-gray-800 text-gray-300 hover:bg-gray-700'
                }`}
              >
                Custom Grid
              </button>
              <button
                onClick={() => setView('review')}
                className={`px-3 py-1 rounded text-sm ${
                  view === 'review'
                    ? 'bg-f1-red text-white'
                    : 'bg-gray-800 text-gray-300 hover:bg-gray-700'
                }`}
              >
                Lap Review
              </button>
            </nav>
          </div>
          <ConnectionStatus state={connectionState} />
        </div>
      </header>

      {/* Toolbar */}
      {view === 'custom' && <DashboardToolbar />}

      {/* Main content */}
      <main ref={containerRef} className="p-4">
        {view === 'review' ? (
          <LapReview />
        ) : connectionState === 'connected' ? (
          view === 'classic' ? <ClassicDashboard /> : <DashboardGrid width={width} />
        ) : (
          <div className="flex flex-col items-center justify-center min-h-[60vh] text-center">
            <div className="text-6xl mb-4">🏎️</div>
            <h2 className="text-2xl font-bold text-white mb-2">
              Waiting for Connection
            </h2>
            <p className="text-gray-400 max-w-md">
              {connectionState === 'connecting' ? (
                'Connecting to telemetry server...'
              ) : connectionState === 'error' ? (
                'Connection error. Make sure the backend server is running.'
              ) : (
                <>
                  Start the F1 25 game with telemetry enabled, or connect to the
                  backend server to see live data.
                </>
              )}
            </p>
            <div className="mt-8 text-sm text-gray-500">
              <p>Server: ws://localhost:8001/ws/telemetry</p>
              <p>UDP Port: 20777</p>
            </div>

            {/* Demo mode link */}
            <div className="mt-8">
              <p className="text-xs text-gray-500 mb-2">
                Dashboard preview (no live data):
              </p>
              {view === 'classic' ? (
                <ClassicDashboard />
              ) : (
                <DashboardGrid width={Math.min(width, 800)} />
              )}
            </div>
          </div>
        )}
      </main>

      {/* Footer */}
      <footer className="fixed bottom-0 left-0 right-0 bg-f1-gray border-t border-gray-700 px-4 py-2">
        <div className="flex items-center justify-between text-xs text-gray-500">
          <span>F1 Telemetry App v1.0.0</span>
          <span>Powered by Claude AI</span>
        </div>
      </footer>
    </div>
  );
}

export default App;
