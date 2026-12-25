# Changelog

All notable changes to SafeSpeak PES. Newest first. Dates are commit dates (IST).
Add an entry under **Unreleased** for every significant change, then move it under a dated heading
when it is committed.

## Unreleased

### Free online deployment package (25 December 2026)
- `deploy/render/` (one container: nginx, API, ML models, TAT monitor, React build) and `render.yaml` for a free
  Render web service with a free Aiven PostgreSQL database. No application code changed.
- First start: migrations, sample rules, demo accounts with separate visitor and staff passwords, and five
  synthetic complaints. Later starts change nothing.
- CI job "Online demo image" runs it with the free plan's 512 MB RAM and 0.1 CPU.
- `scripts/smoke_test.py` accepts a separate `STAFF_PASSWORD`. Steps and limits: `docs/deployment.md`.

### Stabilisation: two review-stage bugs fixed (25 December 2026)
- **New deadlines after an exhausted chain are monitored.** The TAT monitor skips complaints flagged
  `breached_at_top`, and only the administrator's reassignment cleared that flag. After accept, override,
  reroute or a recalculated deadline, the new deadline was therefore never watched.
  - Rule: "exhausted" means the *current* deadline was missed at the last step. `_set_deadline` clears the
    flag whenever the deadline it sets is in the future. If that one is missed too, the complaint is flagged
    again and returns to the administrator.
  - The audit trail records the flag before and after each assignment or deadline change.
- **During review, a category with a shorter chain is accepted** (it was refused with a 503). The complaint
  keeps its step if the new chain has it, otherwise it goes to the chain's highest available step. It never
  goes to a lower authority than the current one: a higher step is used if the same step ranks lower (the
  Director keeps a Safety complaint corrected to another category), and if there is none the change is
  refused and nothing is saved. The audit entry
  gives both steps and the reason. Review and post-review overrides now share this rule
  (`_route_for_category`), which also closes a gap in the first override fix below.
- **Regression tests**: 14 in `tests/test_review_stage_escalation.py`.
- No change to TAT rules, escalation chains, permissions, database schema or existing records.

### Stabilisation: two confirmed bugs fixed (25 December 2026)
- **Category override of an already assigned complaint now re-routes it.** Before, only the deadline
  was recalculated and the complaint stayed with the authority of the old category.
  - It goes to the authority of the new category's chain at the current escalation step, so an escalated
    complaint is not sent back to step 1. If the new chain is shorter, its highest available step is used.
  - A new authority gets a fresh allowance and the complaint is monitored again, even if the old chain was
    exhausted. If the authority stays the same, the clock keeps running.
  - The audit trail records an `assigned` event (both authorities, both deadlines, routing rule), so the new
    authority and the complainant are notified. If nobody is available, nothing is saved (503).
  - Code: `complaint_service._reroute_for_new_category`, `routing_service.highest_available`.
- **Dialogs keep the keyboard focus during background refreshes.** The shared `Modal` (`ui.jsx`) moved the
  focus to the dialog whenever the page re-rendered, which interrupted typing in "Reassign complaint". It
  also protects the review confirmation dialog. No visual change.
- **Regression tests**: 10 backend tests (`tests/test_assigned_override_routing.py`) and 4 dialog tests
  (`frontend/tests/modal.test.js`, `npm test`, Node's built-in runner, no new dependency). CI runs `npm test`.
- **`.gitignore`**: Git bundles, database dumps, archives, private-key files and project copies are ignored.
- **Housekeeping**: a backup copy of the project and a Git bundle were moved out of the repository folder.
- **Docs**: status, roadmap, context, workflow and CI documents updated.

## 2026-11-27: `53d3db3` feat: dark/light theme and pre-deployment fixes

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
