"""Repository pattern for database operations against the new schema."""

import logging
import uuid
from typing import List, Optional
from datetime import datetime, timezone

from sqlalchemy import select, desc, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .models import Session, Lap, LapTelemetryAsset, LapTracePoint, AIConversation
from ..udp.constants import TRACKS

logger = logging.getLogger(__name__)


class SessionRepository:
    """Repository for Session operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_or_create(self, game_session_uid: int, session_data: dict) -> Session:
        """Get existing session or create new one.

        Args:
            game_session_uid: Unique session identifier from the game.
            session_data: Session packet data.

        Returns:
            Session object.
        """
        result = await self.db.execute(
            select(Session).where(Session.game_session_uid == game_session_uid)
        )
        session = result.scalar_one_or_none()

        if session is None:
            track_id = session_data.get("track_id", -1)
            session = Session(
                game_session_uid=game_session_uid,
                game_year=session_data.get("game_year"),
                packet_format=session_data.get("packet_format"),
                packet_version=session_data.get("packet_version"),
                session_type=session_data.get("session_type", 0),
                formula_type=session_data.get("formula"),
                track_id=track_id,
                track_name=TRACKS.get(track_id, "Unknown"),
                track_length_m=session_data.get("track_length"),
                total_laps=session_data.get("total_laps", 0),
                ai_difficulty=session_data.get("ai_difficulty"),
                weather_start=session_data.get("weather", 0),
                track_temperature_start_c=session_data.get("track_temperature", 25),
                air_temperature_start_c=session_data.get("air_temperature", 25),
                started_at=datetime.now(timezone.utc),
            )
            self.db.add(session)
            await self.db.flush()
            logger.info(f"Created new session: {session}")

        return session

    async def get_by_id(self, session_id: uuid.UUID) -> Optional[Session]:
        """Get session by ID."""
        result = await self.db.execute(
            select(Session).where(Session.session_id == session_id)
        )
        return result.scalar_one_or_none()

    async def get_recent(self, limit: int = 20) -> List[Session]:
        """Get recent sessions, most recent first. Relational-only, no telemetry reads."""
        result = await self.db.execute(
            select(Session)
            .order_by(desc(Session.started_at))
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_track(self, track_id: int, limit: int = 50) -> List[Session]:
        """Get sessions for a given track, most recent first."""
        result = await self.db.execute(
            select(Session)
            .where(Session.track_id == track_id)
            .order_by(desc(Session.started_at))
            .limit(limit)
        )
        return list(result.scalars().all())

    async def end_session(self, session_id: uuid.UUID):
        """Mark session as ended."""
        session = await self.get_by_id(session_id)
        if session:
            session.ended_at = datetime.now(timezone.utc)
            session.is_completed = True
            await self.db.flush()

    async def update_best_lap(self, session_id: uuid.UUID, lap_id: uuid.UUID, lap_time_ms: int):
        """Update the session's best lap pointer if this lap is faster."""
        session = await self.get_by_id(session_id)
        if session and (session.best_lap_time_ms is None or lap_time_ms < session.best_lap_time_ms):
            session.best_lap_id = lap_id
            session.best_lap_time_ms = lap_time_ms
            await self.db.flush()

    async def increment_laps_completed(self, session_id: uuid.UUID):
        session = await self.get_by_id(session_id)
        if session:
            session.laps_completed = (session.laps_completed or 0) + 1
            await self.db.flush()


