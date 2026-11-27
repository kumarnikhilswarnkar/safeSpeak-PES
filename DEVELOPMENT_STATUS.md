# SafeSpeak PES: development status

Last updated: **27 November 2026**, branch `final-architecture`.

## Overall status

**The project is functionally complete according to the owner's intended scope** (MCA capstone).
It is now in the **finalization and maintenance** stage. No further features are required.
The items under "Optional future work" are ideas only, **not pending requirements**.

## Verification on 27 November 2026 (after dark mode and the pre-deployment fixes)

All checks used a **synthetic QA database** (`backend/.local/qa/safespeak_qa.db`, git-ignored),
created with migrations, base data, demo accounts with a generated test password, and sample
complaints submitted through the API. The demo database `backend/safespeak_dev.db` was never used
for testing. The owner's own app (`start-safespeak.ps1`) was running on it at the time.

| Check | Result |
|---|---|
| Backend test suite (`pytest`, SQLite) | **414 passed, 13 skipped**. The skipped tests are PostgreSQL-only and run in GitHub Actions |
| Frontend production build | **Succeeded** |
| Light theme unchanged | Compiled CSS compared with the previous build: **0 existing declarations removed or changed**. The added rules are under `.dark`, except 6 for the new login-page toggle |
| ML model loading and predictions | `hybrid_classifier+word_char_logistic:v3` loaded; calibrated category and priority confidences on new complaints |
| End-to-end API checks (QA) | **26/26 passed**. Covered: login for every role, inactive and wrong-password refusal, 401 without a token, submission → triage → routing with a deadline, out-of-scope 404, viewer 403 on submit, admin-only demo endpoint, automatic TAT monitor escalation with no manual trigger, chain exhaustion, admin reassignment plus the stale-attempt 409, assistant scope and the two fixes, photo upload/serve, non-image upload 415 |
| Dark mode (all roles) | Student, teaching, authority (review queue, review dialog), admin (dashboard charts), viewer, assistant, profile, automation, AI evaluation (charts, confusion matrix), notifications, dialogs, login page. An automated contrast audit found no dark-only text below 3:1; the only flags are white text on the orange accent badge and button, which are identical in light mode |
| Responsive | 375, 768 and 1280 px in dark mode with no horizontal overflow; toggle reachable in every header |
| No flicker / persistence | `theme-init.js` runs before the app bundle in the production `index.html`; the theme survives reloads; switching back to light restores the default exactly |
| Profile photo under the real CSP | Production build served with the exact header from `deploy/nginx/default.conf`. **Old policy: photos blocked** (console CSP errors). **New policy: photos load**; `theme-init.js` also works under `script-src 'self'` |
| Secrets in git | None tracked; the live JWT secret and the demo passwords never appear in history |
| Docker / PostgreSQL | Docker is not installed on the development laptop. Verified by GitHub Actions: CI passed on `c777d40`; the new commit needs a push to run CI |

## Completed features (in scope)

- Sign-in with JWT, bcrypt passwords, and role-based access control across 7 roles, enforced on the
  server with complaint-level scope.
- Complaint submission with `SSP-YYYY-NNNNNN` IDs.
- AI triage (category, priority, confidence) with per-task thresholds and human-review rules, plus a
  keyword fallback when the model is unavailable.
- Category-specific routing chains with TAT deadlines (original and current), due-soon and overdue
  states.
- Reviewer actions: accept, override, reroute, resolve. The human decision is stored separately from
  the AI output.
- Automatic TAT monitor and escalation, an exhausted-chain flag, and manual "run now".
- Administrator intervention: reassign exhausted complaints with a mandatory reason and a
  rule-derived deadline.
- Append-only audit trail and an audit timeline UI.
- Role dashboards, analytics, notifications, AI analysis card, AI evaluation (research) page,
  automation/status pages.
- SafeSpeak Assistant (database-only, RBAC-scoped): status, deadline, authority, escalation stage,
  timeline, review/decision, summary, paging, general TAT/escalation/how-to answers, Hinglish
  phrases and typo tolerance.
- Self-service profile with photo upload.
- **Light and dark themes** with a sun/moon toggle, remembered per browser, no flicker.
- SafeSpeak branding (the PES University logo was removed on request), a responsive layout
  (375 / 768 / 1280 px), and a collapsible sidebar.
- Reproducible ML pipeline v3 with checksummed deployment; ML libraries pinned.
- PostgreSQL support, Docker Compose stack, GitHub Actions CI, Codespaces dev container.
- One-command local start and stop on Windows.

## Remaining before public deployment

- Choose the hosting platform (zero-cost requirement); then write the platform-specific demo
  configuration. Demo accounts need `ENVIRONMENT=development` with `DEMO_MODE=false`, because production
  mode refuses demo accounts and `.test` addresses. Set up HTTPS for that platform.
- Seed a separate synthetic demo database on the server, with a random password for each account.
  Keep the admin and higher-authority accounts private.

## Known issues (reported, not fixed: fixes need owner approval)

Verified = confirmed by reading or running the code. Suspected = inferred, not reproduced.

| # | Issue | Where | Status | Impact |
|---|---|---|---|---|
| 1 | A category override after triage does not re-route; reroute and admin reassign keep the old escalation level | `complaint_service.py` (~458–483, 746–751) | Suspected | Edge case |
| 2 | Notifications look only at the last 500 events system-wide | `analytics_service.py` (~164–185) | Suspected | Scale only |
| 3 | The reassign dialog may lose focus or close during the page's 15–20 s auto-refresh | `ComplaintDetailPage.jsx`, `components/ui.jsx` Modal | Suspected; not reproduced | Minor UX |
| 4 | `IN_PROGRESS` and `CLOSED` statuses exist in the model but no action sets them | `complaint_service.py` | Verified | By design for this scope |
| 5 | The component file is named `AdminInterventionPanel.jsx` but exports `AdminReassignDialog` | `frontend/src/components/` | Verified | Naming only |
| 6 | White text on the orange accent (badge count, "New complaint" button) has 2.76:1 contrast in both themes | `app.css` `.btn-accent`, `NotificationBell.jsx` | Verified | Existing branding; unchanged |

Fixed on 27 Nov 2026:
- The CSP blocked profile photos.
- The assistant queue misroute and its duplicated escalation sentence.
- The ML library pins.
- Stale docs, now marked as historical snapshots.

The audit also suggested that "how do I check the status of my complaint" was misrouted. Re-testing
showed it is the intended how-to answer, so it was left unchanged.

Security notes (accepted for a prototype, documented in `docs/security.md`):

- The JWT is kept in `sessionStorage`.
- Login rate limiting exists only at the nginx proxy (Docker), not in the app itself.
- Uploaded photos keep their EXIF metadata.
- `/health` is public.

## Optional future work (not required)

These are listed in `docs/ROADMAP.md` as ideas only:

- Admin screens to edit rules and users.
- `IN_PROGRESS` / `CLOSED` transitions.
- SSO, refresh tokens, password reset.
- Anonymous complaints.
- Email/SMS notifications.
- Frontend tests.
- HTTPS production deployment and image publishing.
- Real (consented) training data.
