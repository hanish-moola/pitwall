"""AI module for race engineer functionality."""

from .race_engineer import RaceEngineer, race_engineer
from .context_builder import ContextBuilder, TelemetryContext, context_builder
from .prompts import (
    RACE_ENGINEER_SYSTEM_PROMPT,
    PROACTIVE_ADVICE_PROMPT,
    build_context_message,
)

__all__ = [
    "RaceEngineer",
    "race_engineer",
    "ContextBuilder",
    "TelemetryContext",
    "context_builder",
    "RACE_ENGINEER_SYSTEM_PROMPT",
    "PROACTIVE_ADVICE_PROMPT",
    "build_context_message",
]