class LapRepository:
    """Repository for Lap operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        session_id: uuid.UUID,
        lap_number: int,
        lap_attempt: int,
        fields: dict,
        lap_id: Optional[uuid.UUID] = None,
    ) -> Lap:
        """Create a new lap row.

        Args:
            session_id: Owning session ID.
            lap_number: Nominal lap number (may repeat across attempts).
            lap_attempt: Attempt counter for this lap number (flashback handling).
            fields: Additional Lap column values (lap_time_ms, sectors, summary
                metrics, tyre/weather/fuel info, etc).
            lap_id: Explicit lap_id to use (so it can match the Parquet asset
                written before the DB transaction opens, per plan.md section 29).
                Defaults to a fresh UUIDv7 if omitted.

        Returns:
            Created Lap object.
        """
        lap = Lap(
            session_id=session_id,
            lap_number=lap_number,
            lap_attempt=lap_attempt,
            **({"lap_id": lap_id} if lap_id is not None else {}),
            **fields,
        )
        self.db.add(lap)
        await self.db.flush()
        logger.info(f"Created lap: {lap}")
        return lap

    async def mark_superseded(self, lap_id: uuid.UUID, reason: str = "flashback"):
        """Mark a lap attempt as superseded (e.g. by a flashback) without deleting it."""
        lap = await self.get_by_id(lap_id)
        if lap:
            lap.is_superseded = True
            lap.superseded_reason = reason
            await self.db.flush()

    async def get_by_id(self, lap_id: uuid.UUID) -> Optional[Lap]:
        """Get lap by ID."""
        result = await self.db.execute(
            select(Lap).where(Lap.lap_id == lap_id)
        )
        return result.scalar_one_or_none()

    async def get_session_laps(
        self, session_id: uuid.UUID, include_superseded: bool = False
    ) -> List[Lap]:
        """Get all laps for a session, ordered by lap number/attempt."""
        query = select(Lap).where(Lap.session_id == session_id)
        if not include_superseded:
            query = query.where(Lap.is_superseded == False)  # noqa: E712
        query = query.order_by(Lap.lap_number, Lap.lap_attempt)

        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_best_lap(self, session_id: uuid.UUID, valid_only: bool = True) -> Optional[Lap]:
        """Get best (fastest) lap for a session."""
        query = select(Lap).where(
            and_(
                Lap.session_id == session_id,
                Lap.lap_time_ms.isnot(None),
                Lap.lap_time_ms > 0,
                Lap.is_superseded == False,  # noqa: E712
            )
        )
        if valid_only:
            query = query.where(Lap.is_valid == True)  # noqa: E712

        query = query.order_by(Lap.lap_time_ms).limit(1)

        result = await self.db.execute(query)
        return result.scalar_one_or_none()

    async def get_latest_attempt(self, session_id: uuid.UUID, lap_number: int) -> Optional[Lap]:
        """Get the most recent attempt for a given nominal lap number."""
        result = await self.db.execute(
            select(Lap)
            .where(Lap.session_id == session_id, Lap.lap_number == lap_number)
            .order_by(desc(Lap.lap_attempt))
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def get_lap_with_asset(self, lap_id: uuid.UUID) -> Optional[Lap]:
        """Get lap with its telemetry asset pointer eagerly loaded."""
        result = await self.db.execute(
            select(Lap)
            .where(Lap.lap_id == lap_id)
            .options(selectinload(Lap.telemetry_asset))
        )
        return result.scalar_one_or_none()


class LapTelemetryAssetRepository:
    """Repository for LapTelemetryAsset (Parquet pointer) operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, lap_id: uuid.UUID, fields: dict) -> LapTelemetryAsset:
        asset = LapTelemetryAsset(lap_id=lap_id, **fields)
        self.db.add(asset)
        await self.db.flush()
        return asset

    async def get_by_lap_id(self, lap_id: uuid.UUID) -> Optional[LapTelemetryAsset]:
        result = await self.db.execute(
            select(LapTelemetryAsset).where(LapTelemetryAsset.lap_id == lap_id)
        )
        return result.scalar_one_or_none()


class LapTraceRepository:
    """Repository for LapTracePoint (distance-normalized trace) operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def add_points_bulk(self, lap_id: uuid.UUID, points: List[dict]):
        """Insert distance-normalized trace rows for a lap.

        Args:
            lap_id: Owning lap ID.
            points: List of trace row dicts (as produced by
                backend.telemetry.trace_builder.build_lap_trace).
        """
        for point in points:
            self.db.add(LapTracePoint(lap_id=lap_id, **point))
        await self.db.flush()

    async def get_lap_trace(self, lap_id: uuid.UUID) -> List[LapTracePoint]:
        """Get the full distance-normalized trace for a lap, ordered by distance."""
        result = await self.db.execute(
            select(LapTracePoint)
            .where(LapTracePoint.lap_id == lap_id)
            .order_by(LapTracePoint.distance_m)
        )
        return list(result.scalars().all())


class AIConversationRepository:
    """Repository for AI conversation history."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def add_message(
        self,
        role: str,
        content: str,
        session_id: Optional[uuid.UUID] = None,
        context: Optional[dict] = None,
    ) -> AIConversation:
        """Add a conversation message.

        Args:
            role: 'user' or 'assistant'.
            content: Message content.
            session_id: Optional session ID.
            context: Optional context snapshot.

        Returns:
            Created AIConversation.
        """
        message = AIConversation(
            session_id=session_id,
            role=role,
            content=content,
            context_snapshot=context,
        )
        self.db.add(message)
        await self.db.flush()
        return message

    async def get_recent(
        self,
        session_id: Optional[uuid.UUID] = None,
        limit: int = 20
    ) -> List[AIConversation]:
        """Get recent conversation messages.

        Args:
            session_id: Optional - filter by session.
            limit: Maximum messages to return.

        Returns:
            List of messages (oldest first).
        """
        query = select(AIConversation)

        if session_id:
            query = query.where(AIConversation.session_id == session_id)

        query = query.order_by(desc(AIConversation.created_at)).limit(limit)

        result = await self.db.execute(query)
        messages = list(result.scalars().all())

        return list(reversed(messages))
