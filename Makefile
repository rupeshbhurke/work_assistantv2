.DEFAULT_GOAL := help

PYTHON ?= python3
PIP ?= pip3
ALEMBIC ?= alembic
PYTEST ?= pytest
RUFF ?= ruff
MYPY ?= mypy
UVICORN ?= uvicorn

.PHONY: help
help: ## Show available commands
	@echo "WorkAssistant — Makefile commands"
	@echo ""
	@echo "Development Setup"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-28s\033[0m %s\n", $$1, $$2}'

# ─────────────────────────────────────────────────────────────────────────────
# Environment and Setup
# ─────────────────────────────────────────────────────────────────────────────

.PHONY: setup
setup: install migrate ## Full local dev setup: install deps + run migrations
	@echo "Setup complete."

.PHONY: install
install: ## Install Python dependencies
	$(PIP) install -e ".[dev]"

.PHONY: env-check
env-check: ## Validate required environment variables are set
	@echo "Checking required environment variables..."
	@test -n "$$OPENAI_API_KEY"         || (echo "ERROR: OPENAI_API_KEY is not set"         && exit 1)
	@test -n "$$POSTGRES_HOST"          || (echo "ERROR: POSTGRES_HOST is not set"          && exit 1)
	@test -n "$$POSTGRES_PORT"          || (echo "ERROR: POSTGRES_PORT is not set"          && exit 1)
	@test -n "$$POSTGRES_USER"          || (echo "ERROR: POSTGRES_USER is not set"          && exit 1)
	@test -n "$$POSTGRES_PASSWORD"      || (echo "ERROR: POSTGRES_PASSWORD is not set"      && exit 1)
	@test -n "$$POSTGRES_DB"            || (echo "ERROR: POSTGRES_DB is not set"            && exit 1)
	@test -n "$$PRIMARY_PROJECT_ROOT"   || (echo "ERROR: PRIMARY_PROJECT_ROOT is not set"   && exit 1)
	@echo "All required environment variables are set."

# ─────────────────────────────────────────────────────────────────────────────
# Docker Lifecycle
# ─────────────────────────────────────────────────────────────────────────────

.PHONY: up
up: ## Start Docker Compose services (db, web, scan-worker)
	docker compose up -d

.PHONY: down
down: ## Stop Docker Compose services
	docker compose down

.PHONY: restart
restart: ## Restart Docker Compose services
	docker compose restart

.PHONY: ps
ps: ## Show Docker Compose service status
	docker compose ps

.PHONY: logs
logs: ## Show combined Docker Compose logs (follow)
	docker compose logs -f

.PHONY: logs-db
logs-db: ## Show database logs
	docker compose logs -f db

.PHONY: logs-web
logs-web: ## Show web app logs
	docker compose logs -f web

.PHONY: logs-worker
logs-worker: ## Show scan worker logs
	docker compose logs -f scan-worker

# ─────────────────────────────────────────────────────────────────────────────
# Local Development Runtime
# ─────────────────────────────────────────────────────────────────────────────

.PHONY: web
web: ## Start FastAPI web app locally (development mode)
	$(UVICORN) workassistant.main:app --reload --host 0.0.0.0 --port 8000

.PHONY: worker
worker: ## Start scan worker process locally
	$(PYTHON) -m workassistant.jobs.scan_worker

.PHONY: dev
dev: web ## Alias for 'make web'

# ─────────────────────────────────────────────────────────────────────────────
# Database and Migrations
# ─────────────────────────────────────────────────────────────────────────────

.PHONY: migrate
migrate: ## Run Alembic migrations (upgrade head)
	$(ALEMBIC) upgrade head

.PHONY: migrate-create
migrate-create: ## Create a new Alembic migration: make migrate-create MSG="description"
	$(ALEMBIC) revision --autogenerate -m "$(MSG)"

.PHONY: db-current
db-current: ## Show current Alembic migration revision
	$(ALEMBIC) current

.PHONY: db-history
db-history: ## Show Alembic migration history
	$(ALEMBIC) history

.PHONY: db-reset-dev
db-reset-dev: ## [DESTRUCTIVE] Drop and recreate the dev database. Never use in production.
	@echo "WARNING: This will destroy all data in the development database."
	@echo "Press Ctrl+C to cancel or Enter to continue..."
	@read _
	$(ALEMBIC) downgrade base
	$(ALEMBIC) upgrade head
	@echo "Dev database reset complete."

# ─────────────────────────────────────────────────────────────────────────────
# Testing
# ─────────────────────────────────────────────────────────────────────────────

.PHONY: test
test: ## Run all tests
	$(PYTEST)

.PHONY: test-unit
test-unit: ## Run unit tests only (no integration)
	$(PYTEST) tests/ -m "not integration" -v

.PHONY: test-integration
test-integration: ## Run integration tests
	$(PYTEST) tests/ -m "integration" -v

.PHONY: test-scan
test-scan: ## Run scan-specific tests
	$(PYTEST) tests/test_git_utils.py tests/test_discovery.py tests/test_commit_deduplication.py \
	          tests/test_worker_health.py tests/test_chat_context.py -v

.PHONY: coverage
coverage: ## Run tests with coverage report
	$(PYTEST) --cov=workassistant --cov-report=term-missing --cov-report=html

# ─────────────────────────────────────────────────────────────────────────────
# Code Quality
# ─────────────────────────────────────────────────────────────────────────────

.PHONY: lint
lint: ## Run ruff linter
	$(RUFF) check workassistant/ tests/

.PHONY: format
format: ## Run ruff formatter
	$(RUFF) format workassistant/ tests/

.PHONY: typecheck
typecheck: ## Run mypy type checks
	$(MYPY) workassistant/

.PHONY: check
check: env-check lint typecheck test ## Run full local validation pipeline

# ─────────────────────────────────────────────────────────────────────────────
# Build and Deployment
# ─────────────────────────────────────────────────────────────────────────────

.PHONY: build
build: ## Build Docker images for all services
	docker compose build

.PHONY: build-web
build-web: ## Build web app Docker image
	docker compose build web

.PHONY: build-worker
build-worker: ## Build scan worker Docker image
	docker compose build scan-worker

.PHONY: deploy-dev
deploy-dev: build ## Deploy to development environment
	@echo "Deploying to development..."
	docker compose --env-file .env.dev up -d

.PHONY: deploy-staging
deploy-staging: build ## Deploy to staging environment
	@echo "Deploying to staging..."
	docker compose --env-file .env.staging up -d

.PHONY: deploy-prod
deploy-prod: ## [PROTECTED] Deploy to production — requires explicit confirmation
	@echo "WARNING: You are about to deploy to PRODUCTION."
	@echo "Type 'yes-deploy-production' to confirm:"
	@read CONFIRM && test "$$CONFIRM" = "yes-deploy-production" \
		|| (echo "Aborted." && exit 1)
	docker compose --env-file .env.prod up -d

# ─────────────────────────────────────────────────────────────────────────────
# Developer Diagnostics (convenience helpers — not runtime scan logic)
# ─────────────────────────────────────────────────────────────────────────────

.PHONY: doctor
doctor: ## Run application diagnostic checks
	$(PYTHON) -m workassistant.cli doctor

.PHONY: shell-db
shell-db: ## Open a psql shell to the database
	docker compose exec db psql -U $${POSTGRES_USER:-workassistant} $${POSTGRES_DB:-workassistant}
