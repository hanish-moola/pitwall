"""Session API endpoints (plan.md sections 22, 24).

All endpoints here read relational tables only -- never Parquet.
"""

import uuid
from typing import List, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ...storage import async_session_factory, SessionRepository, LapRepository

router = APIRouter(prefix="/sessions", tags=["sessions"])


class SessionSummary(BaseModel):
    session_id: uuid.UUID
    track_id: Optional[int]
    track_name: Optional[str]
    session_type: Optional[int]
    game_mode: Optional[int]
    ai_difficulty: Optional[int]
    started_at: Optional[str]
    ended_at: Optional[str]
    is_completed: bool
    total_laps: Optional[int]
    laps_completed: int
    best_lap_time_ms: Optional[int]
    start_position: Optional[int]
    finish_position: Optional[int]
    weather_start: Optional[int]
    track_temperature_start_c: Optional[int]
    air_temperature_start_c: Optional[int]

    class Config:
        from_attributes = True


class SessionListResponse(BaseModel):
    sessions: List[SessionSummary]
    total: int


def _to_summary(s) -> SessionSummary:
    return SessionSummary(
        session_id=s.session_id,
        track_id=s.track_id,
        track_name=s.track_name,
        session_type=s.session_type,
        game_mode=s.game_mode,
        ai_difficulty=s.ai_difficulty,
        started_at=s.started_at.isoformat() if s.started_at else None,
        ended_at=s.ended_at.isoformat() if s.ended_at else None,
        is_completed=s.is_completed,
        total_laps=s.total_laps,
        laps_completed=s.laps_completed,
        best_lap_time_ms=s.best_lap_time_ms,
        start_position=s.start_position,
        finish_position=s.finish_position,
        weather_start=s.weather_start,
        track_temperature_start_c=s.track_temperature_start_c,
        air_temperature_start_c=s.air_temperature_start_c,
    )


@router.get("", response_model=SessionListResponse)
async def list_sessions(limit: int = 20, track_id: Optional[int] = None):
    """List recent sessions, most recent first. Optionally filter by track."""
    async with async_session_factory() as db:
        repo = SessionRepository(db)
        sessions = (
            await repo.get_by_track(track_id, limit=limit)
            if track_id is not None
            else await repo.get_recent(limit=limit)
        )
        return SessionListResponse(
            sessions=[_to_summary(s) for s in sessions],
            total=len(sessions),
        )


@router.get("/{session_id}", response_model=SessionSummary)
async def get_session_by_id(session_id: uuid.UUID):
    """Get a session overview. Hits relational tables only (plan.md section 22)."""
    async with async_session_factory() as db:
        repo = SessionRepository(db)
        session = await repo.get_by_id(session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found")
        return _to_summary(session)


@router.get("/{session_id}/laps")
async def get_session_laps(session_id: uuid.UUID, include_superseded: bool = False):
    """List all laps in a session (plan.md section 37: 'Show every lap in this race')."""
    async with async_session_factory() as db:
        session_repo = SessionRepository(db)
        lap_repo = LapRepository(db)

        session = await session_repo.get_by_id(session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found")

        laps = await lap_repo.get_session_laps(session_id, include_superseded=include_superseded)

        from .laps import _to_lap_overview

        return {"laps": [_to_lap_overview(lap) for lap in laps]}
