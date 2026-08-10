"""WebSocket connection manager with channel-based subscriptions."""

import asyncio
import json
import logging
from typing import Dict, Set, Optional
from dataclasses import dataclass, field
from enum import Enum

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class Channel(str, Enum):
    """Available WebSocket channels for telemetry data."""
    TELEMETRY = "telemetry"      # Car telemetry (speed, throttle, brake, etc.)
    LAP_DATA = "lap_data"        # Lap times, positions, sectors
    SESSION = "session"          # Session info (weather, track, etc.)
    CAR_STATUS = "car_status"    # Fuel, tyres, ERS, etc.
    CAR_DAMAGE = "car_damage"    # Damage and wear
    MOTION = "motion"            # Position on track
    PARTICIPANTS = "participants"  # Driver info
    ALL = "all"                  # Subscribe to everything


@dataclass
class Connection:
    """Represents a WebSocket connection with its subscriptions."""
    websocket: WebSocket
    subscriptions: Set[Channel] = field(default_factory=set)
    player_index: Optional[int] = None  # Track specific car (None = player car)


class ConnectionManager:
    """Manages WebSocket connections and channel-based message broadcasting."""

    def __init__(self):
        self.connections: Dict[str, Connection] = {}
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket, client_id: str) -> Connection:
        """Accept a new WebSocket connection.

        Args:
            websocket: The WebSocket connection
            client_id: Unique identifier for this connection

        Returns:
            Connection object for managing this client
        """
        await websocket.accept()

        connection = Connection(websocket=websocket)

        async with self._lock:
            self.connections[client_id] = connection

        logger.info(f"Client {client_id} connected. Total connections: {len(self.connections)}")
        return connection

    async def disconnect(self, client_id: str):
        """Remove a connection.

        Args:
            client_id: ID of the client to disconnect
        """
        async with self._lock:
            if client_id in self.connections:
                del self.connections[client_id]
                logger.info(f"Client {client_id} disconnected. Total connections: {len(self.connections)}")

    async def subscribe(self, client_id: str, channels: Set[Channel]):
        """Subscribe a client to specific channels.

        Args:
            client_id: ID of the client
            channels: Set of channels to subscribe to
        """
        async with self._lock:
            if client_id in self.connections:
                if Channel.ALL in channels:
                    # Subscribe to all channels
                    self.connections[client_id].subscriptions = set(Channel)
                else:
                    self.connections[client_id].subscriptions.update(channels)
                logger.debug(f"Client {client_id} subscribed to: {channels}")

    async def unsubscribe(self, client_id: str, channels: Set[Channel]):
        """Unsubscribe a client from specific channels.

        Args:
            client_id: ID of the client
            channels: Set of channels to unsubscribe from
        """
        async with self._lock:
            if client_id in self.connections:
                self.connections[client_id].subscriptions -= channels
                logger.debug(f"Client {client_id} unsubscribed from: {channels}")

    async def set_player_index(self, client_id: str, player_index: Optional[int]):
        """Set which car index the client wants to track.

        Args:
            client_id: ID of the client
            player_index: Car index to track, or None for player's car
        """
        async with self._lock:
            if client_id in self.connections:
                self.connections[client_id].player_index = player_index

    async def broadcast(self, channel: Channel, data: dict):
        """Broadcast a message to all clients subscribed to a channel.

        Args:
            channel: The channel to broadcast on
            data: Data to send (will be JSON encoded)
        """
        message = json.dumps({
            "channel": channel.value,
            "data": data,
        })

        disconnected = []

        async with self._lock:
            connections = list(self.connections.items())

        for client_id, connection in connections:
            if channel in connection.subscriptions or Channel.ALL in connection.subscriptions:
                try:
                    await connection.websocket.send_text(message)
                except Exception as e:
                    logger.warning(f"Error sending to {client_id}: {e}")
                    disconnected.append(client_id)

        # Clean up disconnected clients
        for client_id in disconnected:
            await self.disconnect(client_id)

    async def send_personal(self, client_id: str, data: dict):
        """Send a message to a specific client.

        Args:
            client_id: ID of the client
            data: Data to send
        """
        async with self._lock:
            if client_id in self.connections:
                try:
                    message = json.dumps(data)
                    await self.connections[client_id].websocket.send_text(message)
                except Exception as e:
                    logger.warning(f"Error sending to {client_id}: {e}")

    def get_connection(self, client_id: str) -> Optional[Connection]:
        """Get connection by client ID."""
        return self.connections.get(client_id)

    @property
    def connection_count(self) -> int:
        """Get the number of active connections."""
        return len(self.connections)


# Global connection manager instance
manager = ConnectionManager()
