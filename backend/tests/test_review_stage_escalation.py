"""Regression tests for two review-stage bugs.

1. A complaint whose chain was exhausted stayed flagged `breached_at_top` after a reviewer
   gave it a new deadline, so the TAT monitor ignored that deadline.
   Rule: exhausted means "the current deadline was missed at the last step". A new deadline
   in the future is monitored; missing it hands the complaint to the administrator again.
2. During review, a category with a shorter chain was refused (503) for a complaint already
   beyond that chain's last step. Rule: use the last step, never a lower authority.
"""
from datetime import timedelta

import pytest
from sqlalchemy import select

from app.core.timeutil import utcnow
from app.models import EscalationRule
from app.services import complaint_service
from tests.test_admin_intervention import exhausted, reassign  # noqa: F401
from tests.test_assigned_override_routing import assigned, escalate, review, row
from tests.workflow_fixtures import CONCERNS, actions, submit, world  # noqa: F401

SAFETY = "Safety and welfare"


def assert_monitored(db, body):
    assert body["breached_at_top"] is False and body["tat"]["state"] == "ON_TRACK"
    assert row(db, body["complaint_id"]).deadline_at > utcnow()


# --- 1. new deadlines after an exhausted chain ---------------------------------------------------

@pytest.mark.parametrize("decision", [
    {"action": "accept"},
    {"action": "override", "priority": "Medium"},
    {"action": "override", "category": "Exam"},
])
def test_reviewed_exhausted_complaint_is_monitored_and_returns_to_the_admin(client, db, world, exhausted, decision):
    code = exhausted["complaint_id"]
    body = review(client, world.h("director"), code, **decision).json()
    assert (body["status"], body["tat"]["stage"]) == ("ASSIGNED", "RESOLUTION")
    assert (body["escalation_level"], body["assigned_to"]["id"]) == (3, world.users["director"].id)
    assert_monitored(db, body)
    event = body["events"][-1]
    assert event["previous_value"]["breached_at_top"] is True and event["new_value"]["breached_at_top"] is False
    # Not exhausted any more: no administrator intervention while the new deadline is running.
    assert reassign(client, world, code).status_code == 409
    assert complaint_service.escalate_overdue(db, None) == []

    # Missing the new deadline at the last step: flagged once, and the administrator can step in.
    assert escalate(db, code) == ["exhausted"]
    assert complaint_service.escalate_overdue(db, None) == []
    detail = client.get(f"{CONCERNS}/{code}", headers=world.h("admin")).json()
    assert detail["breached_at_top"] is True
    assert actions(detail).count("escalation_exhausted") == 2
    after = reassign(client, world, code)
    assert after.status_code == 200
    assert_monitored(db, after.json())


def test_accept_after_admin_reassignment_exhausts_again(client, db, world, exhausted):
    code = exhausted["complaint_id"]
    reassign(client, world, code)
    assert escalate(db, code) == ["exhausted"]
    body = review(client, world.h("authority_cse"), code, action="accept").json()
    assert body["assigned_to"]["id"] == world.users["authority_cse"].id  # the admin's choice is kept
    assert_monitored(db, body)
    assert escalate(db, code) == ["exhausted"]


@pytest.mark.parametrize("stage", ["review", "resolution"])
def test_reroute_of_an_exhausted_complaint_is_monitored(client, db, world, stage):
    if stage == "review":
        world.model.set("Hostel", 0.9, "High", 0.9)
        code = submit(client, world)["complaint_id"]
    else:
        code = assigned(client, world)
    assert escalate(db, code, times=3) == ["exhausted"]
    body = review(client, world.h("director"), code, action="reroute", target_user_id=world.users["dean"].id).json()
    assert body["assigned_to"]["id"] == world.users["dean"].id
    assert_monitored(db, body)
    assert escalate(db, code) == ["exhausted"]


def test_recalculated_deadline_clears_the_flag_only_if_it_is_in_the_future(client, db, world):
    code = assigned(client, world)
    escalate(db, code, times=3)  # exhausted with the Director at step 3
    c = row(db, code)
    c.stage_started_at = utcnow() - timedelta(hours=30)  # Medium 24 h: missed; High 6 h: missed; Low 48 h: 18 h left
    c.deadline_at = c.stage_started_at + timedelta(hours=24)
    db.commit()

    body = review(client, world.h("director"), code, action="override", priority="High").json()
    assert body["breached_at_top"] is True and body["tat"]["state"] == "OVERDUE"
    assert complaint_service.escalate_overdue(db, None) == []

    body = review(client, world.h("director"), code, action="override", priority="Low").json()
    assert_monitored(db, body)
    event = body["events"][-1]
    assert event["action"] == "deadline_recalculated"
    assert (event["previous_value"]["breached_at_top"], event["new_value"]["breached_at_top"]) == (True, False)


