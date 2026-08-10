/**
 * WebSocket hook for real-time telemetry connection
 */

import { useEffect, useRef, useCallback, useState } from 'react';
import { useTelemetryStore } from '../stores';
import type {
  TelemetryPacket,
  LapDataPacket,
  CarStatusPacket,
  CarDamagePacket,
  SessionData,
  WebSocketMessage,
} from '../types';

interface UseWebSocketOptions {
  url?: string;
  reconnectInterval?: number;
  maxReconnectAttempts?: number;
}

export function useWebSocket(options: UseWebSocketOptions = {}) {
  const {
    url = `ws://${window.location.hostname}:8001/ws/telemetry`,
    reconnectInterval = 3000,
    maxReconnectAttempts = 10,
  } = options;

  const wsRef = useRef<WebSocket | null>(null);
  const reconnectAttemptsRef = useRef(0);
  const reconnectTimeoutRef = useRef<number | null>(null);

  const [connectionState, setConnectionState] = useState<
    'connecting' | 'connected' | 'disconnected' | 'error'
  >('disconnected');

  const {
    setConnected,
    setPlayerCarIndex,
    setSession,
    setTelemetry,
    setLapData,
    setCarStatus,
    setCarDamage,
  } = useTelemetryStore();

  const handleMessage = useCallback(
    (event: MessageEvent) => {
      try {
        const message = JSON.parse(event.data) as WebSocketMessage;
        const { channel, data } = message;

        switch (channel) {
          case 'telemetry': {
            const packet = data as TelemetryPacket;
            setPlayerCarIndex(packet.player_car_index);
            if (packet.cars && packet.cars[packet.player_car_index]) {
              setTelemetry(packet.cars[packet.player_car_index]);
            }
            break;
          }
          case 'lap_data': {
            const packet = data as LapDataPacket;
            if (packet.cars && packet.cars[packet.player_car_index]) {
              setLapData(packet.cars[packet.player_car_index]);
            }
            break;
          }
          case 'session': {
            setSession(data as SessionData);
            break;
          }
          case 'car_status': {
            const packet = data as CarStatusPacket;
            if (packet.cars && packet.cars[packet.player_car_index]) {
              setCarStatus(packet.cars[packet.player_car_index]);
            }
            break;
          }
          case 'car_damage': {
            const packet = data as CarDamagePacket;
            if (packet.cars && packet.cars[packet.player_car_index]) {
              setCarDamage(packet.cars[packet.player_car_index]);
            }
            break;
          }
        }
      } catch (error) {
        console.error('Error parsing WebSocket message:', error);
      }
    },
    [
      setPlayerCarIndex,
      setSession,
      setTelemetry,
      setLapData,
      setCarStatus,
      setCarDamage,
    ]
  );

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      return;
    }

    setConnectionState('connecting');

    try {
      const ws = new WebSocket(url);

      ws.onopen = () => {
        console.log('WebSocket connected');
        setConnectionState('connected');
        setConnected(true);
        reconnectAttemptsRef.current = 0;
      };

      ws.onmessage = handleMessage;

      ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        setConnectionState('error');
      };

      ws.onclose = () => {
        console.log('WebSocket disconnected');
        setConnectionState('disconnected');
        setConnected(false);

        // Attempt reconnection
        if (reconnectAttemptsRef.current < maxReconnectAttempts) {
          reconnectAttemptsRef.current += 1;
          console.log(
            `Reconnecting... (attempt ${reconnectAttemptsRef.current})`
          );
          reconnectTimeoutRef.current = window.setTimeout(() => {
            connect();
          }, reconnectInterval);
        }
      };

      wsRef.current = ws;
    } catch (error) {
      console.error('Error creating WebSocket:', error);
      setConnectionState('error');
    }
  }, [url, handleMessage, setConnected, reconnectInterval, maxReconnectAttempts]);

  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
    }
    reconnectAttemptsRef.current = maxReconnectAttempts; // Prevent reconnection
    wsRef.current?.close();
    wsRef.current = null;
  }, [maxReconnectAttempts]);

  const send = useCallback((data: unknown) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(data));
    }
  }, []);

  const subscribe = useCallback(
    (channels: string[]) => {
      send({ action: 'subscribe', channels });
    },
    [send]
  );

  const unsubscribe = useCallback(
    (channels: string[]) => {
      send({ action: 'unsubscribe', channels });
    },
    [send]
  );

  // Connect on mount
  useEffect(() => {
    connect();
    return () => {
      disconnect();
    };
  }, [connect, disconnect]);

  return {
    connectionState,
    connect,
    disconnect,
    send,
    subscribe,
    unsubscribe,
  };
}
