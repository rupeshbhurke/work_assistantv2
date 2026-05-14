# Windsurf Agent Prompt: Reliable Repo Scan Assistant

## Role

You are a senior Python/FastAPI/PostgreSQL architect and implementation agent.

You are working on an existing project named **Personal Work Assistant / WorkAssistant**. The current project is an AI-powered assistant that scans developer project folders, discovers Git repositories, tracks projects, maintains chat history, and supports scan jobs.

The existing README already mentions:

- FastAPI web app
- PostgreSQL database
- Docker-based setup
- Agno SDK agent
- Project discovery
- Scan jobs
- Project scan jobs
- Scan checkpoints
- Commit summaries
- Commit SHA registry
- Chat messages and conversations
- WebSocket scan progress
- Hierarchical job system
- Timeout protection
- Cost tracking
- Logs
- Makefile-based setup commands

The current design has useful pieces, but the behavior is not smooth enough. A scan may abort midway. The chat may not remember scan context reliably. The database may record a scan as running even when no worker/process is actually running. Scanning must become granular, checkpointable, resumable, and physically verifiable.

Do **not** expand the product scope into a generic personal assistant. Focus only on reliable project/repository scanning, scan state correctness, resumability, worker health, and scan-related chat continuity.

---

## Main Objective

Upgrade the scanning architecture so that:

1. A root folder scan is always a structural discovery/reconciliation operation.
2. Each discovered physical Git working copy gets its own granular scan job.
3. Multiple physical folders may point to the same logical Git repository but different branches.
4. Commit-level processing is deduplicated across folders of the same logical repository.
5. Per-repository/per-working-copy scans are checkpointable and resumable.
6. The system can detect whether a scan is merely recorded as running or actually physically running.
7. If Docker/server restarts, interrupted scans are recovered safely.
8. Chat context remembers the active scan, active project/root, and recent tool results.
9. Development, local setup, database migration, testing, Docker orchestration, build, and deployment support are Makefile-based.
10. Runtime scan orchestration remains application-owned through FastAPI, worker processes, PostgreSQL job tables, and agent tools.

---

# 1. Correct Conceptual Model

Implement or refactor toward this distinction:

```text
Root Location
    ↓
Physical Working Copy / Project Instance
    ↓
Logical Git Repository
```

## Root Location

A configured root folder such as:

```text
D:\Workarea\Repos
/mnt/c/RB/Workarea/Repo
```

A root scan must always rediscover the structure under this folder.

## Physical Working Copy

A physical folder on disk containing a Git repo.

Examples:

```text
D:\Repos\AutoBot-Main
D:\Repos\AutoBot-Feature
D:\Repos\AutoBot-Release
```

These may be separate folders but all point to the same logical Git repo.

A working copy has:

```text
folder path
current branch
current HEAD
dirty state
local uncommitted changes
last seen timestamp
last scan status
```

## Logical Git Repository

The actual Git repository identity, preferably identified by normalized remote URL.

Examples that should normalize to the same repo:

```text
git@github.com:company/autobot.git
https://github.com/company/autobot.git
https://github.com/company/autobot
```

Commit summaries and commit processing status should be tied to the logical repository, not only to a physical folder.

---

# 2. Root Folder Scan Behavior

## Required Behavior

When user starts a scan for a root folder:

```text
Scan D:\Repos
```

The system must always perform a fresh structural discovery:

```text
- find all Git repositories under the root
- detect new working copies
- detect existing working copies
- detect missing/deleted working copies
- detect moved/renamed folders if possible
- detect nested Git repositories
- reconcile current discovery with database
```

This root structural scan should be fast and must not perform expensive AI analysis.

The root scan should create or update records, then create child scan jobs only for working copies that require processing.

## Root Scan Should Not Mean Deep Scan Everything

After structural discovery, classify each discovered working copy:

```text
new working copy                   -> create full working-copy scan job
known working copy, HEAD changed   -> create incremental scan job
known working copy, unchanged      -> skip deep scan or metadata refresh only
previously abandoned job           -> resume
previously failed retryable job    -> retry
missing from root                  -> mark inactive/missing
invalid/broken Git repo            -> mark invalid/error
```

The principle is:

```text
Always rediscover structure.
Only deeply scan what changed, failed, was abandoned, or is explicitly forced.
```

---

# 3. Worker Model

Use a bounded worker pool.

Do **not** create one permanent long-running worker per repository.

Use:

```text
N scan workers globally
Each worker claims one queued working-copy scan job at a time
Each job is one physical working copy / branch state
```

Example:

```text
SCAN_WORKERS = 4

Worker 1 -> WorkingCopyScanJob A
Worker 2 -> WorkingCopyScanJob B
Worker 3 -> WorkingCopyScanJob C
Worker 4 -> WorkingCopyScanJob D
```

When a worker completes a job, it claims another queued job.

The scan worker must be a real application process, not a Makefile loop.

