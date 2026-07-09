# WorkAssistant

Personal Work Assistant — reliable, resumable, inspectable Git repository scanning.

---

## Conceptual Model

```
Root Location  (configured folder path, e.g. /mnt/repos)
    ↓
Physical Working Copy  (one Git checkout on disk, one branch)
    ↓
Logical Git Repository  (deduplicated by normalized remote URL)
```

### Root Location
A configured folder such as `/mnt/workarea/repos`. Every scan starts here with a fast **structural discovery** that finds all Git working copies without deep scanning.

### Physical Working Copy
A folder on disk containing a Git repository. Multiple folders may point to the **same logical repo** on different branches:

```
/repos/AutoBot-Main      → github.com/company/autobot  (branch: main)
/repos/AutoBot-Feature   → github.com/company/autobot  (branch: feature/x)
/repos/AutoBot-Release   → github.com/company/autobot  (branch: release/v2)
```

Each working copy gets its own granular scan job.

### Logical Git Repository
The actual Git repo identity, determined by normalizing the remote URL. All of these map to the **same** logical repository:
- `git@github.com:company/autobot.git`
- `https://github.com/company/autobot.git`
- `https://github.com/company/autobot`

Commit summaries and processing state are tied to the **logical repository**, not the folder. So if AutoBot-Main already processed commit `abc123`, AutoBot-Feature will skip it.

---

## Root Scan vs Working Copy Scan

| Operation | Purpose | Speed | AI Cost |
|-----------|---------|-------|---------|
| Root scan | Structural discovery + reconcile DB | Fast | None |
| Working copy scan | Commit discovery and placeholder summarization | Slow | None |

> **Note:** Commit summaries are currently placeholder text. Real AI-generated summaries and file indexing are planned but not yet implemented.

The root scan always runs first, classifying each working copy:

| Classification | Action |
|----------------|--------|
| New working copy | Create full scan job |
| HEAD changed | Create incremental scan job |
| HEAD unchanged | Skip (or metadata refresh only) |
| Previously abandoned | Resume |
| Previously failed | Retry |
| Missing from disk | Mark inactive |
| Broken Git repo | Mark invalid |

---

## Scan Status Meanings

### Root Scan Statuses
| Status | Meaning |
|--------|---------|
| `created` | Job created, not yet started |
| `discovery_started` | Structural walk in progress |
| `discovery_completed` | All working copies found and reconciled |
| `spawning_child_jobs` | Creating per-working-copy scan jobs |
| `monitoring_child_jobs` | Waiting for child jobs to complete |
| `completed` | All child jobs done, no errors |
| `completed_with_errors` | Done, but some child jobs failed |
| `cancelled` | Explicitly cancelled |
| `failed` | Root scan itself failed |
| `abandoned` | Interrupted, can be resumed |

### Working Copy Scan Statuses
| Status | Meaning |
|--------|---------|
| `queued` | Waiting to be claimed by a worker |
| `claimed` | A worker has claimed it |
| `running` | Actively being processed |
| `completed` | Successfully finished |
| `completed_with_warnings` | Done but HEAD changed during scan |
| `failed` | Encountered an unrecoverable error |
| `retry_pending` | Will be retried by next available worker |
| `abandoned` | Worker died mid-job, resumable |
| `resuming` | Being resumed after interruption |
| `skipped` | Skipped (unchanged HEAD) |

### Physical Health Statuses (from `GET /scans/health`)
| Effective Status | Meaning |
|-----------------|---------|
| `actually_running` | DB says running AND worker heartbeat is fresh |
| `queued` | Waiting in queue |
| `stale` | Heartbeat expired, process may still be alive |
| `abandoned` | Heartbeat expired, process is dead → resumable |
| `dead_worker` | Worker process is confirmed dead |
| `no_progress` | Process alive but no progress updates |
| `completed` | Finished successfully |
| `failed` | Finished with failure |

---

## Recovery After Docker/Server Restart

On worker startup, the system automatically runs **startup recovery**:

1. **Registers** a new unique worker ID (`hostname-pid-uuid-timestamp`).
2. **Finds** all jobs in `claimed/running/resuming` state assigned to old workers.
3. **Checks** whether old workers have stale heartbeats or dead PIDs.
4. **Marks** orphaned jobs as `abandoned` or `retry_pending` (preserving checkpoints).
5. **Re-queues** safe incomplete jobs.
6. **Updates** parent root scan aggregate status.

After recovery, jobs with `retry_pending` status are claimed by the pool of workers using `SELECT ... FOR UPDATE SKIP LOCKED` to avoid duplicate claiming.

**Key principle**: Never trust `status = running` in the DB alone. Always cross-check with `last_heartbeat_at` and PID liveness.

---

## Commit Deduplication

Commit processing is tracked in `repo_commit_registry` keyed by `(logical_repository_id, commit_sha)`.