# --- 2. category with a shorter chain, during review -----------------------------------------------

def pending_with_director(client, db, world) -> str:
    world.model.set("Hostel", 0.9, "High", 0.9)
    code = submit(client, world)["complaint_id"]
    assert escalate(db, code, times=2) == ["escalated"]
    c = row(db, code)
    assert (c.status, c.escalation_level, c.assigned_user_id) == ("PENDING_REVIEW", 3, world.users["director"].id)
    return code


def test_shorter_chain_during_review_uses_its_last_step(client, db, world):
    code = pending_with_director(client, db, world)
    r = review(client, world.h("director"), code, action="override", category=SAFETY, remarks="Security issue")
    assert r.status_code == 200, r.text
    body = r.json()
    assert (body["category"], body["status"], body["decision_source"]) == (SAFETY, "ASSIGNED", "HUMAN_OVERRIDDEN")
    # Step 2 is the last step of the Safety chain: still the Director, so no authority is lost.
    assert (body["escalation_level"], body["assigned_to"]["id"]) == (2, world.users["director"].id)
    assert (body["tat"]["stage"], body["tat"]["hours"]) == ("RESOLUTION", 12)  # Safety / High
    assert body["ai"]["category"] == "Hostel" and body["escalated"] is True
    assert_monitored(db, body)

    # The step change is visible in the audit trail, with the reason.
    assert actions(body)[-2:] == ["overridden", "assigned"]
    event = body["events"][-1]
    assert (event["previous_value"]["escalation_level"], event["new_value"]["escalation_level"]) == (3, 2)
    assert "step 3" in event["remarks"] and "step 2" in event["remarks"]
    mine = client.get("/api/v1/notifications", headers=world.h("student")).json()
    mine = mine["items"] if isinstance(mine, dict) else mine
    assert ("assigned", code) in [(n["action"], n["complaint_id"]) for n in mine]

    assert escalate(db, code) == ["exhausted"]


def test_exhausted_complaint_can_move_to_a_shorter_chain(client, db, world, exhausted):
    r = review(client, world.h("director"), exhausted["complaint_id"], action="override", category=SAFETY)
    assert r.status_code == 200, r.text
    assert_monitored(db, r.json())


def test_director_keeps_a_safety_complaint_corrected_during_review(client, db, world):
    world.model.set(SAFETY, 0.9, "Critical", 0.9)
    code = submit(client, world)["complaint_id"]
    assert escalate(db, code) == ["escalated"]  # Safety step 2: the Director
    body = review(client, world.h("director"), code, action="override", category="Hostel").json()
    assert (body["assigned_to"]["id"], body["escalation_level"]) == (world.users["director"].id, 3)
    assert body["status"] == "ASSIGNED"
    assert_monitored(db, body)


def test_same_step_is_kept_when_the_new_chain_has_it(client, db, world):
    world.model.set("Hostel", 0.9, "High", 0.9)
    code = submit(client, world)["complaint_id"]
    escalate(db, code)  # Dean, step 2
    body = review(client, world.h("dean"), code, action="override", category=SAFETY).json()
    assert (body["escalation_level"], body["assigned_to"]["id"]) == (2, world.users["director"].id)


@pytest.mark.parametrize("pending", [True, False])
def test_never_falls_back_to_a_lower_authority(client, db, world, pending):
    """The Safety chain offers only its L1 step: the Director's case must not drop to L1."""
    if pending:
        code = pending_with_director(client, db, world)
    else:
        code = assigned(client, world)
        escalate(db, code, times=2)
    db.scalar(select(EscalationRule).where(EscalationRule.category == SAFETY, EscalationRule.escalation_level == 2)).is_active = False
    db.commit()
    before = row(db, code)
    snapshot = (before.category, before.status, before.escalation_level, before.assigned_user_id, before.deadline_at, len(before.events))
    r = review(client, world.h("director"), code, action="override", category=SAFETY)
    assert r.status_code == 503
    c = row(db, code)
    assert (c.category, c.status, c.escalation_level, c.assigned_user_id, c.deadline_at, len(c.events)) == snapshot


def test_only_the_assigned_authority_can_use_the_override(client, db, world):
    code = pending_with_director(client, db, world)
    body = {"action": "override", "category": SAFETY}
    for who, status in (("authority", 404), ("admin", 403), ("student", 403), ("viewer", 403)):
        assert review(client, world.h(who), code, **body).status_code == status, who
    assert row(db, code).category == "Hostel"