---

# 4. Database / Model Changes

Inspect the existing models first. Do not blindly duplicate tables if similar models already exist. Prefer migrations that evolve the current schema cleanly.

## 4.1 logical_repositories

Represents one actual Git repository.

Fields:

```text
id
remote_url
normalized_remote_url
repo_name
provider
identity_source              # remote_url / path_based / unknown
identity_confidence          # high / medium / low
first_seen_at
last_seen_at
created_at
updated_at
```

Constraint:

```text
unique(normalized_remote_url) where normalized_remote_url is not null
```

For local repos without remote, create a path-based identity, but mark confidence as low or path_based.

---

## 4.2 working_copies

Represents one physical folder on disk.

Fields:

```text
id
logical_repository_id
root_location_id
folder_path
normalized_folder_path
folder_name
current_branch
current_head_sha
is_dirty
is_missing
missing_since
first_seen_at
last_seen_at
last_scanned_at
last_successful_scan_at
last_successful_head_sha
status
created_at
updated_at
```

Constraint:

```text
unique(root_location_id, normalized_folder_path)
```

---

## 4.3 root_scan_jobs

If existing `scan_jobs` already represents this, evolve it rather than creating a duplicate.

Fields:

```text
id
root_location_id
root_path
status
phase
started_at
completed_at
worker_id
worker_pid
host_name
last_heartbeat_at
last_progress_at
discovered_repo_count
new_working_copy_count
changed_working_copy_count
unchanged_working_copy_count
missing_working_copy_count
queued_child_job_count
completed_child_job_count
failed_child_job_count
abandoned_child_job_count
error_message
created_at
updated_at
```

Statuses:

```text
created
discovery_started
discovery_completed
spawning_child_jobs
monitoring_child_jobs
completed
completed_with_errors
cancelled
failed
abandoned
```

---

## 4.4 working_copy_scan_jobs / project_scan_jobs

If `project_scan_jobs` already exists, evolve it.

Fields:

```text
id
root_scan_job_id
working_copy_id
logical_repository_id
scan_mode
status
phase
worker_id
worker_pid
host_name
attempt_count
max_attempts
started_at
completed_at
last_heartbeat_at
last_progress_at
checkpoint_summary
error_message
created_at
updated_at
```

Scan modes:

```text
full_scan
incremental_scan
metadata_refresh
resume_scan
retry_scan
forced_scan
skip_unchanged
```

Statuses:

```text
queued
claimed
running
completed
completed_with_warnings
failed
cancelled
abandoned
retry_pending
resuming
skipped
```

Phases:

```text
metadata
branch_discovery
commit_discovery
commit_processing
file_discovery
file_indexing
finalize
```

---

## 4.5 scan_workers

Track active worker processes.

Fields:

```text
worker_id
host_name
process_id
container_id
started_at
last_heartbeat_at
status
created_at
updated_at
```

Statuses:

```text
starting
active
shutting_down
stopped
stale
dead
```

A `worker_id` must be unique per process start.

Example:

```text
{hostname}-{pid}-{uuid}-{startup_timestamp}
```

Do not rely only on PID because after restart the OS may reuse PID values.

---

## 4.6 repo_commit_registry

Commit processing must be repository-level, not folder-level.

Fields:

```text
id
logical_repository_id
commit_sha
author_name
author_email
commit_date
subject
summary_status
summary_id
first_seen_working_copy_id
first_seen_at
processed_at
last_seen_at
error_message
created_at
updated_at
```

Constraint:

```text
unique(logical_repository_id, commit_sha)
```

Statuses:

```text
discovered
pending
processing
processed
failed
skipped
```

This table is critical.

If folder A and folder B point to the same logical repo, and commit `abc123` was already processed from folder A, folder B must not process it again.

---

## 4.7 commit_summaries

If an existing table exists, evolve it.

Fields should include:

```text
id
logical_repository_id
commit_sha
summary_text
model_name
input_token_count
output_token_count
cost
created_at
updated_at
```

Constraint:

```text
unique(logical_repository_id, commit_sha)
```

---

## 4.8 file_blob_registry

Optional but strongly recommended for deduplicating file indexing across branches/folders.

Fields:

```text
id
logical_repository_id
content_hash
file_size
language
index_status
indexed_at
error_message
created_at
updated_at
```

Constraint:

```text
unique(logical_repository_id, content_hash)
```

---

## 4.9 file_occurrences

Represents file path occurrence in a specific working copy/head.

Fields:

```text
id
working_copy_id
logical_repository_id
head_sha
file_path
content_hash
file_size
last_seen_at
created_at
updated_at
```

Constraint suggestion:

```text
unique(working_copy_id, head_sha, file_path)
```

---

## 4.10 scan_checkpoints

If an existing table exists, evolve it.

Fields:

