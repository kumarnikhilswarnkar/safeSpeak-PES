# CLAUDE.md: instructions for AI assistants working on SafeSpeak PES

Read this file first, then `PROJECT_CONTEXT.md` (what the system is) and `DEVELOPMENT_STATUS.md`
(where it stands). Record every significant change in `CHANGELOG.md`.

## Project stage: stable baseline, maintained on request

SafeSpeak PES is an MCA capstone project that is **functionally complete for its intended scope**.
The committed version on `final-architecture` is a **stable development baseline, not a frozen
project**. The owner may request modifications, bug fixes, improvements and testing at any time.

- Work only on what the owner requests. Do **not** independently add features, implement roadmap
  items, redesign the UI or change the architecture.
- Preserve existing functionality unless the owner explicitly asks to change it.
- **Explain a proposed change** (what, why, which files, risks) **before implementing it**, then run
  the relevant tests afterwards and update the documentation.
- Bugs noticed in passing: report them (file, line, impact) and wait for approval before fixing.
- Do **not** change the technology stack, dependency versions, ML models/artifacts, authentication,
  database schema or migrations unless explicitly approved.
- Items in `docs/ROADMAP.md` and the "Optional future work" list in `DEVELOPMENT_STATUS.md` are
  optional ideas, **not pending requirements**.

## Rules of engagement

1. Ask before installing dependencies, running commands that change system state, or creating,
   modifying or deleting project files. Read-only analysis is always fine.
2. Never commit, push or merge without explicit approval. Work on branch `final-architecture`;
   never merge into `main` without permission. Show the exact file list before committing.
3. Never touch `backend/safespeak_dev.db` (the demo database with the presentation records).
   Test against a copy in `backend/.local/qa/` (git-ignored). The automatic TAT monitor writes
   escalations into whatever database the API uses, so even "just starting the app" changes data.
4. Never print or commit secrets: `backend/.env`, `frontend/.env.local`,
   `backend/demo_credentials.local.txt`, anything under `deliverables/`, `backups/`, `.local/`.
5. Stay inside this project folder. Do not read unrelated personal files.
6. Make a backup before risky operations (full copy outside the repo plus `git bundle --all`).
7. Keep `PROJECT_CONTEXT.md`, `DEVELOPMENT_STATUS.md` and `CHANGELOG.md` up to date after
   significant changes.

## Commands (Windows, from the repository root)

| Purpose | Command |
|---|---|
| Start everything (backend :8001, frontend :5173) on the real demo DB | `powershell -ExecutionPolicy Bypass -File .\start-safespeak.ps1` |
| Stop | `powershell -ExecutionPolicy Bypass -File .\stop-safespeak.ps1` |
| Backend tests (isolated temp SQLite per test; never touches the demo DB) | `cd backend; .venv\Scripts\python -m pytest -p no:cacheprovider` |
| Frontend production build | `cd frontend; npm run build` |
| Frontend dialog tests (Node's built-in runner) | `cd frontend; npm test` |
| Isolated preview (Claude desktop app) | `.claude/launch.json` configs `backend`/`frontend` (ports 8001/5174, DB `backend/.local/qa/demo_run.db`) and `backend-qa`/`frontend-qa` (8002/5175, **synthetic** DB `backend/.local/qa/safespeak_qa.db`, TAT monitor on every 20 s). Port 8001 clashes with `start-safespeak.ps1`, so prefer the `-qa` pair |
| Build a fresh synthetic QA DB (never touches the demo DB) | from `backend/`: set `DATABASE_URL=sqlite:///.local/qa/safespeak_qa.db`, `DEMO_PASSWORD=<generated test value>`, `DEMO_CREDENTIALS_FILE=<abs path>/.local/qa/qa_credentials.local.txt`, then `alembic upgrade head`, `python -m seed.base_data`, `python -m seed.demo_users`; submit sample complaints through the API |
| Docker stack (needs Docker Desktop) | `python scripts/generate_env.py --if-missing` then `docker compose up --build` → http://localhost:8080 |

Always use `backend\.venv\Scripts\python` (Python 3.13.7). The joblib model files require
scikit-learn 1.9.1 (pinned); a different interpreter may refuse to load the model.

Expected results (25 Dec 2026, after the stabilisation fixes): **438 passed, 13 skipped** (the skips are
PostgreSQL-only tests that run in CI); `npm test` 4 passed; `npm run build` succeeds.

## Architecture conventions

- Backend layering: `app/api/v1/*` (thin FastAPI routers) → `app/services/*` (all business logic)
  → `app/models/*` (SQLAlchemy 2). Routers do not contain workflow logic.
- Authorization is server-side: permissions in `app/core/permissions.py`, complaint visibility in
  `complaint_service.can_view`. Out-of-scope complaints return the same 404 as missing ones.
  Frontend guards are cosmetic only.
- `complaint_events` and `ai_predictions` are append-only (ORM guard plus PostgreSQL triggers).
  Never update or delete them.
- Schema changes only through Alembic migrations in `backend/alembic/versions/`.
- The backend only **loads** the model named in `ml/artifacts/v3/deployed.json` (checksummed);
  it never trains. Training lives in `ml/` with its own venv (`ml/.venv-ml`).
- No external AI/LLM services. The assistant is deterministic and answers only from the database.
- Times are stored in UTC and displayed in `DISPLAY_TIMEZONE` (Asia/Kolkata).
- Frontend: React 19 function components, Tailwind v4 tokens in `src/styles/app.css`, shared
  primitives in `src/components/ui.jsx`, API calls only through `src/api/*.js`.
- Themes: light is the default and must stay visually unchanged. Dark mode is the `.dark` class on
  `<html>` (ThemeContext + `public/theme-init.js`). All dark styling lives in the dark layer at the end
  of `app.css`: slate and status tints are remapped by CSS variable; white surfaces and brand tints are
  overridden by class. When adding a new colour class (for example `bg-white/80` or `text-brand-700`)
  or a hard-coded colour, check it in dark mode and add the override there. Do not sprinkle `dark:`
  variants unless a one-off needs it. Never put inline `<script>` in `index.html`: the CSP forbids it.
- Tests: pytest in `backend/tests/`; each test gets its own temporary SQLite database.

## Accounts and environment

No Anthropic/Claude or other API keys are used anywhere. Nothing depends on a particular
Claude account. GitHub remote: `origin` → `kumarnikhilswarnkar/safeSpeak-PES`.
