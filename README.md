# Pitwall

I built this because I want to actually get better at F1 26. Not just put in laps, but understand
my racecraft, my pace, where I'm losing time on braking or throttle or just bad lines through a
corner. The in-game telemetry overlay doesn't really cut it, so this is a self-hosted dashboard
that grabs everything the game already broadcasts over UDP and turns it into something I can learn
from: full lap history, lap-vs-lap comparisons, and eventually an AI coach that tells me what to
actually work on.

It's a hobby project. I'm open sourcing it so other sim racers can build on it, tweak it for their
own setup, or just grab the parts that are useful to them. If you also want a dashboard built
around the telemetry you actually care about instead of whatever the game gives you by default,
PRs and ideas are welcome.

![Pitwall live dashboard](docs/screenshots/dashboard-night.png)
![Pitwall live dashboard, paper ground](docs/screenshots/dashboard-paper.png)

Point the game's UDP telemetry stream at your machine and get:

- A live dashboard (speed, throttle/brake, tyres, ERS, gear/RPM, track position, weather) over
  WebSocket
- Persistent session/lap history in Postgres, with full ~60Hz telemetry archived to Parquet per lap
- Distance-normalized lap traces and lap-vs-lap comparison (delta, sector splits) that work
  correctly even when two laps take different amounts of time
- Automatic handling of flashbacks/rewinds so replayed laps don't corrupt your data
- An optional AI "race engineer" (via the Claude API) that can answer questions about your
  current run

> This is an unofficial, fan-built project. It is not affiliated with, endorsed by, or connected
> to EA, Codemasters, Formula 1, or the FIA. "F1" and related marks belong to their respective
> owners. It only reads the UDP telemetry packets the game already broadcasts on your local
> network.

## How it works

```
F1 game (UDP telemetry) ──▶ backend UDP receiver ──▶ ingestion pipeline ──▶ Postgres (sessions,
                                                                              laps, lap traces)
                                                                        └──▶ Parquet files
                                                                              (raw ~60Hz samples)
                             │
                             └──▶ WebSocket ──▶ React dashboard (live view)
```

Fast, "give me my last 20 sessions" style queries are served entirely from Postgres. Full-resolution
telemetry for a single lap (e.g. for a detailed trace or two-lap comparison) is read from its
Parquet file with column projection, so you're never scanning millions of rows to render a chart.
See [`plan.md`](plan.md) for the full data model design and rationale.

## Prerequisites