```text
id
working_copy_scan_job_id
working_copy_id
logical_repository_id
phase
checkpoint_type
checkpoint_key
checkpoint_value_json
processed_count
total_count
created_at
updated_at
```

Checkpoint examples:

```json
{
  "phase": "commit_processing",
  "checkpoint_type": "chunk",
  "last_processed_commit_sha": "abc123",
  "processed_count": 120,
  "total_count": 300
}
```

```json
{
  "phase": "file_indexing",
  "checkpoint_type": "chunk",
  "last_indexed_file_path": "src/App.cs",
  "processed_count": 500,
  "total_count": 2000
}
```

---

# 5. Runtime Behavior

## 5.1 Worker Claiming

Implement safe DB-based job claiming.

Pseudo-logic:

```python
claim_next_job(worker):
    begin transaction

    select one working_copy_scan_job
    where status in ('queued', 'retry_pending')
    order by created_at
    for update skip locked

    update job:
        status = 'claimed'
        worker_id = worker.worker_id
        worker_pid = current pid
        host_name = hostname
        last_heartbeat_at = now
        started_at = now if null

    commit
```

Use PostgreSQL row locking to avoid multiple workers claiming the same job.

---

## 5.2 Worker Heartbeat

Each active worker must update `scan_workers.last_heartbeat_at`.

Each running job must update:

```text
last_heartbeat_at
last_progress_at when actual progress happens
phase
processed_count / total_count if available
```

Recommended intervals:

```text
worker heartbeat: every 10 seconds
job heartbeat: every 10 seconds
progress checkpoint: every 30 seconds or every N items
```

---

## 5.3 Physical Running Check

Implement a tool/function:

```text
check_scan_process_health(job_id: optional)
```

It must not only read DB status. It must check:

```text
DB status
assigned worker_id
worker heartbeat freshness
process PID if same host/container
container/process identity if available
job heartbeat freshness
last progress freshness
```

Return effective status:

```text
actually_running
queued
stale
abandoned
dead_worker
no_progress
completed
failed
unknown
```

Example result:

```json
{
  "job_id": 42,
  "db_status": "running",
  "worker_id": "host-123-uuid",
  "worker_heartbeat_age_seconds": 900,
  "job_heartbeat_age_seconds": 900,
  "physical_process_alive": false,
  "effective_status": "abandoned",
  "recommended_action": "resume"
}
```

---

## 5.4 Startup Recovery

On app/worker startup, run:

```text
recover_interrupted_scans_on_startup()
```

Behavior:

```text
1. Register new worker_id.
2. Find jobs in claimed/running/resuming state assigned to old workers.
3. If worker heartbeat stale or worker no longer active:
   - mark jobs as abandoned or retry_pending
   - preserve checkpoints
   - do not lose partial progress
4. Requeue safe incomplete jobs.
5. Update parent/root scan aggregate status.
6. Log all recovery actions.
```

Important:

After Docker/server restart, old in-memory tasks are gone. Do not trust old `running` DB status.

Any job running under an old worker_id must be treated as orphaned unless a current active worker confirms ownership.

---

## 5.5 Root Structural Discovery

Implement robust root discovery:

```text
scan_root_structure(root_path):
    walk directory tree
    skip configured ignore patterns
    identify Git repos by .git folder or git command
    detect nested repos
    normalize paths
    for each repo:
        identify remote URL
        normalize remote URL
        find/create logical_repository
        find/create/update working_copy
    mark previously known working copies under same root as missing if not rediscovered
```

Do not deep scan during structural discovery.

---

## 5.6 Logical Repo Identity

Implement remote URL normalization.

Handle:

```text
git@github.com:org/repo.git
https://github.com/org/repo.git
https://github.com/org/repo
ssh://git@github.com/org/repo.git
```

Normalize to a canonical value such as:

```text
github.com/org/repo
```

If no remote URL exists:

```text
identity_source = path_based
identity_confidence = low
```

---

## 5.7 Working Copy Scan Worklist

For each working copy scan:

```text
1. Capture current branch and HEAD.
2. Determine logical_repository_id.
3. List commits reachable from current HEAD / branch.
4. Insert missing commits into repo_commit_registry.
5. Build commit worklist:

   reachable commits
   + failed retryable commits
   - successfully processed commits

6. Process only pending/failed commits.
7. Checkpoint after every chunk.
```

Important:

If another working copy already processed a commit for the same logical repo, skip it.

---

## 5.8 Commit Processing Deduplication

Before summarizing any commit:

```text
select repo_commit_registry
where logical_repository_id = ?
and commit_sha = ?
```

If `summary_status = processed`, skip.

If `summary_status = processing` but stale, claim/retry safely.

If missing, insert as pending.

When processing, use row locking or atomic update to avoid duplicate parallel summarization.

Pseudo-logic:

```python
claim_commit_for_processing(logical_repository_id, commit_sha):
    update repo_commit_registry
    set summary_status = 'processing'
    where logical_repository_id = ?
      and commit_sha = ?
      and summary_status in ('pending', 'failed')
    returning *
```

