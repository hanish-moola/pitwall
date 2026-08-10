"""Telemetry ingestion pipeline orchestrator (plan.md sections 26-29).

UDP Receiver -> Packet Decoder (backend/udp) -> [this module: Session
Manager -> Canonical State Builder -> Lap Boundary Detector / Flashback
Detector -> Lap Finalizer] -> Postgres + Parquet.

Replaces the old ad-hoc TelemetryProcessor in backend/main.py. Buffers
player telemetry in memory per active lap and only touches the database
at session-start and lap-boundary events, never per-packet.
"""

import asyncio
import logging
import uuid
from typing import Optional

from backend.config import get_settings
from backend.storage import async_session_factory, SessionRepository
from backend.storage.parquet.object_store import LocalFilesystemTelemetryStore

from .active_lap import ActiveLap
from .canonical_state import CanonicalPlayerState
from .finalizer import finalize_lap
from .flashback_detector import FlashbackDetector

logger = logging.getLogger(__name__)
settings = get_settings()


class TelemetryIngestionPipeline:
    """Consumes decoded UDP packets and drives session/lap persistence."""

    def __init__(self):
        self.object_store = LocalFilesystemTelemetryStore(settings.telemetry_storage_path)

        self.current_session_id: Optional[uuid.UUID] = None
        self.current_game_session_uid: Optional[int] = None
        self.player_car_index: int = 0

        self.canonical_state = CanonicalPlayerState()
        self.flashback_detector = FlashbackDetector()
        self.active_lap: Optional[ActiveLap] = None

        self.session_snapshot: dict = {}
        self.car_status_snapshot: dict = {}

        # Serializes lap-boundary finalization so overlapping packets can't
        # race on the same active_lap buffer.
        self._finalize_lock = asyncio.Lock()

        # Stats surfaced on GET /
        self.packets_received: int = 0
        self.laps_finalized: int = 0
        self.flashbacks_detected: int = 0
        self.last_packet_time: float = 0.0

    async def process_packet(self, packet: dict):
        """Process a decoded telemetry packet."""
        self.packets_received += 1
        self.last_packet_time = asyncio.get_event_loop().time()

        packet_type = packet.get("type")
        data = packet.get("data")
        header = packet.get("header", {})

        if data is None:
            return

        self.player_car_index = header.get("player_car_index", 0)

        if packet_type == "session":
            await self._handle_session(data, header)
        elif packet_type == "lap_data":
            await self._handle_lap_data(data, header)
        elif packet_type == "car_status":
            self._handle_car_status(data)
        elif packet_type == "car_telemetry":
            await self._handle_car_telemetry(data, header)
        elif packet_type == "motion":
            self._handle_motion(data)

    def _player(self, data: dict) -> Optional[dict]:
        cars = data.get("cars")
        if not cars or self.player_car_index >= len(cars):
            return None
        return cars[self.player_car_index]

    async def _handle_session(self, data: dict, header: dict):
        """Handle session packet: create the session row on first sight of a new UID."""
        session_uid = header.get("session_uid", 0)
        self.session_snapshot = data

        if session_uid != self.current_game_session_uid:
            # Finalize any trailing lap from a previous session before switching.
            if self.active_lap is not None:
                await self._finalize_active_lap(superseded=True, reason="session_ended")

            self.current_game_session_uid = session_uid
            self.canonical_state = CanonicalPlayerState()
            self.flashback_detector.reset()
            self.active_lap = None

            async with async_session_factory() as db:
                repo = SessionRepository(db)
                session = await repo.get_or_create(
                    session_uid,
                    {
                        **data,
                        "game_year": header.get("game_year"),
                        "packet_format": header.get("packet_format"),
                        "packet_version": header.get("packet_version"),
                    },
                )
                self.current_session_id = session.session_id
                await db.commit()

            logger.info(f"New session started: {self.current_session_id}")

    async def _handle_lap_data(self, data: dict, header: dict):
        """Handle lap data packet: drives lap-boundary detection."""
        player = self._player(data)
        if player is None or self.current_session_id is None:
            return

        self.canonical_state.lap_data = player
        current_lap_num = player.get("current_lap_num", 0)

        if current_lap_num <= 0:
            return

        if self.active_lap is None:
            self._start_active_lap(current_lap_num, attempt=1)
            return

        if current_lap_num != self.active_lap.lap_number:
            # Lap boundary crossed: `player` (the packet that carries the new
            # lap number) also carries last_lap_time_ms/sector times for the
            # lap that just completed.
            await self._finalize_active_lap(lap_data_snapshot=player)
            self._start_active_lap(current_lap_num, attempt=1)

    def _handle_car_status(self, data: dict):
        player = self._player(data)
        if player is not None:
            self.canonical_state.status = player
            self.car_status_snapshot = player

    def _handle_motion(self, data: dict):
        player = self._player(data)
        if player is not None:
            self.canonical_state.motion = player

    async def _handle_car_telemetry(self, data: dict, header: dict):
        """Handle car telemetry packet: builds one canonical sample (~60Hz)."""
        player = self._player(data)
        if player is not None:
            self.canonical_state.telemetry = player

        frame_id = header.get("frame_identifier", 0)
        overall_frame_id = header.get("overall_frame_identifier", 0)
        is_flashback = self.flashback_detector.check(frame_id, overall_frame_id)

        if is_flashback and self.active_lap is not None and self.active_lap.samples:
            self.flashbacks_detected += 1
            lap_number = self.active_lap.lap_number
            next_attempt = self.active_lap.lap_attempt + 1
            await self._finalize_active_lap(superseded=True, reason="flashback")
            self._start_active_lap(lap_number, attempt=next_attempt)

        if self.active_lap is None:
            return

        sample = self.canonical_state.build_sample(
            lap_id=str(self.active_lap.lap_id),
            sample_seq=self.active_lap.next_sample_seq,
            header=header,
        )
        if sample is not None:
            self.active_lap.append(sample)

    def _start_active_lap(self, lap_number: int, attempt: int):
        self.active_lap = ActiveLap(
            lap_id=uuid.uuid4(),
            session_id=self.current_session_id,
            lap_number=lap_number,
            lap_attempt=attempt,
            started_session_time_s=(
                self.canonical_state.telemetry or {}
            ).get("session_time", 0.0),
        )

    async def _finalize_active_lap(
        self,
        lap_data_snapshot: Optional[dict] = None,
        superseded: bool = False,
        reason: Optional[str] = None,
    ):
        if self.active_lap is None:
            return

        async with self._finalize_lock:
            active_lap, self.active_lap = self.active_lap, None
            try:
                lap = await finalize_lap(
                    active_lap,
                    object_store=self.object_store,
                    async_session_factory=async_session_factory,
                    lap_data_snapshot=lap_data_snapshot or self.canonical_state.lap_data or {},
                    car_status_snapshot=self.car_status_snapshot,
                    session_snapshot=self.session_snapshot,
                    trace_resolution_m=settings.lap_trace_resolution_m,
                    schema_version=settings.telemetry_schema_version,
                    superseded=superseded,
                    superseded_reason=reason,
                )
                if lap is not None:
                    self.laps_finalized += 1
            except Exception:
                logger.error("Lap finalization failed", exc_info=True)
