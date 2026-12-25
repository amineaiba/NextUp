# AGENTS.md

This file provides guidance to Codex (Codex.ai/code) when working with code in this repository.

## Project state

The backend and the web app in `frontend/` work (roadmap steps 1 to 6), and nothing is online yet. `docs/roadmap.md` has the steps and their status.

Read `docs/architecture-essentials.md` first in a new session. `docs/architecture.md` is the full reference: the code as it is today, plus the rules we decided but did not build yet (section 6). These three files are gitignored (local only). In a git worktree, read them from the main checkout. `GLOSSARY.md` and `docs/adr/` are in git.

If a change goes against an ADR or section 6, raise it rather than silently diverging.

This is a **portfolio project** (final project for a scaling course, L1–L8). The value is not just working code — it's the growth story mapping each design decision to a scaling lesson (`docs/architecture.md` §7). Preserve that mapping.

## What it is

Multi-tenant virtual queue mini-SaaS. Businesses open virtual lines; clients scan a QR code and join by name (no code, no account), and see their place via polling. Staff call next, call someone out of order, mark no-show. The current code still joins by email: step 5 of the roadmap changes it.

## Architecture (as built — full detail in `docs/architecture.md`)

Layer-based FastAPI app, **async SQLAlchemy**, service layer holds all logic:

```
app/main.py
app/core/     config.py db.py exceptions.py logging.py
app/models/   SQLAlchemy tables
app/schemas/  Pydantic request/response
app/routers/  thin routes — call services, return schemas
app/services/ real logic, one module per concern
app/workers/  Celery tasks (not built yet — folder exists, empty)
tests/
```

**Hard rule:** routers never touch the DB directly. Router → service function → models → plain data → router wraps in schema. The atomic join logic lives in exactly one place (`joining_service.py`), callable from a route today and a retry job later.

## Frontend

`frontend/`: React, Vite, TypeScript strict, Tailwind 4. Structure and patterns: `frontend/README.md`.

```
src/app/       routes (every feature is lazy), shell, last-resort pages
src/api/       the only place that calls fetch, one file per concern, usePolling
src/ui/        small shared parts, no business logic
src/features/  one folder per part of the app: screens, their hooks, their words
src/styles/    design tokens and the font
```

- A feature never imports from another feature.
- Yellow (`signal`) means "this number is being called now". Never use it for anything else.
- Screen text says "line". Code says "queue".
- Before a commit, in `frontend/`: `npm run check`, `npm test`, `npm run build`.

## Critical correctness point (the L8 lesson — do not get wrong)

Giving a ticket number and a place on join **must be atomic**. Two clients joining the same second must never get the same ones. Use a single-statement update, no read-then-write:

```sql
UPDATE queues SET last_ticket = last_ticket + 1, last_place = last_place + 1
WHERE id = :queue_id RETURNING last_ticket, last_place;
```

*Giving* a number and place = strongly consistent. *Showing* the place while polling = eventual consistency is fine (few seconds lag harmless).

## Data model (full detail in `docs/architecture.md` §2)

`businesses → services → counters` and `services → queues → queue_entries`. `queue_entries.counter_id` set only once called. `queue_events` = append-only audit log, one row per state change, written by `event_service` in the same transaction as the change. The code still has one queue per day. Step 3 changes that (`docs/adr/0002`). All primary keys are UUID.

## Scope discipline (decided, not forgotten)

v1 excludes: appointments, client accounts/history, SMS, waiting time estimate, reports/dashboards on the log, payments, WebSockets (polling every 10–15s instead), caching, read replicas, load balancer. These are the documented growth path — add only when real load asks. Don't build them in early.

## Build order and status

See `docs/roadmap.md` for the 8 steps with their real status — update it there, not here, so it doesn't go stale twice.

The atomic join test in `tests/test_joining_service.py` comes first among tests.

## Stack notes

FastAPI + async SQLAlchemy + PostgreSQL + Celery/Redis. Env-var config via `app/core/config.py`. Dev venv: Python 3.12 via `uv` (matches CI). Commands (venv, docker db, migrations, seed, tests, run): `docs/architecture-essentials.md`.

## Git rules (hard rules, do not deviate)

- Never run `git commit` or `git push` without the user explicitly saying "go ahead" in that moment. Asking "want me to commit?" is fine; running it on assumed consent is not, even if approved earlier in the session.
- Commit messages: subject line only, no body/description, unless the user explicitly asks for one.
- Never add Codex/Anthropic as co-author or contributor. No `Co-Authored-By` trailer. The user is the sole author — this overrides the default commit template.
- Be extra cautious with destructive/dangerous git commands (`reset --hard`, force push, discarding checkouts, etc.) — confirm before running, beyond the usual default caution.

## Agent skills

### Issue tracker

Issues and specs live in GitHub Issues (`gh` CLI). See `docs/agents/issue-tracker.md`.

### Triage labels

The five default labels, names unchanged. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: one `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.