Before summarizing any commit:
- If `summary_status = processed` → **skip** (already done by another working copy)
- If `summary_status = processing` but stale → claim and retry
- If missing → insert as `pending`, then claim atomically

This means if you have 3 working copies of the same repo, each commit is summarized **exactly once**, regardless of how many working copies reference it.

---

## Resume Logic

Resume never blindly continues an old in-memory list. On resume:

1. Re-reads current branch and HEAD from disk.
2. Rebuilds reachable commit set from the live repo.
3. Recomputes worklist from durable DB registries:
   ```
   current_reachable_commits
   + previously_failed_commits_for_same_logical_repo
   - successfully_processed_commits_for_same_logical_repo
   = commit_work_to_do
   ```
4. Uses saved checkpoints only as progress hints, not as sole source of truth.

---

## Makefile-Based Development Workflow

```bash
# Initial setup
cp .env.example .env
# Edit .env with your values

make setup          # install deps + run migrations
make up             # start Docker services (db, web, scan-worker, frontend)
make migrate        # run Alembic migrations

# Daily development
make web            # start FastAPI locally with --reload
make worker         # start scan worker locally

# Frontend development (requires Node 20+)
cd frontend && npm install && npm run dev   # start Vite dev server
cd frontend && npm run build                # production build
cd frontend && npm run lint                 # run ESLint

# Testing and quality
make test           # run all tests
make test-scan      # run scan-specific tests
make lint           # run ruff linter
make format         # auto-format code
make typecheck      # run mypy
make check          # full pipeline: env-check + lint + typecheck + test

# Database migrations
make migrate-create MSG="add new column"  # create new migration
make db-current                           # show current revision
make db-history                           # show migration history
make db-reset-dev                         # [DESTRUCTIVE] reset dev database

# Docker
make logs           # follow all logs
make logs-worker    # follow scan worker logs
make ps             # show service status

# Build and deploy
make build          # build all Docker images
make deploy-dev     # deploy to dev environment (requires .env.dev)
make deploy-staging # deploy to staging (requires .env.staging)
make deploy-prod    # deploy to production (requires .env.prod + explicit confirmation)

# Developer diagnostics
make doctor         # run health/config checks
make shell-db       # open psql shell
```

### Runtime Scan Operations (NOT Makefile)

Runtime scan operations are handled by the **application layer**, not the Makefile:

| Operation | How |
|-----------|-----|
| Start a scan | `POST /scans/root` or agent tool |
| Check scan status | `GET /scans/status` or agent tool |
| Resume a scan | `POST /scans/working-copy/{id}/resume` or agent tool |
| Retry failed scan | `POST /scans/working-copy/{id}/retry` or agent tool |
| Cancel a scan | `POST /scans/root/{id}/cancel` or agent tool |
| Check physical health | `GET /scans/health` or agent tool |

---

## Docker Compose Services

| Service | Purpose |
|---------|---------|
| `db` | PostgreSQL 16 database |
| `web` | FastAPI web app + API |
| `scan-worker` | Scan worker process (independently restartable) |
| `frontend` | React + Vite web UI served by nginx |

The `scan-worker` can be restarted independently of `web` for zero-downtime worker updates.

---

## Frontend

The project includes a React + TypeScript UI in the `frontend/` directory.

| Stack | Library |
|-------|---------|
| Build tool | Vite |
| UI framework | React 19 |
| Styling | Tailwind CSS 3 |
| Components | Radix UI primitives |
| State (server) | TanStack Query |
| State (client) | Zustand |

The frontend expects the API at `/api` and WebSocket at `/ws`. In local development, Vite proxies these paths to `http://localhost:8000`. In Docker, nginx proxies them to the `web` service.

```bash
cd frontend
npm install
npm run dev      # http://localhost:3000
npm run build    # outputs to frontend/dist
npm run lint     # ESLint
```

The `frontend` Docker service builds the production bundle and serves it with nginx on port `3000`.

---

## Environment Variables

Copy `.env.example` to `.env` and fill in:

