.PHONY: all setup setup-backend setup-frontend db-up db-down db-migrate run run-backend run-frontend run-dev build-frontend reset-db clean clean-data test help

# Default target
all: help

# ============================================================================
# SETUP
# ============================================================================

## Install all dependencies (backend + frontend) and prepare the database
setup: setup-backend setup-frontend db-up db-migrate
	@echo "Setup complete! Run 'make run-dev' to start the app."

## Set up Python backend
setup-backend:
	@echo "Setting up Python backend..."
	@poetry install
	@test -f .env || cp .env.example .env
	@echo "Edit .env and add ANTHROPIC_API_KEY if you want the AI race engineer."

## Set up React frontend
setup-frontend:
	@echo "Setting up React frontend..."
	@cd frontend && npm install

# ============================================================================
# DATABASE
# ============================================================================

## Start the local Postgres container (docker compose)
db-up:
	@echo "Starting Postgres (docker compose)..."
	@docker compose up -d postgres

## Stop the local Postgres container
db-down:
	@docker compose down

## Apply database migrations (Alembic)
db-migrate:
	@echo "Running database migrations..."
	@poetry run alembic upgrade head

## Reset the database (drops and recreates all tables, deletes all data)
reset-db:
	@echo "Resetting database..."
	@poetry run alembic downgrade base && poetry run alembic upgrade head
	@rm -rf data/telemetry
	@echo "Database and telemetry storage reset."

## Seed one realistic 18-lap demo session (Postgres + Parquet) for local dashboard dev
seed-demo:
	@echo "Seeding demo race session..."
	@poetry run python -m backend.scripts.seed_demo_data

# ============================================================================
# RUN
# ============================================================================

## Run backend server (expects Postgres up and migrated)
run-backend:
	@echo "Starting backend on http://localhost:8001"
	@poetry run uvicorn backend.main:app --host 0.0.0.0 --port 8001 --reload

## Run frontend dev server
run-frontend:
	@echo "Starting frontend on http://localhost:3000"
	@cd frontend && npm run dev

## Run Postgres + backend + frontend together (Ctrl+C stops all)
run-dev: db-up
	@echo "Backend:  http://localhost:8001"
	@echo "Frontend: http://localhost:3000"
	@echo "Press Ctrl+C to stop"
	@trap 'kill 0' INT; \
		(poetry run uvicorn backend.main:app --host 0.0.0.0 --port 8001 --reload) & \
		(cd frontend && npm run dev) & \
		wait

# ============================================================================
# BUILD / TEST
# ============================================================================

## Build frontend for production
build-frontend:
	@cd frontend && npm run build

## Run the backend test suite (requires Postgres up and migrated)
test:
	@poetry run pytest backend/tests/ -v

# ============================================================================
# CLEANUP
# ============================================================================

## Remove all generated files (venv, node_modules, caches) and stop Postgres
clean: db-down
	@echo "Cleaning up..."
	@rm -rf .venv
	@rm -rf frontend/node_modules
	@rm -rf frontend/dist
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@echo "Cleaned!"

## Clean generated data only (keeps dependencies): telemetry files + build output
clean-data:
	@rm -rf data/telemetry
	@rm -rf frontend/dist
	@echo "Data cleaned!"

# ============================================================================
# HELP
# ============================================================================

## Show this help message
help:
	@echo "F1 Telemetry App - Available Commands"
	@echo "======================================"
	@echo ""
	@echo "Setup:"
	@echo "  make setup          - Install dependencies, start Postgres, run migrations"
	@echo "  make setup-backend  - Install Python dependencies only"
	@echo "  make setup-frontend - Install npm dependencies only"
	@echo ""
	@echo "Database:"
	@echo "  make db-up          - Start the local Postgres container"
	@echo "  make db-down        - Stop the local Postgres container"
	@echo "  make db-migrate     - Apply Alembic migrations"
	@echo "  make reset-db       - Drop and recreate all tables + telemetry files"
	@echo "  make seed-demo      - Seed a demo race session for local dashboard dev"
	@echo ""
	@echo "Run:"
	@echo "  make run-dev        - Run Postgres + backend + frontend together (recommended)"
	@echo "  make run-backend    - Run backend only"
	@echo "  make run-frontend   - Run frontend only"
	@echo ""
	@echo "Other:"
	@echo "  make test           - Run the backend test suite"
	@echo "  make build-frontend - Build frontend for production"
	@echo "  make clean          - Remove all generated files and stop Postgres"
	@echo "  make clean-data     - Remove telemetry files and build output"
	@echo ""
	@echo "Quick Start:"
	@echo "  1. make setup"
	@echo "  2. (optional) edit .env and add ANTHROPIC_API_KEY"
	@echo "  3. make run-dev"
	@echo "  4. Open http://localhost:3000"
