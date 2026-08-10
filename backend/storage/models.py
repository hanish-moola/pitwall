"""SQLAlchemy models for F1 telemetry storage.

Grain notes (see plan.md):
- sessions: one row per game session.
- laps: one row per lap attempt (including invalid/aborted attempts and
  flashback re-attempts, distinguished by lap_attempt).
- lap_telemetry_assets: one row per lap pointing at the Parquet object
  holding the raw ~60Hz canonical telemetry for that lap.
- lap_trace: distance-normalized, downsampled telemetry used by the
  frontend for charts/comparisons (one row per lap per distance bin).

Stints, setup revisions, condition intervals, session events, tracks and
corner metrics are intentionally deferred to a later phase.
"""

import uuid
from datetime import datetime
from typing import Optional, List

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    Index,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship, DeclarativeBase, Mapped, mapped_column
from sqlalchemy.sql import func


class Base(DeclarativeBase):
    """Base class for all models."""
    pass


class Session(Base):
    """One row per F1 game session (practice, qualifying, race, time trial, ...)."""

    __tablename__ = "sessions"

    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    game_session_uid: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)

    game_year: Mapped[Optional[int]] = mapped_column(SmallInteger)
    packet_format: Mapped[Optional[int]] = mapped_column(SmallInteger)
    packet_version: Mapped[Optional[int]] = mapped_column(SmallInteger)

    game_mode: Mapped[Optional[int]] = mapped_column(SmallInteger)
    session_type: Mapped[Optional[int]] = mapped_column(SmallInteger)
    formula_type: Mapped[Optional[int]] = mapped_column(SmallInteger)

    track_id: Mapped[Optional[int]] = mapped_column(SmallInteger)
    track_name: Mapped[Optional[str]] = mapped_column(Text)
    track_length_m: Mapped[Optional[int]] = mapped_column(Integer)

    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    total_laps: Mapped[Optional[int]] = mapped_column(SmallInteger)
    laps_completed: Mapped[int] = mapped_column(SmallInteger, default=0)

    start_position: Mapped[Optional[int]] = mapped_column(SmallInteger)
    finish_position: Mapped[Optional[int]] = mapped_column(SmallInteger)

    team_id: Mapped[Optional[int]] = mapped_column(SmallInteger)
    car_number: Mapped[Optional[int]] = mapped_column(SmallInteger)

    ai_difficulty: Mapped[Optional[int]] = mapped_column(SmallInteger)

    weather_start: Mapped[Optional[int]] = mapped_column(SmallInteger)
    track_temperature_start_c: Mapped[Optional[int]] = mapped_column(SmallInteger)
    air_temperature_start_c: Mapped[Optional[int]] = mapped_column(SmallInteger)

    best_lap_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    best_lap_time_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    num_pit_stops: Mapped[int] = mapped_column(SmallInteger, default=0)
    num_safety_cars: Mapped[int] = mapped_column(SmallInteger, default=0)
    num_virtual_safety_cars: Mapped[int] = mapped_column(SmallInteger, default=0)
    num_red_flags: Mapped[int] = mapped_column(SmallInteger, default=0)

    is_completed: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    laps: Mapped[List["Lap"]] = relationship(
        "Lap", back_populates="session", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_sessions_started_at", "started_at"),
        Index("idx_sessions_track", "track_id", "started_at"),
        Index("idx_sessions_mode", "game_mode", "session_type"),
        Index("idx_sessions_best_lap", "best_lap_time_ms"),
    )

    def __repr__(self):
        return f"<Session {self.session_id} - {self.track_name} ({self.session_type})>"


