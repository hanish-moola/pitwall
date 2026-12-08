# Decisions log

Running log of non-obvious decisions and why they were made. Newest first.

## 2026-12-07 — Fixed session_uid overflow silently dropping all sessions

The game sends `session_uid` as an unsigned 64-bit int; `sessions.game_session_uid` is a
signed Postgres `bigint`. Any uid above `2^63-1` overflowed on insert, and because the
insert ran inside an unawaited `asyncio.create_task`, the failure never surfaced except as
an "asyncio - Task exception was never retrieved" line in the log. Net effect: UDP packets
were received and decoded fine, but no session/lap was ever persisted.

Fixed by reinterpreting the overflow range as a negative signed int64 at parse time
(`backend/udp/packets.py`, `PacketHeader.from_bytes`) — lossless since `session_uid` is only
ever compared/stored, never used arithmetically. Chose to fix at the header-parsing layer
(the one place every packet's `session_uid` passes through) rather than patching the
repository insert, so every caller is covered by one change.

## 2026-12-07 — Renamed app to "Pitwall"

Was "F1 Telemetry" in the UI header, HTML title, and FastAPI app name. No functional change,
just branding — "Pitwall" is the actual name of the project per the user.

## 2026-12-07 — Removed Lap Review tab (temporarily)

Dropped the "Lap Review" nav tab and its route from `frontend/src/App.tsx`. The
`LapReview` component itself was left in place (`frontend/src/components/analysis/`) so it's
a one-line re-add later rather than a rebuild. Reason for removal wasn't specified beyond "for
now" — revisit before considering lap-review a dead feature.

## 2026-12-07 — Tailscale over port-forwarding for remote telemetry

Needed the F1 game on a different network to send UDP telemetry to this backend. Considered
router port-forwarding + DDNS vs. a VPN mesh. Went with Tailscale:

- UDP 20777 is unauthenticated — port-forwarding it to the public internet means anyone
  scanning can inject packets or flood the receiver.
- Tailscale requires both ends to join the same encrypted overlay network, so the port never
  touches the public internet, and it handles NAT traversal automatically (no router config).
- Tradeoff: requires installing/signing into a Tailscale client on *both* machines, which
  isn't possible on a game console directly (would need a PC/router on that network acting
  as a subnet router instead).

Documented setup steps in `README.md` under "Remote machine (over the internet)".
