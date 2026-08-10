"""Asyncio UDP receiver for F1 telemetry data."""

import asyncio
import logging
from typing import Callable, Awaitable, Optional

from .decoder import decoder

logger = logging.getLogger(__name__)


class F1UDPProtocol(asyncio.DatagramProtocol):
    """UDP protocol handler for F1 telemetry packets."""

    def __init__(self, on_packet: Callable[[dict], Awaitable[None]]):
        """Initialize protocol with packet callback.

        Args:
            on_packet: Async callback function to handle decoded packets
        """
        self.on_packet = on_packet
        self.transport: Optional[asyncio.DatagramTransport] = None
        self._loop = asyncio.get_event_loop()
        self.raw_packets_received = 0
        self.decode_failures = 0

    def connection_made(self, transport: asyncio.DatagramTransport):
        """Called when connection is established."""
        self.transport = transport
        logger.info("UDP receiver ready")

    def datagram_received(self, data: bytes, addr: tuple):
        """Called when a UDP packet is received.

        Args:
            data: Raw packet bytes
            addr: Source address (ip, port)
        """
        self.raw_packets_received += 1
        if self.raw_packets_received == 1:
            logger.info(f"First raw UDP datagram received from {addr}, {len(data)} bytes")
        elif self.raw_packets_received % 500 == 0:
            logger.info(f"Raw UDP datagrams received so far: {self.raw_packets_received} (from {addr})")

        try:
            packet = decoder.decode(data)
        except Exception:
            packet = None
            logger.exception(f"Decoder raised on {len(data)}-byte packet from {addr}")

        if packet is not None:
            # Schedule the async callback
            asyncio.create_task(self.on_packet(packet))
        else:
            self.decode_failures += 1
            if self.decode_failures <= 5 or self.decode_failures % 500 == 0:
                logger.warning(
                    f"Decoder returned None for {len(data)}-byte packet from {addr} "
                    f"(first bytes: {data[:24].hex()})"
                )

    def error_received(self, exc: Exception):
        """Called when an error occurs."""
        logger.error(f"UDP error: {exc}")

    def connection_lost(self, exc: Optional[Exception]):
        """Called when connection is lost."""
        if exc:
            logger.error(f"UDP connection lost: {exc}")
        else:
            logger.info("UDP connection closed")


class UDPReceiver:
    """F1 UDP telemetry receiver using asyncio."""

    def __init__(
        self,
        host: str = "0.0.0.0",
        port: int = 20777,
        on_packet: Optional[Callable[[dict], Awaitable[None]]] = None,
    ):
        """Initialize the UDP receiver.

        Args:
            host: Host address to bind to
            port: UDP port to listen on
            on_packet: Async callback for received packets
        """
        self.host = host
        self.port = port
        self.on_packet = on_packet or self._default_handler
        self.transport: Optional[asyncio.DatagramTransport] = None
        self.protocol: Optional[F1UDPProtocol] = None
        self._running = False

    async def _default_handler(self, packet: dict):
        """Default packet handler - just logs packet type."""
        logger.debug(f"Received packet: {packet.get('type')}")

    async def start(self):
        """Start the UDP receiver."""
        if self._running:
            logger.warning("UDP receiver already running")
            return

        logger.info(f"Starting UDP receiver on {self.host}:{self.port}")

        loop = asyncio.get_event_loop()

        self.transport, self.protocol = await loop.create_datagram_endpoint(
            lambda: F1UDPProtocol(self.on_packet),
            local_addr=(self.host, self.port),
        )

        self._running = True
        logger.info(f"UDP receiver listening on {self.host}:{self.port}")

    async def stop(self):
        """Stop the UDP receiver."""
        if not self._running:
            return

        logger.info("Stopping UDP receiver")

        if self.transport:
            self.transport.close()
            self.transport = None

        self._running = False
        logger.info("UDP receiver stopped")

    @property
    def is_running(self) -> bool:
        """Check if receiver is running."""
        return self._running

    @property
    def raw_packets_received(self) -> int:
        """Number of raw UDP datagrams received, regardless of decode success."""
        return self.protocol.raw_packets_received if self.protocol else 0

    @property
    def decode_failures(self) -> int:
        """Number of raw UDP datagrams that failed to decode."""
        return self.protocol.decode_failures if self.protocol else 0