---

## 5.9 File Indexing Deduplication

If implementing file-level indexing, deduplicate by content hash.

For current working copy/head:

```text
1. Discover files.
2. Calculate content hash for indexable files.
3. Record file_occurrence.
4. If file_blob_registry already indexed for same logical repo + content_hash, skip.
5. Otherwise index file content and mark indexed.
```

This prevents indexing identical file content repeatedly across branches/folders.

---

## 5.10 Resume Logic

Resume must never blindly continue an old in-memory list.

On resume:

```text
1. Load working copy and logical repo.
2. Re-read current branch and HEAD.
3. Rebuild current reachable commit set.
4. Rebuild current file set if file indexing is enabled.
5. Recompute worklist from durable registries.
6. Use checkpoints only as hints/progress markers, not as the sole source of truth.
```

Formula:

```text
current_reachable_commits
+ previously_failed_commits_for_same_logical_repo
- successfully_processed_commits_for_same_logical_repo
= commit_work_to_do
```

For files:

```text
current_files_at_scan_head
+ previously_failed_file_items
- indexed_content_hashes
= file_work_to_do
```

---

## 5.11 If Repo Changes During Scan

At scan start, capture:

```text
scan_start_branch
scan_start_head_sha
```

At scan end, check current HEAD again.

If HEAD changed during scan:

```text
1. Complete the current scan against captured start state.
2. Mark scan completed_with_warnings.
3. Queue a lightweight incremental follow-up scan.
```

Do not keep chasing moving HEAD indefinitely.

---

# 6. Required API / Tool Changes

Add or update tools/endpoints:

```text
start_root_scan(root_path, force=False)
get_root_scan_status(root_scan_job_id)
get_all_scan_status()
get_working_copy_scan_status(working_copy_scan_job_id)
check_scan_process_health(job_id=None)
recover_interrupted_scans()
resume_root_scan(root_scan_job_id)
resume_working_copy_scan(working_copy_scan_job_id)
retry_failed_working_copy_scan(working_copy_scan_job_id)
cancel_root_scan(root_scan_job_id)
cancel_working_copy_scan(working_copy_scan_job_id)
list_logical_repositories()
list_working_copies(root_path=None)
```

The user-facing agent should be able to answer:

```text
Is any scan actually running?
Which scans are recorded as running but physically dead?
Which repos failed?
Which repo scans are abandoned but resumable?
Which commits are pending?
Which working copies point to the same logical repo?
Which branches exist across my folders?
```

---

# 7. Chat Context Fix

The chat must remember scan context.

Every chat request should include or resolve:

```text
conversation_id
active_root_scan_job_id
active_working_copy_scan_job_id
active_root_path
active_working_copy_id
active_logical_repository_id
```

Add or refine a durable table:

```text
conversation_state
------------------
conversation_id
active_root_scan_job_id
active_working_copy_scan_job_id
active_root_path
active_working_copy_id
active_logical_repository_id
last_user_intent
last_tool_called
last_tool_result_summary
updated_at
```

When the agent starts a scan, it must store the active scan id in `conversation_state`.

When the user later asks:

```text
Is it still running?
Resume it.
What failed?
What is left?
```

the agent must resolve “it” from `conversation_state`, not rely only on the LLM’s short context window.

---

# 8. User-Facing Status Language

Avoid vague responses like:

```text
Scan is running.
```

Instead expose effective status:

```text
Recorded running and physically active.
Recorded running but heartbeat is stale.
Recorded running but worker process is dead.
Queued but not yet claimed.
Abandoned and resumable.
Failed and retryable.
Completed with failed child jobs.
Completed successfully.
```

Example status output:

```text
Root scan: D:\Repos

Structural discovery: completed
Discovered working copies: 42

Working copy jobs:
- Completed: 21
- Skipped unchanged: 14
- Running: 2
- Failed: 1
- Abandoned but resumable: 1
- Pending: 3

Physical health:
- 2 jobs are actually running
- 1 job is recorded running but worker heartbeat is stale

Recommended action:
Resume abandoned job and retry failed job.
```

---

# 9. Logging Requirements

Add clear structured logs for:

```text
root scan started
root discovery completed
working copy discovered
logical repo matched/created
working copy job created
worker claimed job
worker heartbeat
job heartbeat
checkpoint saved
commit skipped because already processed
commit processed
file skipped because content hash already indexed
job abandoned
job resumed
startup recovery performed
```

Logs should include:

```text
root_scan_job_id
working_copy_scan_job_id
working_copy_id
logical_repository_id
worker_id
phase
status
```

---

# 10. Makefile-Based Development and Deployment Requirement

The project must use a Makefile for **development, local setup, build, database migration, testing, Docker orchestration, and deployment support**.

The Makefile must **not** become the runtime scan control system.

Runtime scan control must remain inside the application through:

