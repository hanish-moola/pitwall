"""AI Race Engineer powered by Claude."""

import logging
from typing import AsyncGenerator, List, Dict, Any, Optional

from anthropic import AsyncAnthropic

from ..config import get_settings
from .prompts import (
    RACE_ENGINEER_SYSTEM_PROMPT,
    PROACTIVE_ADVICE_PROMPT,
    build_context_message,
)
from .context_builder import context_builder

logger = logging.getLogger(__name__)

settings = get_settings()


class RaceEngineer:
    """AI Race Engineer using Claude for strategic advice."""

    def __init__(self):
        self._client: Optional[AsyncAnthropic] = None
        self._conversation_history: List[Dict[str, str]] = []
        self._max_history = 20  # Keep last N messages for context

    @property
    def client(self) -> AsyncAnthropic:
        """Get or create Anthropic client."""
        if self._client is None:
            if not settings.anthropic_api_key:
                raise ValueError("ANTHROPIC_API_KEY not configured")
            self._client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        return self._client

    def clear_history(self):
        """Clear conversation history."""
        self._conversation_history = []

    async def chat(
        self,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> AsyncGenerator[str, None]:
        """Chat with the race engineer (streaming response).

        Args:
            message: User message
            context: Optional telemetry context (uses global if not provided)

        Yields:
            Response text chunks
        """
        # Build context if not provided
        if context is None:
            context = context_builder.build_context()

        context_msg = build_context_message(context)

        # Add user message to history
        self._conversation_history.append({
            "role": "user",
            "content": f"[Current telemetry]\n{context_msg}\n\n[Driver message]\n{message}"
        })

        # Trim history if too long
        if len(self._conversation_history) > self._max_history:
            self._conversation_history = self._conversation_history[-self._max_history:]

        try:
            # Stream response from Claude
            async with self.client.messages.stream(
                model=settings.claude_model,
                max_tokens=500,
                system=RACE_ENGINEER_SYSTEM_PROMPT,
                messages=self._conversation_history,
            ) as stream:
                full_response = ""
                async for text in stream.text_stream:
                    full_response += text
                    yield text

                # Add assistant response to history
                self._conversation_history.append({
                    "role": "assistant",
                    "content": full_response
                })

        except Exception as e:
            logger.error(f"Error in race engineer chat: {e}")
            error_msg = "Radio check - experiencing technical difficulties. Stand by."
            self._conversation_history.append({
                "role": "assistant",
                "content": error_msg
            })
            yield error_msg

    async def get_proactive_advice(
        self,
        context: Optional[Dict[str, Any]] = None
    ) -> Optional[str]:
        """Get proactive advice if conditions warrant it.

        Args:
            context: Optional telemetry context

        Returns:
            Advice string or None if no advice needed
        """
        # Build context if not provided
        if context is None:
            context = context_builder.build_context()

        # Check if we should trigger advice
        trigger = context_builder.should_trigger_advice()
        if trigger is None:
            return None

        context_msg = build_context_message(context)

        try:
            response = await self.client.messages.create(
                model=settings.claude_model,
                max_tokens=150,
                system=PROACTIVE_ADVICE_PROMPT,
                messages=[{
                    "role": "user",
                    "content": f"Trigger: {trigger}\n\n{context_msg}"
                }]
            )

            advice = response.content[0].text.strip()

            # Check if AI determined no advice needed
            if advice == "NO_ADVICE":
                return None

            return advice

        except Exception as e:
            logger.error(f"Error getting proactive advice: {e}")
            return None

    async def analyze_stint(
        self,
        lap_data: List[Dict[str, Any]],
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Analyze a stint of laps.

        Args:
            lap_data: List of lap data dictionaries
            context: Current telemetry context

        Returns:
            Analysis text
        """
        if context is None:
            context = context_builder.build_context()

        # Format lap data for analysis
        lap_summary = "\n".join([
            f"Lap {lap.get('lap_number', '?')}: {self._format_time(lap.get('lap_time_ms', 0))} "
            f"(S1: {self._format_time(lap.get('sector1_time_ms', 0))}, "
            f"S2: {self._format_time(lap.get('sector2_time_ms', 0))}, "
            f"S3: {self._format_time(lap.get('sector3_time_ms', 0))})"
            for lap in lap_data
        ])

        context_msg = build_context_message(context)

        try:
            response = await self.client.messages.create(
                model=settings.claude_model,
                max_tokens=300,
                system=RACE_ENGINEER_SYSTEM_PROMPT,
                messages=[{
                    "role": "user",
                    "content": (
                        f"Analyze this stint and provide feedback:\n\n"
                        f"{lap_summary}\n\n"
                        f"Current context:\n{context_msg}"
                    )
                }]
            )

            return response.content[0].text

        except Exception as e:
            logger.error(f"Error analyzing stint: {e}")
            return "Unable to analyze stint data at this time."

    def _format_time(self, ms: int) -> str:
        """Format milliseconds to lap time string."""
        if not ms or ms <= 0:
            return "--:--.---"
        minutes = ms // 60000
        seconds = (ms % 60000) / 1000
        return f"{minutes}:{seconds:06.3f}"


# Global race engineer instance
race_engineer = RaceEngineer()