| Variable | Required | Description |
|----------|----------|-------------|
| `POSTGRES_HOST` | Yes | PostgreSQL host |
| `POSTGRES_PORT` | Yes | PostgreSQL port (default 5432) |
| `POSTGRES_USER` | Yes | Database user |
| `POSTGRES_PASSWORD` | Yes | Database password |
| `POSTGRES_DB` | Yes | Database name |
| `OPENAI_API_KEY` | Yes | OpenAI API key for commit summaries |
| `PRIMARY_PROJECT_ROOT` | Yes | Primary folder to scan (e.g. `/mnt/repos`) |
| `ADDITIONAL_PROJECT_ROOTS` | No | Comma-separated additional roots |
| `SCAN_WORKERS` | No | Number of concurrent scan workers (default 4) |
| `SCAN_HEARTBEAT_INTERVAL_SECONDS` | No | Seconds between worker heartbeats (default 10) |
| `SCAN_CHECKPOINT_INTERVAL_SECONDS` | No | Seconds between scan checkpoints (default 30) |
| `SCAN_CHECKPOINT_ITEMS` | No | Number of commits between checkpoints (default 50) |
| `WORKER_STALE_HEARTBEAT_SECONDS` | No | Seconds before a worker is considered stale (default 60) |
| `APP_ENV` | No | Application environment, e.g. `development` (default `development`) |
| `LOG_LEVEL` | No | Log level: `DEBUG`, `INFO`, `WARNING`, `ERROR` (default `INFO`) |
| `SECRET_KEY` | No | Secret key for session/security (default `change-me-in-production`) |

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/scans/root` | Start a root scan |
| `GET` | `/scans/root/{id}/status` | Get root scan status |
| `GET` | `/scans/status` | Get all recent scan statuses |
| `GET` | `/scans/working-copy/{id}/status` | Get working copy scan status |
| `GET` | `/scans/health` | Physical process health check |
| `GET` | `/scans/workers/health` | Worker process health |
| `POST` | `/scans/recover` | Trigger manual startup recovery |
| `POST` | `/scans/root/{id}/resume` | Resume abandoned root scan children |
| `POST` | `/scans/working-copy/{id}/resume` | Resume abandoned working copy scan |
| `POST` | `/scans/working-copy/{id}/retry` | Retry failed working copy scan |
| `POST` | `/scans/root/{id}/cancel` | Cancel root scan |
| `POST` | `/scans/working-copy/{id}/cancel` | Cancel working copy scan |
| `GET` | `/repositories` | List all logical repositories |
| `GET` | `/repositories/{id}` | Get logical repository |
| `GET` | `/repositories/working-copies` | List working copies |
| `POST` | `/chat/conversations` | Create conversation |
| `GET` | `/chat/conversations` | List conversations |
| `GET` | `/chat/conversations/{id}/messages` | Get chat messages |
| `GET` | `/chat/conversations/{id}/state` | Get active scan context |
| `PATCH` | `/chat/conversations/{id}/state` | Update scan context |
| `POST` | `/chat/conversations/{id}/messages` | Send a message; assistant reply is generated by the Agno agent |
| `WS` | `/ws/scans/{id}/progress` | WebSocket scan progress stream |

---

## Project Structure

```
workassistant/
├── main.py                  # FastAPI app entry point
├── config.py                # Settings (pydantic-settings)
├── database.py              # SQLAlchemy async engine + session
├── api/
│   ├── scans.py             # Scan lifecycle endpoints
│   ├── repositories.py      # Repository/working copy endpoints
│   ├── chat.py              # Chat conversation endpoints
│   └── websocket.py         # WebSocket scan progress
├── models/
│   ├── root_locations.py
│   ├── logical_repositories.py
│   ├── working_copies.py
│   ├── scan_workers.py
│   ├── root_scan_jobs.py
│   ├── working_copy_scan_jobs.py
│   ├── scan_checkpoints.py
│   ├── repo_commit_registry.py
│   ├── commit_summaries.py
│   ├── file_blob_registry.py
│   ├── file_occurrences.py
│   ├── conversations.py
│   ├── chat_messages.py
│   └── conversation_state.py
├── services/
│   ├── discovery.py         # Root structural discovery + reconciliation
│   ├── health.py            # Physical process health checking
│   ├── chat.py              # Conversation state persistence
│   └── chat_ai.py           # Agno/OpenAI agent for chat responses
├── jobs/
│   ├── scan_manager.py      # Job creation, status, cancel, resume, retry
│   ├── scan_executor.py     # Per-working-copy scan execution
│   ├── scan_worker.py       # Worker process (heartbeat, claiming, pool)
│   └── recovery.py          # Startup recovery logic
├── tools/
│   └── scan_tools.py        # Agno SDK agent tool wrappers
├── utils/
│   ├── git.py               # Git utilities (discovery, metadata, normalization)
│   └── logging.py           # Structured logging configuration
└── cli/
    └── __main__.py          # CLI entrypoint (doctor command)

frontend/
├── src/
│   ├── api/                 # API client + TanStack Query hooks
│   ├── components/          # React components (scans, repos, chat, workers)
│   ├── hooks/               # Data-fetching hooks
│   ├── store/               # Zustand client state
│   ├── lib/                 # Shared utilities and constants
│   ├── App.tsx
│   └── main.tsx
├── package.json
├── tailwind.config.ts
├── vite.config.ts
└── Dockerfile

alembic/
├── env.py
└── versions/
    └── 0001_initial_schema.py

docs/
└── windsurf-reliable-repo-scan-assistant-prompt-with-ui.md  # Original design prompt

tests/
├── test_git_utils.py           # Git utility tests
├── test_discovery.py           # Root discovery + classification tests
├── test_commit_deduplication.py # Cross-folder commit dedup tests
├── test_worker_health.py       # Worker health check tests
└── test_chat_context.py        # Conversation state persistence tests
```
