"""AI Race Engineer API endpoints."""

import asyncio
from typing import Optional
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from ...ai import race_engineer, context_builder

router = APIRouter(prefix="/ai/engineer", tags=["ai"])


class ChatRequest(BaseModel):
    """Chat request model."""
    message: str


class AdviceResponse(BaseModel):
    """Proactive advice response."""
    advice: Optional[str] = None
    trigger: Optional[str] = None


@router.post("/chat")
async def chat(request: ChatRequest):
    """Chat with the AI race engineer.

    Returns a streaming response for real-time feedback.
    """
    async def generate():
        async for chunk in race_engineer.chat(request.message):
            yield f"data: {chunk}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )


@router.get("/advice", response_model=AdviceResponse)
async def get_advice():
    """Get proactive advice if conditions warrant it.

    This endpoint checks current telemetry conditions and returns
    advice if any triggers are met (e.g., pit window, fuel critical).
    """
    trigger = context_builder.should_trigger_advice()

    if trigger is None:
        return AdviceResponse(advice=None, trigger=None)

    advice = await race_engineer.get_proactive_advice()

    return AdviceResponse(
        advice=advice,
        trigger=trigger,
    )


@router.get("/advice/stream")
async def stream_advice():
    """Stream proactive advice via SSE.

    This endpoint continuously checks for advice triggers and
    streams advice when conditions are met.
    """
    async def generate():
        last_trigger = None
        check_interval = 5  # seconds

        while True:
            trigger = context_builder.should_trigger_advice()

            # Only send advice if trigger changed
            if trigger and trigger != last_trigger:
                advice = await race_engineer.get_proactive_advice()
                if advice:
                    yield f"data: {advice}\n\n"
                last_trigger = trigger
            elif trigger is None:
                last_trigger = None

            await asyncio.sleep(check_interval)

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )


@router.post("/clear")
async def clear_history():
    """Clear conversation history."""
    race_engineer.clear_history()
    return {"status": "ok", "message": "Conversation history cleared"}


@router.get("/context")
async def get_context():
    """Get current telemetry context.

    Useful for debugging and understanding what the AI sees.
    """
    return context_builder.build_context()