- Python 3.11+
- [Poetry](https://python-poetry.org/) 2.x
- Node.js 18+
- Docker (for the local Postgres instance), or point `DATABASE_URL` at your own Postgres
- The F1 game running on the same network, with **Settings → Telemetry Settings → UDP Telemetry**
  turned on
- (Optional) An [Anthropic API key](https://console.anthropic.com/) if you want the AI race
  engineer feature

## Quick start

```bash
make setup        # installs Python deps (via Poetry) + npm deps, starts Postgres, runs migrations
cp .env.example .env   # if `make setup` didn't already create it for you
# (optional) edit .env and add ANTHROPIC_API_KEY

make run-dev       # starts Postgres (if not already up), backend on :8001, frontend on :3000
```

Then open **http://localhost:3000**.

`make help` lists every available command (`db-up`, `db-migrate`, `reset-db`, `test`, `clean`, ...).

### Demo data

No F1 game handy, or just want something on the dashboard right away? Seed a realistic 18-lap
demo race session (pit stop, an invalid lap, a mid-lap flashback, the works) by feeding synthetic
telemetry through the real ingestion pipeline, so it lands in Postgres + Parquet exactly like a
real session would:

```bash
make seed-demo
```

Safe to re-run, each run adds a new demo session rather than touching existing data.

Want to see the *live* dashboard (the screenshot above) instead, without the game running? Stream a
synthetic lap over real UDP packets — same wire format the game uses, so it exercises the whole
pipeline (UDP receiver → decoder → WebSocket → dashboard):

```bash
poetry run python -m backend.scripts.demo_udp_sender
```

Leave it running and open the dashboard; it loops a lap at Sakhir with braking zones, DRS, tyre
temp/wear drift, fuel burn, and ERS deploy.

### Manual setup (without `make`)

```bash
# 1. Database
docker compose up -d postgres

# 2. Backend
poetry install
cp .env.example .env
poetry run alembic upgrade head
poetry run uvicorn backend.main:app --host 0.0.0.0 --port 8001 --reload

# 3. Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

## Point the game at this app

In the F1 game: **Settings → Telemetry Settings**

| Setting | Value |
|---|---|
| UDP Telemetry | On |
| UDP Broadcast Mode | Off (unless you want to send to multiple machines) |
| UDP IP Address | The IP of the machine running this backend (`127.0.0.1` if it's the same machine) |
| UDP Port | `20777` (default; matches `UDP_PORT` in `.env`) |
| UDP Send Rate | 60Hz (recommended) |
| UDP Format | 2024 (this is the packet spec the decoder implements; it has been stable across the F1 24/25/26 releases) |

Once telemetry is flowing, `GET http://localhost:8001/` will show `packets_received` increasing,
and a new session will appear at `GET http://localhost:8001/api/sessions` as soon as you're on
track.

### Remote machine (over the internet)

If the game runs on a different network than this backend, don't expose UDP 20777 directly to the
internet (it's unauthenticated — anyone who finds it can inject or flood the receiver). Instead,
put both machines on a [Tailscale](https://tailscale.com/) tunnel, then point the game at the
backend's Tailscale IP like any other UDP target:

```bash
brew install --cask tailscale   # macOS; see tailscale.com/download for other OSes
```

1. Open the Tailscale app on the backend machine and sign in; run `tailscale ip -4` to get its
   tunnel address (e.g. `100.x.y.z`).
2. Install/sign in to Tailscale on the game machine (console/PC) with the same account — on
   console, the Tailscale app runs on a PC/router acting as a subnet router, or use a PC as the
   relay if the console itself can't run Tailscale.
3. In the game's **UDP IP Address** setting, use the backend's `100.x.y.z` Tailscale IP instead of
   a public IP, port stays `20777`.

No router port-forwarding or DDNS needed; the tunnel is encrypted and only devices on your
Tailnet can reach port 20777.

## Configuration

All configuration lives in `.env` (copy from `.env.example`). Key variables:

| Variable | Default | Description |
|---|---|---|
| `UDP_HOST` / `UDP_PORT` | `0.0.0.0` / `20777` | Where the backend listens for game telemetry |
| `SERVER_PORT` | `8001` | Backend HTTP/WebSocket port (the frontend dev proxy expects `8001`) |
| `DATABASE_URL` | `postgresql+asyncpg://f1_telemetry:f1_telemetry@localhost:5433/f1_telemetry` | Postgres connection string. The bundled `docker-compose.yml` maps Postgres to host port `5433` (not `5432`) to avoid clashing with any Postgres you may already have running locally |
| `ANTHROPIC_API_KEY` | (none) | Optional; enables the AI race engineer chat/advice endpoints |
| `TELEMETRY_STORAGE_PATH` | `./data/telemetry` | Where per-lap Parquet files are written |
| `LAP_TRACE_RESOLUTION_M` | `5.0` | Distance-bin resolution (meters) for the downsampled lap trace used by charts |

## Running tests

```bash
make test
# or:
poetry run pytest backend/tests/ -v
```

The test suite includes a full replay test that feeds synthetic UDP-shaped packets (including a
mid-lap flashback) through the entire ingestion pipeline and verifies the resulting Postgres rows
and Parquet files, which is the fastest way to confirm your setup is wired correctly. It expects Postgres
to be up and migrated (`make db-up db-migrate`).

## API overview

All routes are under `/api`. A few of the more useful ones:

- `GET /api/sessions`: recent sessions
- `GET /api/sessions/{session_id}`: session overview
- `GET /api/sessions/{session_id}/laps`: every lap in a session
- `GET /api/laps/{lap_id}`: lap summary (sectors, tyres, performance)
- `GET /api/laps/{lap_id}/trace`: downsampled, distance-normalized trace for charting
- `GET /api/laps/{lap_id}/telemetry?fields=...&fromDistance=...&toDistance=...`: raw ~60Hz
  telemetry read from Parquet, with column projection and optional distance-range filtering
- `GET /api/laps/compare?referenceLapId=...&comparisonLapId=...`: lap-vs-lap delta by track
  distance

Interactive docs are available at `http://localhost:8001/docs` while the backend is running.

## Project structure

```
backend/
  udp/            UDP receiver + F1 packet decoder (source format only, not the app's data model)
  ingestion/       session/lap/flashback tracking, buffering, and finalization into storage
  telemetry/       canonical telemetry model + pure analysis functions (summary, trace, delta, ...)
  storage/
    models.py, repository.py   Postgres (SQLAlchemy) models and repositories
    parquet/                   per-lap Parquet writer/reader/object store
  migrations/      Alembic migrations
  api/routes/      FastAPI routers
  websocket/       live telemetry broadcast to the frontend
  ai/              AI race engineer (Claude API)
frontend/          React + Vite dashboard

```

## Data reset / cleanup

- `make reset-db`: drops and recreates all tables and clears `data/telemetry/` (all history is lost)
- `make clean-data`: clears Parquet telemetry files and frontend build output, keeps the database
- `make clean`: removes `.venv/`, `node_modules/`, caches, and stops the Postgres container

## Where this is headed

A couple things I want to build next:

- **Post-session AI coach summaries.** Instead of just answering one-off questions, have the race
  engineer look at the whole session afterward and actually tell me what cost time: braking too
  early into a corner, inconsistent throttle, bad tyre management on a long stint, whatever it is.
- **Talk to your race engineer live, during the session.** Push-to-talk (or always listening),
  Whisper for transcription, so I can just ask "how are my tyres doing?" instead of tabbing over to
  a dashboard mid-race. Latency is the hard part right now. Transcription + LLM + TTS all add up,
  and it needs to feel like an engineer on the radio, not a delayed chatbot. Still working out the
  right architecture for that one.

If you want to help build either of these, open an issue or a PR. Happy to talk through it.

## License

MIT, see [LICENSE](LICENSE).
