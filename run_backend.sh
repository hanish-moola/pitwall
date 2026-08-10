#!/bin/bash
# Run the F1 Telemetry backend server

cd "$(dirname "$0")"

# Run the server (port 8001 matches the frontend's dev proxy target in vite.config.ts)
poetry run uvicorn backend.main:app --host 0.0.0.0 --port 8001 --reload
