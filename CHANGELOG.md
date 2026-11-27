# Changelog

All notable changes to SafeSpeak PES. Newest first. Dates are commit dates (IST).
Add an entry under **Unreleased** for every significant change, then move it under a dated heading
when it is committed.

## Unreleased

### Finalization (27 November 2026)
- Added persistent project documentation: `CLAUDE.md`, `PROJECT_CONTEXT.md`,
  `DEVELOPMENT_STATUS.md`, `CHANGELOG.md`. The project is recorded as functionally complete for its
  intended scope.
- `.gitignore`: `deliverables/` (personal reports, slides and lab files) is now local only.
- Assistant:
  - deterministic understanding of common Hinglish phrases and typos;
  - "when was it submitted?";
  - current escalation stage and next step;
  - general answers on TAT, escalation, submitting, tracking, priority, categories and human review,
    built from the live rule tables.
- Administrator intervention: the reassign form moved into a dialog opened from the
  "Escalation chain exhausted" alert. A hint appears when the session lacks the permission.
- Tests for the above: assistant conversation and scope tests, plus admin permission and
  detail-field tests.
- Local-only, not in git: `.claude/launch.json` preview configurations now use isolated database
  copies in `backend/.local/qa/` instead of an old session's temporary folder.

## 2026-11-03: `2f0f446` feat: admin intervention, assistant, profiles and responsive polish
SafeSpeak Assistant (database-only, RBAC-scoped), administrator intervention for exhausted
escalation chains, self-service profile with photo upload (migration `d4e8b1f27a90`), PES branding,
collapsible sidebar, responsive layout, ML-failure fallback to human review, one-command
start/stop scripts.

## 2026-10-07: `a5a8c3a` feat: complete Phase 2 ML pipeline and deployment integration
Reproducible v3 ML pipeline (10 candidates per task, 5 × 5 grouped CV, holdout, calibration,
thresholds), checksummed `ml/artifacts/v3/deployed.json`, evaluation reports and page.

## 2026-10-06: `e8bf932` test: keep the migrated schema in audit-trigger tests on PostgreSQL

## 2026-10-06: `22131ff` ci: publish pytest results as run summary and annotations

## 2026-10-06: `37cc94c` feat: Phase 1 (PostgreSQL, Docker stack and CI/CD)
PostgreSQL support (JSONB, indexes, append-only triggers, least-privilege role), Docker Compose
stack with nginx proxy, GitHub Actions CI, Codespaces dev container.

## 2026-10-06: `814847b` checkpoint: Friday upgrade
Pre-Phase-1 checkpoint (synthetic v2 model still the default).

## 2026-10-05: `86fa120` feat: complete Review-II grievance workflow

## 2026-10-03: `2091771` feat: add SafeSpeak project foundation

## 2026-10-03: `54dd9ba` Initial commit: add .gitignore and README
