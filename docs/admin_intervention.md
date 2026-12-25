# Administrator intervention (exhausted escalation chain)

When an open complaint misses its deadline at the **last step** of its configured escalation
chain, the TAT monitor marks it `breached_at_top` ("Chain exhausted"). No further automatic
escalation is possible, so an administrator decides who handles it next.

Code: `complaint_service.intervention_options` / `admin_reassign`
(`backend/app/services/complaint_service.py`), endpoints in `backend/app/api/v1/concerns.py`,
UI `frontend/src/components/AdminInterventionPanel.jsx` (shown on the complaint page).
Tests: `backend/tests/test_admin_intervention.py`.

## Workflow

1. The administrator dashboard lists exhausted complaints ("need administrator attention").
2. On the complaint page the administrator sees the full case (description, AI recommendation,
   human decisions, audit trail, TAT and escalation history) and, in the red "Escalation chain
   exhausted" alert, a **Reassign complaint** button that opens the reassignment dialog. Other
   roles never get the button (the page checks `intervene_exhausted_complaints` from `/auth/me`;
   the API enforces it again).
3. In the dialog, choose a **department/office**, then the **new authority** in it (active
   department or higher authorities; never the complainant or the current assignee).
4. Enter a **mandatory reason** (at least 10 characters).
5. The **new deadline** comes from the configured TAT rules (same stage, category, priority and
   chain step) and is shown before confirming.
6. Review and confirm (previous -> new authority, reason and deadline). The administrator cannot
   type a deadline: it always comes from the TAT rules, so the rules are not bypassed.

If an administrator sees the alert but no button, their session has no
`intervene_exhausted_complaints` permission. The usual cause is an API process started before this
feature existed (for example a `uvicorn` started without `--reload`): restart it and sign in again.
The page says this explicitly instead of hiding the action silently.

## What the system does

| Rule | Implementation |
|---|---|
| Only administrators | New permission `intervene_exhausted_complaints` (administrator only). It is separate from reviewer permissions: an administrator still cannot accept, override or resolve. |
| Only exhausted, open complaints | 409 otherwise (resolved complaints and complaints still inside their chain are refused). |
| No duplicate or inconsistent reassignment | The request carries `expected_assignee_id`; if the complaint changed since the page was opened -> 409. After a reassignment the chain is no longer exhausted, so a repeated request -> 409. The row is locked (`SELECT ... FOR UPDATE`) on PostgreSQL. |
| Valid target | Active authority, not the complainant, not the current assignee -> otherwise 422. |
| Never resolves | A complaint waiting for human review stays in review (review TAT); otherwise it becomes `ASSIGNED` (resolution TAT). |
| Audit | One append-only `admin_reassigned` event: administrator (actor), reason, previous and new authority and department, previous and new deadline, `breached_at_top` true -> false. The AI recommendation and earlier human decisions are untouched. |
| Notifications | The new authority and the complainant are notified (in-app notifications derived from the audit trail). |
| Continues normally | The complaint is monitored again. If the new deadline passes, there is still no higher step, so it is flagged as exhausted again for the administrator. |
| Reviewed without intervention | If the current authority reviews or reroutes an exhausted complaint, it gets a new deadline and is no longer exhausted. If that deadline is missed at the last step, it returns to the administrator. |
| Review keeps the choice | When the new authority accepts the AI recommendation (or overrides only the priority), the administrator's choice of authority is kept; only a category change routes it by the chain for the new category. The same applies to a reviewer's manual reroute (this fixed a bug where accepting a rerouted complaint sent it back to the original reviewer). |

## API

- `GET /api/v1/concerns/{id}/intervention-options` -> eligible authorities, departments, new stage
  and status, rule-based TAT preview.
- `POST /api/v1/concerns/{id}/admin-reassign` with
  `{"target_user_id": 12, "reason": "...", "expected_assignee_id": 10}` -> the updated complaint.

No database migration was needed (existing columns and the audit table are used).
