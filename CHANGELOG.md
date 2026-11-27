# Changelog

All notable changes to SafeSpeak PES. Newest first. Dates are commit dates (IST).
Add an entry under **Unreleased** for every significant change, then move it under a dated heading
when it is committed.

## Unreleased

### Dark mode and pre-deployment fixes (27 November 2026)
- **Dark mode / light mode**:
  - A sun/moon toggle in the header of every signed-in page and on the login page.
  - The choice is remembered in `localStorage` (`safespeak.theme`). Light stays the default and the OS
    setting is not followed.
  - `public/theme-init.js` applies a saved dark theme before the first paint, so there is no flash. It is
    an external file because the CSP allows only `script-src 'self'`.
  - Implemented as one `.dark` layer in `styles/app.css`: it remaps Tailwind's slate scale and the light
    status tints through CSS variables, plus class overrides for white surfaces and brand tints.
  - Charts, the confusion matrix and the wordmark use CSS variables whose fallbacks are the old light values.
  - The compiled light-mode CSS is unchanged: 0 existing declarations removed or altered.
  - New files: `src/theme/ThemeContext.jsx`, `src/components/ThemeToggle.jsx`, `public/theme-init.js`.
- **nginx CSP**: `img-src` now allows `blob:`, so profile photos display behind the Docker proxy
  (`deploy/nginx/default.conf`, `tls.conf`).
- **Dependencies**: pinned `numpy==2.5.3`, `scipy==1.18.1` and `joblib==1.6.0`, the versions the model
  files were saved with. These match the existing virtual environment, so nothing reinstalls locally.
- **Assistant**:
  - "how can I see my queue" now shows the authority's queue instead of the complainant's tracking guide.
  - The "not escalated" answer no longer repeats the current step and the automatic-escalation sentence.
  - 3 new tests cover both changes.
- **Docs**:
  - `docs/security.md` now lists the optional phone number and profile photo.
  - Historical-snapshot notes were added to `docs/progress.md`, `FRIDAY_DEMO.md` and
    `REVIEW_II_CHECKLIST.md`.
  - The four context documents are updated.

## 2026-11-27: `79ed1cc` ui: remove PES University logo from login card and header

### UI cleanup: PES University logo removed (27 November 2026)
- Removed the PES University logo (emblem and "PES UNIVERSITY" lettering) from the login card and
  from the desktop header of signed-in pages. Nothing replaces it.
- Login card: the "Grievance portal" label is now a single left-aligned line above the divider, so
  no gap is left behind.
- Deleted the now-unused `frontend/src/components/PesLogo.jsx` and
  `frontend/src/assets/brand/pes-university-logo.png` (recoverable from git history).
- Unchanged: the SafeSpeak shield wordmark, the campus photo background, the "PES University,
  Bengaluru · MCA Capstone" footer text, colours, typography, backend and functionality.
- Verified: the login page at 375 / 768 / 1280 px with no horizontal overflow; `npm run build`
  succeeds.

## 2026-11-27: `c777d40` Finalize SafeSpeak PES project and development documentation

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
