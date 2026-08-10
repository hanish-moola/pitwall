"""F1 Telemetry Application - FastAPI Entry Point."""

import asyncio
import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .udp import UDPReceiver
from .websocket import manager, broadcaster, Channel
from .storage import init_db, close_db
from .ai import context_builder
from .ingestion import TelemetryIngestionPipeline
from .api.routes import sessions, laps, ai

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

settings = get_settings()


# Global instances
pipeline = TelemetryIngestionPipeline()
udp_receiver: UDPReceiver | None = None


async def process_packet(packet: dict):
    """Route a decoded packet through the ingestion pipeline, the AI
    context builder, and out to WebSocket subscribers.
    """
    await pipeline.process_packet(packet)

    packet_type = packet.get("type")
    data = packet.get("data")
    header = packet.get("header", {})
    player_car_index = header.get("player_car_index", 0)

    if data is not None:
        if packet_type == "session":
            context_builder.update_session(data)
        elif packet_type == "lap_data":
            context_builder.update_lap_data(data, player_car_index)
        elif packet_type == "car_status":
            context_builder.update_car_status(data, player_car_index)
        elif packet_type == "car_telemetry":
            context_builder.update_car_telemetry(data, player_car_index)
        elif packet_type == "car_damage":
            context_builder.update_car_damage(data, player_car_index)

    await broadcaster.broadcast_packet(packet)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    global udp_receiver

    # Startup
    logger.info("Starting F1 Telemetry Application...")

    await init_db()

    udp_receiver = UDPReceiver(
        host=settings.udp_host,
        port=settings.udp_port,
        on_packet=process_packet,
    )
    await udp_receiver.start()

    logger.info("F1 Telemetry Application started")

    yield

    # Shutdown
    logger.info("Shutting down F1 Telemetry Application...")

    if udp_receiver:
        await udp_receiver.stop()

    await close_db()

    logger.info("F1 Telemetry Application stopped")


# Create FastAPI app
app = FastAPI(
    title="F1 Telemetry API",
    description="Real-time F1 telemetry analysis with AI race engineer",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(sessions.router, prefix="/api")
app.include_router(laps.router, prefix="/api")
app.include_router(ai.router, prefix="/api")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "F1 Telemetry API",
        "version": "1.0.0",
        "status": "running",
        "udp_listening": udp_receiver.is_running if udp_receiver else False,
        "websocket_connections": manager.connection_count,
        "raw_udp_packets_received": udp_receiver.raw_packets_received if udp_receiver else 0,
        "decode_failures": udp_receiver.decode_failures if udp_receiver else 0,
        "packets_received": pipeline.packets_received,
        "current_session_id": (
            str(pipeline.current_session_id) if pipeline.current_session_id else None
        ),
        "laps_finalized": pipeline.laps_finalized,
        "flashbacks_detected": pipeline.flashbacks_detected,
        "seconds_since_last_packet": (
            round(asyncio.get_event_loop().time() - pipeline.last_packet_time, 1)
            if pipeline.packets_received > 0 else None
        ),
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.websocket("/ws/telemetry")
async def websocket_telemetry(websocket: WebSocket):
    """WebSocket endpoint for real-time telemetry streaming."""
    client_id = str(uuid.uuid4())

    connection = await manager.connect(websocket, client_id)

    # Default subscriptions
    default_channels = {
        Channel.TELEMETRY,
        Channel.LAP_DATA,
        Channel.SESSION,
        Channel.CAR_STATUS,
        Channel.CAR_DAMAGE,
    }
    await manager.subscribe(client_id, default_channels)

    try:
        while True:
            # Handle incoming messages (subscription changes, etc.)
            data = await websocket.receive_json()

            action = data.get("action")

            if action == "subscribe":
                channels = {Channel(c) for c in data.get("channels", [])}
                await manager.subscribe(client_id, channels)
                await manager.send_personal(client_id, {
                    "type": "subscribed",
                    "channels": [c.value for c in connection.subscriptions]
                })

            elif action == "unsubscribe":
                channels = {Channel(c) for c in data.get("channels", [])}
                await manager.unsubscribe(client_id, channels)
                await manager.send_personal(client_id, {
                    "type": "unsubscribed",
                    "channels": [c.value for c in connection.subscriptions]
                })

            elif action == "ping":
                await manager.send_personal(client_id, {"type": "pong"})

    except WebSocketDisconnect:
        await manager.disconnect(client_id)
    except Exception as e:
        logger.error(f"WebSocket error for {client_id}: {e}")
        await manager.disconnect(client_id)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host=settings.server_host,
        port=settings.server_port,
        reload=True,
    )