```text
FastAPI endpoints
scan worker process
PostgreSQL job tables
agent tools
WebSocket progress
database-backed job state
```

The Makefile should be used to reliably start, stop, build, test, migrate, and deploy the application components. It may include limited diagnostic/developer convenience commands, but it should not replace the application’s runtime APIs or worker/job orchestration.

---

## 10.1 Correct Responsibility Split

### Makefile Responsibility

The Makefile is responsible for:

```text
developer setup
dependency installation
environment validation
database migrations
Docker Compose lifecycle
starting local web app
starting local worker process
running tests
running linters/formatters
building images
deployment packaging
deployment commands
developer diagnostics
```

### Runtime Application Responsibility

The runtime application is responsible for:

```text
starting scans
tracking scan jobs
claiming work
heartbeat
checkpointing
recovery
resuming scans
cancelling scans
reporting scan status
deduplicating commits
chat context
WebSocket progress
```

Do not implement runtime scan behavior primarily as Makefile targets.

---

## 10.2 Required Makefile Targets

Inspect the existing Makefile first. Preserve existing targets where possible.

### Help

```makefile
help
```

Running plain `make` should show available commands.

```makefile
.DEFAULT_GOAL := help
```

---

### Environment and Setup

```makefile
setup
```

Expected behavior:

```text
Install dependencies.
Create required folders.
Start required local services if needed.
Run migrations.
Prepare local development environment.
```

```makefile
install
```

Install Python dependencies only.

```makefile
env-check
```

Validate required environment variables are present.

Should check presence only, not print secrets:

```text
OPENAI_API_KEY
POSTGRES_HOST
POSTGRES_PORT
POSTGRES_USER
POSTGRES_PASSWORD
POSTGRES_DB
PRIMARY_PROJECT_ROOT
ADDITIONAL_PROJECT_ROOTS if configured
```

---

### Docker Lifecycle

```makefile
up
```

Start Docker services.

```makefile
down
```

Stop Docker services.

```makefile
restart
```

Restart Docker services.

```makefile
ps
```

Show Docker service status.

```makefile
logs
```

Show combined Docker logs.

```makefile
logs-db
```

Show database logs.

```makefile
logs-web
```

Show web app logs.

```makefile
logs-worker
```

Show scan worker logs.

---

### Local Development Runtime Entrypoints

These are allowed because they start services locally, but they should not encode business/runtime scan logic.

```makefile
web
```

Start FastAPI web app locally.

Example:

```makefile
web:
	uvicorn workassistant.main:app --reload --host 0.0.0.0 --port 8000
```

```makefile
worker
```

Start local scan worker process.

Example:

```makefile
worker:
	python -m workassistant.jobs.scan_worker
```

```makefile
dev
```

Start developer mode if the project already uses it.

This may start the CLI or the web app depending on the existing project convention. Preserve the existing behavior unless there is a strong reason to change it.

---

### Database and Migrations

```makefile
migrate
```

Run Alembic migrations.

```makefile
migrate-create MSG="description"
```

Create new Alembic migration.

```makefile
db-current
```

Show current migration revision.

```makefile
db-history
```

Show migration history.

```makefile
db-reset-dev
```

Development-only reset command.

This must be clearly marked as destructive and should not be used in production.

---

### Testing

```makefile
test
```

Run all tests.

```makefile
test-unit
```

Run unit tests.

```makefile
test-integration
```

Run integration tests.

```makefile
test-scan
```

Run scan-specific tests:

```text
root discovery
logical repo identity
working copy mapping
commit deduplication
checkpoint resume
worker heartbeat
startup recovery
chat context persistence
```

```makefile
coverage
```

Run tests with coverage.

---

### Code Quality

```makefile
lint
```

Run linter.

```makefile
format
```

Run formatter.

```makefile
typecheck
```

Run type checks if configured.

```makefile
check
```

Run the full local validation pipeline:

```text
env-check
lint
typecheck
test
```

---

### Build and Deployment

Add deployment-oriented targets appropriate to the project.

```makefile
build
```

Build application artifacts or Docker images.

```makefile
build-web
```

Build web app image if web is containerized.

```makefile
build-worker
```

Build scan worker image if worker is separate.

```makefile
deploy-dev
```

Deploy to development environment.

```makefile
deploy-staging
```

Deploy to staging environment if applicable.

```makefile
deploy-prod
```

Deploy to production environment if applicable.

Production deployment commands must be explicit and should not run accidentally.

Use guards or confirmations where needed.

---

## 10.3 Docker Compose Requirement

If Docker Compose is used, structure services separately:

```text
postgres
web
scan-worker
```

The scan worker should be independently restartable from the web app.

Example shape:

