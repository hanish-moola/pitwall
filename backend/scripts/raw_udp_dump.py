"""Standalone raw UDP listener for debugging telemetry connectivity.

Binds the same host/port as the real receiver and prints every datagram's
source address, size, and first bytes as it arrives -- no decoder, DB, or
WebSocket in the way. Useful for confirming packets are actually reaching
this machine (e.g. over Tailscale) before worrying about whether the
decoder understands them.

Stop the real backend first -- only one process can bind the port at a time.

Run with:
    poetry run python -m backend.scripts.raw_udp_dump
"""

import socket
import time

from backend.config import get_settings

settings = get_settings()


def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((settings.udp_host, settings.udp_port))
    print(f"Listening for raw UDP on {settings.udp_host}:{settings.udp_port} ... (Ctrl+C to stop)")

    count = 0
    while True:
        data, addr = sock.recvfrom(65536)
        count += 1
        ts = time.strftime("%H:%M:%S")
        print(f"[{ts}] #{count} from {addr[0]}:{addr[1]} - {len(data)} bytes - {data[:16].hex()}")


if __name__ == "__main__":
    main()
