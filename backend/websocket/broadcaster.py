"""Telemetry broadcaster - routes decoded packets to WebSocket channels."""

import logging
from typing import Dict, Any

from .manager import manager, Channel

logger = logging.getLogger(__name__)


# Map packet types to WebSocket channels
PACKET_CHANNEL_MAP = {
    "car_telemetry": Channel.TELEMETRY,
    "lap_data": Channel.LAP_DATA,
    "session": Channel.SESSION,
    "car_status": Channel.CAR_STATUS,
    "car_damage": Channel.CAR_DAMAGE,
    "motion": Channel.MOTION,
    "participants": Channel.PARTICIPANTS,
}


class TelemetryBroadcaster:
    """Broadcasts telemetry packets to WebSocket clients."""

    def __init__(self):
        self.last_session_data: Dict[str, Any] = {}
        self.last_participants: Dict[str, Any] = {}

    async def broadcast_packet(self, packet: Dict[str, Any]):
        """Broadcast a decoded packet to subscribed clients.

        Args:
            packet: Decoded packet from UDP receiver
        """
        packet_type = packet.get("type")
        if packet_type is None:
            return

        channel = PACKET_CHANNEL_MAP.get(packet_type)
        if channel is None:
            # Packet type not mapped to a channel
            return

        data = packet.get("data")
        if data is None:
            return

        # Cache session and participant data
        if packet_type == "session":
            self.last_session_data = data
        elif packet_type == "participants":
            self.last_participants = data

        # Add header info
        header = packet.get("header", {})
        data["session_time"] = header.get("session_time", 0)
        data["frame_id"] = header.get("frame_identifier", 0)

        # Broadcast to channel
        await manager.broadcast(channel, data)

    def get_cached_session(self) -> Dict[str, Any]:
        """Get the last cached session data."""
        return self.last_session_data

    def get_cached_participants(self) -> Dict[str, Any]:
        """Get the last cached participants data."""
        return self.last_participants


# Global broadcaster instance
broadcaster = TelemetryBroadcaster()