```yaml
services:
  db:
    image: postgres:...
    restart: unless-stopped

  web:
    build: .
    command: uvicorn workassistant.main:app --host 0.0.0.0 --port 8000
    restart: unless-stopped
    depends_on:
      - db

  scan-worker:
    build: .
    command: python -m workassistant.jobs.scan_worker
    restart: unless-stopped
    depends_on:
      - db
```

The Makefile may start these services using:

```makefile
up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f
```

---

## 10.4 What the Makefile Should Not Do

Do not make the Makefile the primary way to:

```text
create scan jobs
resume scan jobs
cancel scan jobs
track project scan state
deduplicate commits
maintain scan checkpoints
perform recovery logic
update chat context
```

Those must remain application features.

At most, Makefile may expose developer convenience diagnostics that call application CLI/API, but the actual logic must live in the application layer.

For example, this is acceptable as a developer helper:

```makefile
doctor:
	python -m workassistant.cli doctor
```

But this is not acceptable as core logic:

```makefile
scan-resume:
	# shell script directly manipulates job state
```

---

## 10.5 Expected Developer Workflow

Local developer workflow should look like:

```bash
make setup
make up
make migrate
make web
make worker
make test
make check
```

Deployment workflow should look like:

```bash
make build
make deploy-dev
```

or:

```bash
make build
make deploy-staging
```

Runtime scan lifecycle should be handled through:

```text
web UI
FastAPI API
agent tools
scan worker
database-backed jobs
```

not primarily through Makefile commands.

---

## 10.6 Acceptance Criteria for Makefile-Based Workflow

The implementation is acceptable only if:

1. Development setup is Makefile-based.
2. Docker lifecycle is Makefile-based.
3. Migration workflow is Makefile-based.
4. Test and quality checks are Makefile-based.
5. Build/deployment workflow is Makefile-based.
6. Runtime scan orchestration remains application-owned.
7. The scan worker is a real application process, not a Makefile loop.
8. Scan recovery is implemented in application code, not shell/Makefile logic.
9. README clearly documents the Makefile-based development/deployment workflow.
10. README clearly distinguishes Makefile operations from runtime scan operations.

---

# 11. Tests Required

Add tests for the following.

## Root Discovery

```text
- discovers multiple repos under root
- skips ignored folders
- detects new repo
- marks missing repo
- detects nested repo behavior
```

## Logical Repo Identity

```text
- normalizes SSH and HTTPS remotes to same identity
- creates path-based identity when no remote exists
- maps multiple folders to same logical_repository
```

## Commit Deduplication

```text
- folder A processes commits A/B/C
- folder B same repo different branch contains A/B/C/D/E
- scan folder B only processes D/E
```

## Resume

```text
- interrupted job leaves partial commit registry
- resume processes only unprocessed commits
- newly added commit after interruption is also processed
```

## Worker Health

```text
- running job with fresh heartbeat = actually_running
- running job with stale heartbeat = abandoned/stale
- old worker after startup recovery = abandoned/retry_pending
```

## Chat Context

```text
- after starting scan, conversation_state stores active_root_scan_job_id
- follow-up question "is it running?" resolves correct scan job
- follow-up "resume it" resumes correct scan job
```

---

# 12. Implementation Rules

1. Inspect existing code before editing.
2. Preserve existing functionality unless it directly conflicts with reliability.
3. Prefer small, reviewable commits/changes.
4. Do not remove existing tables blindly; migrate/evolve where possible.
5. Use Alembic migrations for database changes.
6. Use PostgreSQL transactions for job claiming.
7. Use row-level locking where needed.
8. Avoid in-memory source of truth for scan state.
9. Do not rely on WebSocket state for correctness.
10. Do not rely only on DB `status = running`; compute effective health.
11. Do not reprocess commits already processed for the same logical repository.
12. Keep scope limited to reliable repository scanning and scan-related chat context.
13. Use Makefile for development/deployment operations, not runtime scan orchestration.
14. Keep scan runtime logic inside application code.

---

# 13. Deliverables

Produce the following:

1. Architecture changes implemented in code.
2. Alembic migrations.
3. Updated models.
4. Updated scan job manager / project scan manager.
5. Worker registry and heartbeat mechanism.
6. Startup recovery routine.
7. Root structural discovery and reconciliation.
8. Logical repository / working copy mapping.
9. Commit deduplication across folders/branches.
10. Checkpointable per-working-copy scan.
11. Resume/retry/cancel tools or endpoints.
12. Chat `conversation_state` persistence.
13. Tests for major behavior.
14. Updated Makefile for development, setup, migration, test, Docker, build, and deployment support.
15. Updated README or docs explaining:
    - root scan vs working copy scan vs logical repo
    - scan status meanings
    - recovery behavior after Docker/server restart
    - how deduplication works across branches/folders
    - Makefile-based development/deployment workflow
    - distinction between Makefile operations and runtime scan operations

---


---

# UI Specification

The system must include a clear, practical UI for scan visibility, scan health, recovery, and project/repository understanding.

The UI should not be cosmetic-only. It must expose the new reliable backend model clearly enough that a user can understand:

