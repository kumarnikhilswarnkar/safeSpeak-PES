# SafeSpeak PES: development status

Last updated: **27 November 2026**, branch `final-architecture`.

## Overall status

**The project is functionally complete according to the owner's intended scope** (MCA capstone).
It is now in the **finalization and maintenance** stage. No further features are required.
The items under "Optional future work" are ideas only, **not pending requirements**.

## Verification on 27 November 2026

| Check | Result |
|---|---|
| Backend test suite (`pytest`, SQLite) | **411 passed, 13 skipped** (the skipped tests are PostgreSQL-only and run in GitHub Actions CI) |
| Frontend production build (`npm run build`) | **Succeeded** |
| Backend start (isolated DB copy) | Healthy: database ok, triage model `hybrid_classifier+word_char_logistic:v3` loaded, demo mode on |
| Frontend start | Login page renders; no console errors; `/api` proxy works |
| Unauthenticated access | `GET /auth/me` → 401; wrong credentials → 401 |
| Demo database `backend/safespeak_dev.db` | Unchanged (SHA-256 identical before and after verification) |
| Secrets in git | None tracked. The live JWT secret and the demo passwords never appear in git history |
| Signed-in UI walkthrough | Not performed by the assistant (demo credentials not read); covered by the API tests |
| Docker / PostgreSQL stack | Not run locally (Docker not installed); verified in CI per `docs/ci-cd.md` |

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
- PES branding, a responsive layout (375 / 768 / 1280 px), and a collapsible sidebar.
- Reproducible ML pipeline v3 with checksummed deployment.
- PostgreSQL support, Docker Compose stack, GitHub Actions CI, Codespaces dev container.
- One-command local start and stop on Windows.

## Work committed in this finalization (pending owner approval)

The uncommitted changes found on 27 Nov 2026, which this finalization commit covers, belong to the
in-scope assistant and admin-intervention features:

- **`backend/app/services/assistant_service.py`**:
  - Hinglish and typo normalisation;
  - "when was it submitted";
  - current escalation stage;
  - general TAT/escalation/how-to answers.
- **Assistant and admin-intervention tests.**
- **`AdminInterventionPanel.jsx`**: the reassign UI becomes a dialog opened from the "Escalation
  chain exhausted" alert on the complaint page.
- **Matching docs**: `docs/assistant.md`, `docs/admin_intervention.md`.

## Known issues (reported, not fixed: fixes need owner approval)

Verified = confirmed by reading the code. Suspected = inferred, not reproduced.

| # | Issue | Where | Status | Impact |
|---|---|---|---|---|
| 1 | Profile photos are blocked by the Content-Security-Policy in the Docker/nginx stack: `img-src` lacks `blob:` | `deploy/nginx/default.conf:19`, `tls.conf:32`; `frontend/src/components/Avatar.jsx:36` | Verified | Docker only; works in local dev |
| 2 | The assistant answers "how do I check the status of my complaint" / "how can I see my queue" with the general guide instead of the status or queue (general topics are matched first) | `backend/app/services/assistant_service.py` (~line 890) | Verified | Minor |
| 3 | The assistant repeats escalation sentences when a complaint has no escalation history | `assistant_service.py` (~lines 465–471) | Verified | Cosmetic |
| 4 | numpy, scipy and joblib are not pinned. The model files were saved with numpy 2.5.3, scipy 1.18.1 and joblib 1.6.0, so a fresh install or Docker build could pull versions that cannot load them | `backend/requirements.txt` | Verified | Risk for fresh installs; the local venv is correct |
| 5 | A category override after triage does not re-route; reroute and admin reassign keep the old escalation level | `complaint_service.py` (~458–483, 746–751) | Suspected | Edge case |
| 6 | Notifications look only at the last 500 events system-wide | `analytics_service.py` (~164–185) | Suspected | Scale only |
| 7 | The reassign dialog may lose focus or close during the page's 15–20 s auto-refresh | `ComplaintDetailPage.jsx`, `components/ui.jsx` Modal | Suspected | Minor UX |
| 8 | `IN_PROGRESS` and `CLOSED` statuses exist in the model but no action sets them | `complaint_service.py` | Verified | By design for this scope |
| 9 | Some older docs are stale: they call the chatbot, PostgreSQL and Docker "not implemented", or say "SQLite only" / "no scheduler" | `docs/progress.md`, `docs/FRIDAY_DEMO.md`, `docs/REVIEW_II_CHECKLIST.md` | Verified | Documentation only |
| 10 | The component file is named `AdminInterventionPanel.jsx` but exports `AdminReassignDialog` | `frontend/src/components/` | Verified | Naming only |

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
