"""F1 UDP packet decoder - parses binary data into structured packets."""

import logging
from typing import Dict, Any, List, Optional
from dataclasses import asdict

from .packets import (
    PacketHeader,
    HEADER_SIZE,
    CarTelemetryData,
    LapData,
    CarStatusData,
    SessionData,
    ParticipantData,
    CarDamageData,
    MotionData,
)
from .constants import PacketId

logger = logging.getLogger(__name__)


class PacketDecoder:
    """Decodes F1 UDP packets from binary data."""

    # Size of each car's data in various packets
    CAR_TELEMETRY_SIZE = 60
    LAP_DATA_SIZE = 50
    CAR_STATUS_SIZE = 55
    PARTICIPANT_SIZE = 60
    CAR_DAMAGE_SIZE = 43
    MOTION_SIZE = 60

    def decode(self, data: bytes) -> Optional[Dict[str, Any]]:
        """Decode a UDP packet and return structured data.

        Args:
            data: Raw UDP packet bytes

        Returns:
            Dictionary with packet type and parsed data, or None if invalid
        """
        if len(data) < HEADER_SIZE:
            return None

        try:
            header = PacketHeader.from_bytes(data)
            packet_data = data[HEADER_SIZE:]

            decoder_map = {
                PacketId.MOTION: self._decode_motion,
                PacketId.SESSION: self._decode_session,
                PacketId.LAP_DATA: self._decode_lap_data,
                PacketId.CAR_TELEMETRY: self._decode_car_telemetry,
                PacketId.CAR_STATUS: self._decode_car_status,
                PacketId.PARTICIPANTS: self._decode_participants,
                PacketId.CAR_DAMAGE: self._decode_car_damage,
            }

            try:
                packet_id = PacketId(header.packet_id)
            except ValueError:
                # Packet type not implemented/known yet (e.g. newer game version)
                return {
                    "type": f"packet_{header.packet_id}",
                    "header": asdict(header),
                    "data": None,
                }

            decoder = decoder_map.get(packet_id)
            if decoder is None:
                return {
                    "type": packet_id.name.lower(),
                    "header": asdict(header),
                    "data": None,
                }

            return {
                "type": packet_id.name.lower(),
                "header": asdict(header),
                "data": decoder(packet_data, header),
            }

        except Exception:
            logger.warning(
                f"Failed to decode {len(data)}-byte packet (packet_id="
                f"{data[5] if len(data) > 5 else '?'})", exc_info=True
            )
            return None

    def _decode_motion(
        self, data: bytes, header: PacketHeader
    ) -> Dict[str, Any]:
        """Decode motion packet."""
        cars = []
        for i in range(22):
            offset = i * self.MOTION_SIZE
            if offset + self.MOTION_SIZE > len(data):
                break
            car_data = MotionData.from_bytes(data[offset:])
            cars.append(asdict(car_data))

        return {
            "cars": cars,
            "player_car_index": header.player_car_index,
        }

    def _decode_session(
        self, data: bytes, header: PacketHeader
    ) -> Dict[str, Any]:
        """Decode session packet."""
        session = SessionData.from_bytes(data, header)
        return asdict(session)

    def _decode_lap_data(
        self, data: bytes, header: PacketHeader
    ) -> Dict[str, Any]:
        """Decode lap data packet."""
        cars = []
        for i in range(22):
            offset = i * self.LAP_DATA_SIZE
            if offset + self.LAP_DATA_SIZE > len(data):
                break
            lap = LapData.from_bytes(data[offset:])
            cars.append(asdict(lap))

        return {
            "cars": cars,
            "player_car_index": header.player_car_index,
        }

    def _decode_car_telemetry(
        self, data: bytes, header: PacketHeader
    ) -> Dict[str, Any]:
        """Decode car telemetry packet."""
        cars = []
        for i in range(22):
            offset = i * self.CAR_TELEMETRY_SIZE
            if offset + self.CAR_TELEMETRY_SIZE > len(data):
                break
            telemetry = CarTelemetryData.from_bytes(data[offset:])
            cars.append(asdict(telemetry))

        # MFD panel info at end of packet
        mfd_offset = 22 * self.CAR_TELEMETRY_SIZE
        mfd_panel_index = data[mfd_offset] if len(data) > mfd_offset else 255
        mfd_panel_secondary = data[mfd_offset + 1] if len(data) > mfd_offset + 1 else 255
        suggested_gear = data[mfd_offset + 2] if len(data) > mfd_offset + 2 else 0

        return {
            "cars": cars,
            "player_car_index": header.player_car_index,
            "mfd_panel_index": mfd_panel_index,
            "mfd_panel_secondary": mfd_panel_secondary,
            "suggested_gear": suggested_gear,
        }

    def _decode_car_status(
        self, data: bytes, header: PacketHeader
    ) -> Dict[str, Any]:
        """Decode car status packet."""
        cars = []
        for i in range(22):
            offset = i * self.CAR_STATUS_SIZE
            if offset + self.CAR_STATUS_SIZE > len(data):
                break
            status = CarStatusData.from_bytes(data[offset:])
            cars.append(asdict(status))

        return {
            "cars": cars,
            "player_car_index": header.player_car_index,
        }

    def _decode_participants(
        self, data: bytes, header: PacketHeader
    ) -> Dict[str, Any]:
        """Decode participants packet."""
        num_active = data[0]
        participants = []

        for i in range(22):
            offset = 1 + i * self.PARTICIPANT_SIZE
            if offset + self.PARTICIPANT_SIZE > len(data):
                break
            participant = ParticipantData.from_bytes(data[offset:])
            participants.append(asdict(participant))

        return {
            "num_active_cars": num_active,
            "participants": participants,
        }

    def _decode_car_damage(
        self, data: bytes, header: PacketHeader
    ) -> Dict[str, Any]:
        """Decode car damage packet."""
        cars = []
        for i in range(22):
            offset = i * self.CAR_DAMAGE_SIZE
            if offset + self.CAR_DAMAGE_SIZE > len(data):
                break
            damage = CarDamageData.from_bytes(data[offset:])
            cars.append(asdict(damage))

        return {
            "cars": cars,
            "player_car_index": header.player_car_index,
        }


# Global decoder instance
decoder = PacketDecoder()