```text
what root is being scanned
which working copies were discovered
which logical repositories they map to
which scan jobs are running
which scan jobs are stale/dead/abandoned
which jobs are resumable
which commits/files are still pending
what failed and why
```

The UI must be designed around the corrected model:

```text
Root Location
    ↓
Physical Working Copy
    ↓
Logical Repository
```

---

## Primary UI Areas

The web UI should include these main areas:

```text
1. Chat Panel
2. Scan Dashboard
3. Root Scan Detail View
4. Working Copy Detail View
5. Logical Repository Detail View
6. Worker / Process Health View
7. Logs / Diagnostics View
```

The existing chat UI may remain, but scan-related visibility should not depend only on chat messages.

---

## Chat Panel Requirements

The chat panel should continue to support natural language interaction, but it must show scan context clearly.

When a scan is started from chat, the UI should display:

```text
active root path
root_scan_job_id
current effective status
number of discovered working copies
number of child scan jobs
quick link/button to open scan dashboard/detail
```

For follow-up questions like:

```text
Is it still running?
What failed?
Resume it.
What is left?
```

the UI/agent must resolve “it” through durable `conversation_state`.

The chat UI should display tool results in structured cards where appropriate instead of long plain text.

Example scan status card:

```text
Root Scan: D:\Repos
Status: Running and physically active
Discovered working copies: 42
Completed: 21
Running: 2
Skipped unchanged: 14
Failed: 1
Abandoned/resumable: 1
Pending: 3
```

---

## Scan Dashboard

Add a dedicated scan dashboard.

Purpose:

```text
Show all recent root scans and their effective health.
```

Required columns:

```text
Root Path
Root Scan Job ID
Recorded Status
Effective Status
Started At
Last Heartbeat
Last Progress
Discovered Working Copies
Completed
Running
Failed
Abandoned
Pending
Actions
```

Effective status must be computed from health checks, not just database `status`.

Example effective statuses:

```text
Queued
Running and healthy
Running but no recent progress
Recorded running but worker dead
Abandoned and resumable
Completed
Completed with errors
Failed
Cancelled
```

Actions:

```text
View Details
Resume
Retry Failed
Cancel
Refresh
View Logs
```

Do not show unsafe actions if they do not apply.

For example:

```text
Completed job -> no Resume button
Running healthy job -> no Resume button
Abandoned resumable job -> show Resume
Failed retryable job -> show Retry
```

---

## Root Scan Detail View

The root scan detail view should show the full structural discovery and child job state.

Header:

```text
Root Path
Root Scan Job ID
Started At
Completed At
Recorded Status
Effective Status
Current Phase
Worker ID if applicable
Last Heartbeat
Last Progress
```

Summary cards:

```text
Discovered Working Copies
New Working Copies
Changed Working Copies
Unchanged Working Copies
Missing Working Copies
Queued Child Jobs
Running Child Jobs
Completed Child Jobs
Failed Child Jobs
Abandoned Child Jobs
Skipped Child Jobs
```

Child working-copy job table:

```text
Working Copy Path
Logical Repository
Branch
HEAD SHA
Scan Mode
Recorded Status
Effective Status
Phase
Progress
Last Heartbeat
Last Progress
Attempts
Error Summary
Actions
```

Actions per child job:

```text
View Working Copy
Resume
Retry
Cancel
View Logs
```

The table should support filtering by:

```text
status
effective status
logical repository
branch
scan mode
failed only
abandoned only
running only
```

---

## Working Copy Detail View

The working copy view should represent one physical folder.

Required information:

```text
Folder Path
Root Location
Logical Repository
Current Branch
Current HEAD SHA
Dirty State
Missing State
First Seen
Last Seen
Last Successful Scan
Last Successful HEAD
Current/Recent Scan Job
```

Show scan phases:

```text
metadata
branch_discovery
commit_discovery
commit_processing
file_discovery
file_indexing
finalize
```

Each phase should show:

```text
status
processed count
total count
last checkpoint
last error
```

Show pending work:

```text
pending commits
failed commits
pending files
failed files
```

If this working copy shares a logical repository with other folders, show:

```text
Other working copies of same repo:
- path
- branch
- HEAD
- last scan status
```

This is important for the case where multiple folders use the same repo but different branches.

---

## Logical Repository Detail View

The logical repository view should show repository-level deduplication.

Required information:

```text
Repository Name
Normalized Remote URL
Identity Source
Identity Confidence
First Seen
Last Seen
Number of Working Copies
Processed Commits
Pending Commits
Failed Commits
Total Commit Summaries
```

Working copies table:

```text
Folder Path
Root Location
Branch
HEAD SHA
Dirty State
Last Seen
Last Scan Status
```

Commit processing table:

```text
Commit SHA
Subject
Author
Commit Date
Summary Status
First Seen Working Copy
Processed At
Error Message
```