class Lap(Base):
    """One row per lap attempt (grain includes invalid/superseded attempts)."""

    __tablename__ = "laps"

    lap_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sessions.session_id", ondelete="CASCADE"), index=True
    )

    lap_number: Mapped[int] = mapped_column(SmallInteger)
    lap_attempt: Mapped[int] = mapped_column(SmallInteger, default=1)

    started_session_time_s: Mapped[Optional[float]] = mapped_column(Float)
    ended_session_time_s: Mapped[Optional[float]] = mapped_column(Float)

    lap_time_ms: Mapped[Optional[int]] = mapped_column(Integer)

    sector_1_time_ms: Mapped[Optional[int]] = mapped_column(Integer)
    sector_2_time_ms: Mapped[Optional[int]] = mapped_column(Integer)
    sector_3_time_ms: Mapped[Optional[int]] = mapped_column(Integer)

    is_valid: Mapped[bool] = mapped_column(Boolean, default=True)
    invalid_reason: Mapped[Optional[int]] = mapped_column(SmallInteger)

    is_superseded: Mapped[bool] = mapped_column(Boolean, default=False)
    superseded_reason: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)

    position_start: Mapped[Optional[int]] = mapped_column(SmallInteger)
    position_end: Mapped[Optional[int]] = mapped_column(SmallInteger)

    actual_tyre_compound: Mapped[Optional[int]] = mapped_column(SmallInteger)
    visual_tyre_compound: Mapped[Optional[int]] = mapped_column(SmallInteger)
    tyre_age_laps: Mapped[Optional[int]] = mapped_column(SmallInteger)

    fuel_start_kg: Mapped[Optional[float]] = mapped_column(Float)
    fuel_end_kg: Mapped[Optional[float]] = mapped_column(Float)
    fuel_used_kg: Mapped[Optional[float]] = mapped_column(Float)

    weather_mode: Mapped[Optional[int]] = mapped_column(SmallInteger)

    track_temperature_min_c: Mapped[Optional[float]] = mapped_column(Float)
    track_temperature_max_c: Mapped[Optional[float]] = mapped_column(Float)
    track_temperature_avg_c: Mapped[Optional[float]] = mapped_column(Float)

    air_temperature_min_c: Mapped[Optional[float]] = mapped_column(Float)
    air_temperature_max_c: Mapped[Optional[float]] = mapped_column(Float)
    air_temperature_avg_c: Mapped[Optional[float]] = mapped_column(Float)

    max_speed_kph: Mapped[Optional[int]] = mapped_column(SmallInteger)
    average_speed_kph: Mapped[Optional[float]] = mapped_column(Float)

    max_rpm: Mapped[Optional[int]] = mapped_column(Integer)
    average_rpm: Mapped[Optional[float]] = mapped_column(Float)

    full_throttle_pct: Mapped[Optional[float]] = mapped_column(Float)
    braking_pct: Mapped[Optional[float]] = mapped_column(Float)
    coasting_pct: Mapped[Optional[float]] = mapped_column(Float)

    drs_active_pct: Mapped[Optional[float]] = mapped_column(Float)

    ers_start_j: Mapped[Optional[float]] = mapped_column(Float)
    ers_end_j: Mapped[Optional[float]] = mapped_column(Float)
    ers_used_j: Mapped[Optional[float]] = mapped_column(Float)

    max_lateral_g: Mapped[Optional[float]] = mapped_column(Float)
    max_longitudinal_g: Mapped[Optional[float]] = mapped_column(Float)

    avg_tyre_surface_temp_fl: Mapped[Optional[float]] = mapped_column(Float)
    avg_tyre_surface_temp_fr: Mapped[Optional[float]] = mapped_column(Float)
    avg_tyre_surface_temp_rl: Mapped[Optional[float]] = mapped_column(Float)
    avg_tyre_surface_temp_rr: Mapped[Optional[float]] = mapped_column(Float)

    avg_tyre_inner_temp_fl: Mapped[Optional[float]] = mapped_column(Float)
    avg_tyre_inner_temp_fr: Mapped[Optional[float]] = mapped_column(Float)
    avg_tyre_inner_temp_rl: Mapped[Optional[float]] = mapped_column(Float)
    avg_tyre_inner_temp_rr: Mapped[Optional[float]] = mapped_column(Float)

    telemetry_sample_count: Mapped[Optional[int]] = mapped_column(Integer)

    analysis_version: Mapped[int] = mapped_column(SmallInteger, default=1)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    session: Mapped["Session"] = relationship("Session", back_populates="laps")
    telemetry_asset: Mapped[Optional["LapTelemetryAsset"]] = relationship(
        "LapTelemetryAsset", back_populates="lap", uselist=False, cascade="all, delete-orphan"
    )
    trace_points: Mapped[List["LapTracePoint"]] = relationship(
        "LapTracePoint", back_populates="lap", cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint("session_id", "lap_number", "lap_attempt", name="uq_laps_session_lap_attempt"),
        Index("idx_laps_session", "session_id", "lap_number", "lap_attempt"),
        Index("idx_laps_valid", "session_id", "is_valid"),
        Index("idx_laps_time", "session_id", "lap_time_ms"),
    )

    def __repr__(self):
        return f"<Lap {self.lap_number}.{self.lap_attempt} - {self.lap_time_ms}ms>"


