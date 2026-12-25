# SafeSpeak PES: project context

Recovered and documented on 27 November 2026 from the repository, its documentation and git history,
so that any future session can continue without the earlier chat history.

## 1. Purpose

**SafeSpeak PES: Human-in-the-Loop Campus Concern Triage and Prioritization**, an MCA capstone project
(PES University).

- Students and staff submit campus concerns.
- A local machine-learning model suggests a **category**, a **priority** and a **confidence** score.
- An authorized human reviewer always makes the final decision.
- Every complaint gets a turnaround time (TAT) deadline. When the deadline is missed, the complaint
  escalates automatically up a configured authority chain.
- If the chain is exhausted, an administrator can reassign the complaint with a mandatory reason.
- Every action is written to an append-only audit trail.
- A built-in **SafeSpeak Assistant** answers status questions in plain language. It is deterministic,
  database-only, and uses no external AI.

## 2. Technology stack

| Layer | Technology (pinned versions) |
|---|---|
| Backend | Python 3.13 · FastAPI 0.142.2 · SQLAlchemy 2.1.3 · Alembic 1.20.0 · Pydantic 2.13 / pydantic-settings 2.15 · PyJWT 2.15.1 · bcrypt 5.0.0 · uvicorn 0.54 |
| Database | SQLite (local: `backend/safespeak_dev.db`) · PostgreSQL 17 (Docker/CI; psycopg 3.3.6) |
| ML | scikit-learn 1.9.1, numpy 2.5.3, scipy 1.18.1 and joblib 1.6.0 (all pinned to the versions the artifacts were saved with); linear text models (v3): category = `hybrid_classifier` (threshold 0.57), priority = `word_char_logistic` (sigmoid-calibrated, threshold 0.63) |
| Frontend | React 19.3 · Vite 8.3 · react-router-dom 7.18 · Tailwind CSS 4.3 · Recharts 3.10 · lucide-react. Light (default) and dark themes: a `.dark` class on `<html>`; the dark layer lives at the end of `src/styles/app.css` |
| Infra | Docker Compose (db → migrate → backend + frontend → nginx proxy) · GitHub Actions CI · Codespaces dev container |
| Tests | pytest 9 (+ httpx2 for FastAPI's TestClient) |

## 3. Architecture

```
Browser: React SPA (JWT in sessionStorage, Authorization: Bearer)
   │  /api/v1/*
   ▼
Vite dev proxy (local)  or  nginx reverse proxy (Docker: CSP, rate limits, one URL :8080)
   ▼
FastAPI app (backend/app/main.py)
   api/v1 routers ─► services (business logic) ─► models (SQLAlchemy) ─► SQLite / PostgreSQL
                         │
                         ├─ triage_service ◄── ml/artifacts/v3 (deployed.json, checksummed, load-only)
                         ├─ routing_service, tat_service
                         ├─ tat_monitor (asyncio background loop inside the API process)
                         └─ assistant_service (rule-based NLU, scoped DB queries)
```

### Complaint lifecycle

1. **Submit** (`complaint_service.submit`). `triage_service.predict` returns a calibrated category and
   priority. The complaint needs human review when either confidence is below its threshold, or when
   the priority is High/Critical. If the model is unavailable, keyword labels are used and the
   complaint always goes to review.
2. **Route** (`routing_service`) to the first available authority in the category's escalation chain:
   - complainant department → higher authority → institution;
   - category-specific chains exist, for example Safety and Infrastructure.
3. **Deadline** (`tat_service.resolve_rule`): the most specific TAT rule sets the review or resolution
   deadline.
4. **Review** (`POST /concerns/{id}/review`): accept, override category/priority, reroute, or resolve.
   The human decision is stored separately from the AI output. A corrected category re-routes the
   complaint by the new category's chain, during review and after assignment.
5. **Escalate**: the TAT monitor (default every 60 s) escalates overdue complaints to the next level.
   When no level is left, it flags `breached_at_top` ("escalation chain exhausted").
6. **Administrator intervention** (`POST /concerns/{id}/admin-reassign`) for exhausted complaints:
   - a new authority plus a mandatory reason;
   - the new deadline comes from the TAT rules;
   - an optimistic-concurrency check on the current assignee.
7. **Audit**: every step writes `complaint_events` (append-only).

### Roles

`student`, `teaching_staff`, `non_teaching_staff`, `department_authority`, `higher_authority`,
`viewer`, `admin`. The permission matrix is in `backend/app/core/permissions.py`. There is no public
sign-up: accounts come from the seed (`python -m seed.demo_users`), and their passwords are written
to the git-ignored `backend/demo_credentials.local.txt`.

### API (all under `/api/v1`)

| Area | Endpoints |
|---|---|
| Health | `GET /health` |
| Auth | `POST /auth/login`, `GET /auth/me` |
| Admin | `GET /admin/users` |
| Concerns: submit, list, queue | `POST /concerns`, `GET /concerns`, `/concerns/mine`, `/concerns/queue`, `/concerns/pending-triage` |
| Concerns: single complaint | `GET /concerns/{id}`, `GET /concerns/{id}/reroute-targets`, `POST /concerns/{id}/review` |
| Concerns: escalation | `POST /concerns/escalate-overdue`, `POST /concerns/{id}/simulate_breach` (demo mode only) |
| Concerns: admin intervention | `GET /concerns/{id}/intervention-options`, `POST /concerns/{id}/admin-reassign` |
| Insights | `GET /analytics/overview`, `/notifications`, `/research/evaluation`, `/system/automation`, `/system/rules`, `POST /system/automation/run` |
| Assistant | `POST /assistant/messages` |
| Profile | `GET`/`PATCH /profile`, `GET`/`PUT`/`DELETE /profile/photo` |

Interactive docs: http://127.0.0.1:8001/docs when started with `start-safespeak.ps1`.

### Data model

| Table | Holds |
|---|---|
| `departments` | Kind is ACADEMIC or OFFICE |
| `users` | Role, department, authority level, profile fields and photo |
| `complaints` | `SSP-YYYY-NNNNNN` code, status, assignee, escalation level, deadlines, `breached_at_top` |
| `ai_predictions` | One per complaint; append-only |
| `complaint_events` | The audit trail; append-only |
| `id_counters` | Per-year counters for complaint codes |
| `tat_rules` | Deadline rules |
| `escalation_rules` | Escalation chains |

There are 6 Alembic migrations; the head is `d4e8b1f27a90`.

## 4. Directory structure

```
backend/          FastAPI app
  app/api/v1/     routers: auth, concerns, admin, insights, assistant, profile, health
  app/core/       config, security (JWT/bcrypt), permissions, taxonomy, time utils
  app/services/   complaint, triage, routing, tat, tat_monitor, assistant, analytics, audit, profile, ...
  app/models/     SQLAlchemy models
  alembic/        migrations
  seed/           departments, demo users, TAT/escalation rules
  scripts/        demo_flow.py, list_complaints.py, show_complaint.py (read-only evidence)
  tests/          pytest suite (424 tests)
  safespeak_dev.db  local demo database (git-ignored; DO NOT MODIFY)
frontend/         React + Vite SPA
  src/pages/      dashboards (complainant, reviewer, admin), complaints, assistant, profile, research, automation, status, login
  src/components/ shared UI, assistant widget, admin reassign dialog, charts, audit timeline
  src/api/        fetch wrappers per area
  src/auth/       AuthContext (sessionStorage token), RequireAuth, roles
  src/theme/      ThemeContext (light default / dark, saved in localStorage "safespeak.theme")
  public/theme-init.js  applies a saved dark theme before first paint (external: CSP script-src 'self')
ml/               dataset (600 synthetic records), safespeak_ml pipeline, artifacts v1–v3, reports
docs/             architecture, security, docker, ci-cd, deployment, ML evaluation, assistant, admin intervention, demos, roadmap
deploy/           nginx proxy configs, PostgreSQL role scripts
scripts/          generate_env.py, smoke_test.py, ci_test_report.py, backup_sqlite.ps1
.github/workflows ci.yml (tests, build, Docker, smoke), ml-training.yml (manual)
start-safespeak.ps1 / stop-safespeak.ps1   one-command local start/stop (Windows)
deliverables/     personal reports and slides (git-ignored, local only)
```

## 5. Configuration

`backend/.env` (git-ignored; template `backend/.env.example`):

| Variable | Notes |
|---|---|
| `JWT_SECRET_KEY` | **Required**, at least 32 characters |
| `ALLOWED_EMAIL_DOMAINS` | Sign-in returns 503 when empty |
| `DATABASE_URL` | A relative SQLite path is anchored to `backend/` |
| `CORS_ORIGINS` | Browser origins allowed to call the API |
| `DISPLAY_TIMEZONE` | Display timezone and the year in complaint IDs |
| `DEMO_MODE` | Enables the breach-simulation endpoint; refused in production |
| `TAT_MONITOR_ENABLED`, `TAT_MONITOR_INTERVAL_SECONDS` | Automatic escalation loop |
| `MEDIA_DIR` | Profile photo storage |
| Model and threshold overrides | Optional |

`frontend/.env.local` (git-ignored) sets `SAFESPEAK_API_URL`, the Vite proxy target (default
`http://127.0.0.1:8001`). For Docker, `scripts/generate_env.py` writes the root `.env` with random
PostgreSQL passwords.

There are no external services: no LLM, email, cloud or payment API keys.

## 6. ML summary

- The dataset is a 600-record synthetic/controlled set (AI-generated complaints and paraphrases), not
  real student data.
- The v3 pipeline compares 10 candidates per task with 5 × 5 grouped cross-validation, applies a
  pre-declared selection rule, calibrates confidences, sets per-task thresholds and reports a
  120-record holdout once.
- The results and their limitations are in `docs/ml_evaluation.md` and `ml/reports/v3/`. The v1/v2
  artifacts are kept as legacy.