The UI must make it clear when a commit was skipped because it was already processed from another working copy.

Example message:

```text
Commit abc123 was skipped for D:\Repos\AutoBot-Feature because it was already processed for the same logical repository from D:\Repos\AutoBot-Main.
```

---

## Worker / Process Health View

Add a worker health view.

Purpose:

```text
Show whether scans are actually running physically, not merely recorded as running.
```

Required columns:

```text
Worker ID
Host Name
Process ID
Container ID
Started At
Last Heartbeat
Status
Current Job
Jobs Processed
```

Show stale/dead workers clearly.

Example statuses:

```text
Active
Stale heartbeat
Dead
Shutting down
Stopped
```

Add a section:

```text
Recorded Running Jobs With No Healthy Worker
```

This should show jobs that need recovery.

Columns:

```text
Job ID
Working Copy
Recorded Status
Assigned Worker
Last Job Heartbeat
Last Worker Heartbeat
Effective Status
Recommended Action
```

---

## Logs / Diagnostics View

Provide a simple diagnostics view for scan-related logs.

Filters:

```text
root_scan_job_id
working_copy_scan_job_id
working_copy_id
logical_repository_id
worker_id
status
phase
error only
```

Display:

```text
timestamp
level
event name
message
job ids
worker id
phase
status
```

This view should not replace log files, but should make troubleshooting easier from the web UI.

---

## UI Actions

The UI should call application APIs. It must not implement scan logic itself.

Required UI actions:

```text
Start Root Scan
View Scan Status
Refresh Scan Status
Resume Abandoned Root Scan
Resume Working Copy Scan
Retry Failed Working Copy Scan
Cancel Root Scan
Cancel Working Copy Scan
View Logs
View Working Copy
View Logical Repository
```

All actions should go through FastAPI endpoints or agent tools.

The UI should not directly manipulate the database.

---

## WebSocket / Live Updates

The scan dashboard and root scan detail view should update live using WebSocket where available.

However, WebSocket must not be treated as source of truth.

Rules:

```text
WebSocket is for live UI updates only.
Database-backed job state remains the source of truth.
If WebSocket disconnects, UI should show reconnecting state.
After reconnect, UI should refetch current scan status from API.
```

---

## Empty, Error, and Recovery States

The UI must explicitly handle:

```text
no scans yet
no working copies discovered
root path inaccessible
database unavailable
worker unavailable
scan recorded running but worker dead
scan abandoned and resumable
scan completed with failed child jobs
logical repo identity uncertain
working copy missing from disk
```

Example message:

```text
This scan was recorded as running, but its worker has not sent a heartbeat for 18 minutes. It is likely abandoned and can be resumed.
```

---

## Recommended UI Layout

Use a clean, operational dashboard style.

Suggested layout:

```text
Left sidebar:
- Chat
- Scan Dashboard
- Repositories
- Working Copies
- Workers
- Logs

Main area:
- dashboard/detail pages

Top status strip:
- database status
- active worker count
- running scans
- stale jobs
```

The UI should prioritize clarity over visual complexity.

---

## UI Acceptance Criteria

The UI work is acceptable only if:

1. A user can see all root scans and their effective status.
2. A user can open a root scan and see each working-copy scan job.
3. A user can distinguish DB-recorded status from effective physical health.
4. A user can see abandoned/resumable jobs.
5. A user can resume/retry/cancel from UI through application APIs.
6. A user can see which physical folders map to the same logical repository.
7. A user can see commit deduplication behavior across branches/folders.
8. A user can inspect worker health.
9. A user can inspect scan logs/diagnostics.
10. Chat follow-up questions remain connected to the active scan context.
11. WebSocket live updates refresh the UI but do not replace DB-backed status.
12. UI actions do not directly manipulate database state.


# 14. Final Expected Behavior

After implementation, the system should support this scenario:

```text
Root folder D:\Repos contains:

D:\Repos\AutoBot-Main      -> same remote, branch main
D:\Repos\AutoBot-Feature   -> same remote, branch feature/content-transfer
D:\Repos\AutoBot-Release   -> same remote, branch release/v2
D:\Repos\NewTool           -> different repo
```

When scanning the root:

```text
1. Structural discovery finds all four working copies.
2. AutoBot folders are mapped to one logical repository.
3. Each physical folder has its own working-copy scan job.
4. Commits already summarized from AutoBot-Main are skipped for AutoBot-Feature and AutoBot-Release.
5. Only branch-specific new commits are processed.
6. If the server restarts midway, startup recovery marks old running jobs as abandoned/retry_pending.
7. Resume processes only unfinished commits/files plus any newly added work.
8. User can ask “is it still running?” and the assistant answers using physical health, not only DB status.
9. User can ask “what is left?” and the assistant reports pending work per working copy and logical repository.
```

The goal is not more features. The goal is a highly functional, reliable, resumable, inspectable scanning system.