class LapTelemetryAsset(Base):
    """Pointer to the Parquet object holding raw ~60Hz telemetry for one lap."""

    __tablename__ = "lap_telemetry_assets"

    lap_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("laps.lap_id", ondelete="CASCADE"), primary_key=True
    )

    storage_uri: Mapped[str] = mapped_column(Text)

    sample_count: Mapped[int] = mapped_column(Integer)
    frequency_hz: Mapped[Optional[float]] = mapped_column(Float)

    min_session_time_s: Mapped[Optional[float]] = mapped_column(Float)
    max_session_time_s: Mapped[Optional[float]] = mapped_column(Float)

    min_lap_distance_m: Mapped[Optional[float]] = mapped_column(Float)
    max_lap_distance_m: Mapped[Optional[float]] = mapped_column(Float)

    parquet_size_bytes: Mapped[Optional[int]] = mapped_column(BigInteger)

    schema_version: Mapped[int] = mapped_column(SmallInteger)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    lap: Mapped["Lap"] = relationship("Lap", back_populates="telemetry_asset")

    def __repr__(self):
        return f"<LapTelemetryAsset {self.lap_id} - {self.storage_uri}>"


class LapTracePoint(Base):
    """One derived, distance-normalized telemetry sample (grain: lap x distance bin)."""

    __tablename__ = "lap_trace"

    lap_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("laps.lap_id", ondelete="CASCADE"), primary_key=True
    )
    distance_m: Mapped[int] = mapped_column(Integer, primary_key=True)

    elapsed_time_ms: Mapped[Optional[int]] = mapped_column(Integer)

    speed_kph: Mapped[Optional[float]] = mapped_column(Float)

    throttle: Mapped[Optional[float]] = mapped_column(Float)
    brake: Mapped[Optional[float]] = mapped_column(Float)
    steering: Mapped[Optional[float]] = mapped_column(Float)

    gear: Mapped[Optional[int]] = mapped_column(SmallInteger)
    rpm: Mapped[Optional[int]] = mapped_column(Integer)

    drs: Mapped[Optional[bool]] = mapped_column(Boolean)

    g_lateral: Mapped[Optional[float]] = mapped_column(Float)
    g_longitudinal: Mapped[Optional[float]] = mapped_column(Float)

    wheel_slip_rear_avg: Mapped[Optional[float]] = mapped_column(Float)

    lap: Mapped["Lap"] = relationship("Lap", back_populates="trace_points")

    __table_args__ = (
        Index("idx_lap_trace_lap_distance", "lap_id", "distance_m"),
    )

    def __repr__(self):
        return f"<LapTracePoint lap={self.lap_id} d={self.distance_m}m>"


class AIConversation(Base):
    """Stores AI race engineer conversations."""

    __tablename__ = "ai_conversations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sessions.session_id", ondelete="SET NULL"), nullable=True
    )

    role: Mapped[str] = mapped_column(String(16))  # 'user' or 'assistant'
    content: Mapped[str] = mapped_column(Text)

    context_snapshot: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):
        return f"<AIConversation {self.role}: {self.content[:50]}...>"
