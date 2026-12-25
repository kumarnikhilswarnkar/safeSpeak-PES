"""Regression tests: changing the category of an ALREADY ASSIGNED complaint.

The bug: overriding the category of a complaint that had left human review only
recalculated the deadline. The complaint stayed with the authority of the old category.

Expected: it is routed by the chain of the new category, keeping its escalation step.
A new authority gets a fresh allowance; if the authority does not change, neither does
the clock. AI output and earlier audit events are never touched.
"""
from datetime import timedelta

from sqlalchemy import select

from app.core.timeutil import utcnow
from app.models import Complaint, EscalationRule
from app.services import complaint_service
from tests.test_access_and_routing import facilities  # noqa: F401
from tests.workflow_fixtures import CONCERNS, actions, submit, world  # noqa: F401

INFRA = "Infrastructure and facilities"
SAFETY = "Safety and welfare"


def review(client, headers, code, **body):
    return client.post(f"{CONCERNS}/{code}/review", json=body, headers=headers)


def row(db, code) -> Complaint:
    db.expire_all()
    return db.scalar(select(Complaint).where(Complaint.complaint_code == code))


def age(db, code, hours):
    """Pretend the current stage started `hours` ago."""
    c = row(db, code)
    c.stage_started_at -= timedelta(hours=hours)
    c.deadline_at -= timedelta(hours=hours)
    db.commit()


def escalate(db, code, times=1):
    for _ in range(times):
        c = row(db, code)
        c.deadline_at = utcnow() - timedelta(minutes=5)
        db.commit()
        outcomes = complaint_service.escalate_overdue(db, None)
    return [o.result for o in outcomes]


def assigned(client, world, category="Hostel", priority="Medium") -> str:
    world.model.set(category, 0.9, priority, 0.9)
    body = submit(client, world)
    assert body["status"] == "ASSIGNED"
    return body["complaint_id"]


def test_category_override_moves_assigned_complaint_to_the_right_authority(client, db, world, facilities):
    code = assigned(client, world)
    age(db, code, 10)
    old = row(db, code)
    old_start, before_events = old.stage_started_at, len(old.events)

    r = review(client, world.h("authority"), code, action="override", category=INFRA, remarks="Broken pipe")
    assert r.status_code == 200, r.text
    body = r.json()

    assert body["assigned_to"]["id"] == facilities["user"].id
    assert body["handling_department"]["code"] == "FACILITIES"
    assert (body["status"], body["escalation_level"]) == ("ASSIGNED", 1)
    assert body["decision_source"] == "HUMAN_OVERRIDDEN"
    assert body["ai"]["category"] == "Hostel"  # the AI's own answer is kept
    # New authority, fresh allowance, from the rule for the new category (48 h, not 72 h).
    assert (body["tat"]["stage"], body["tat"]["hours"]) == ("RESOLUTION", 48)
    c = row(db, code)
    assert c.stage_started_at > old_start + timedelta(hours=9)
    assert c.deadline_at == c.stage_started_at + timedelta(hours=48)

    # Audit: two new events, with who, from whom, to whom, both deadlines and the routing rule.
    assert len(body["events"]) == before_events + 2
    assert actions(body)[-2:] == ["overridden", "assigned"]
    event = body["events"][-1]
    assert event["actor"]["id"] == world.users["authority"].id
    assert event["previous_value"]["assigned_user"]["id"] == world.users["authority"].id
    assert event["new_value"]["assigned_user"]["id"] == facilities["user"].id
    assert event["previous_value"]["deadline_at"] != event["new_value"]["deadline_at"]
    assert event["new_value"]["routing"]["category"] == INFRA
    assert body["routing"]["last_decision"]["target_scope"] == "FIXED_DEPARTMENT"

    # Access follows the assignment: the old authority loses it, the new one can act on it.
    assert client.get(f"{CONCERNS}/{code}", headers=world.h("authority")).status_code == 404
    queue = client.get(f"{CONCERNS}/queue", headers=facilities["headers"]).json()
    assert [q["complaint_id"] for q in queue] == [code]
    done = review(client, facilities["headers"], code, action="resolve", remarks="Pipe replaced")
    assert done.status_code == 200 and done.json()["status"] == "RESOLVED"


def test_new_authority_and_complainant_are_notified(client, world, facilities):
    code = assigned(client, world)
    review(client, world.h("authority"), code, action="override", category=INFRA)
    for headers in (facilities["headers"], world.h("student")):
        items = client.get("/api/v1/notifications", headers=headers).json()
        items = items["items"] if isinstance(items, dict) else items
        assert ("assigned", code) in [(n["action"], n["complaint_id"]) for n in items]


def test_escalation_continues_on_the_new_chain(client, db, world, facilities):
    code = assigned(client, world)
    review(client, world.h("authority"), code, action="override", category=INFRA)
    assert escalate(db, code) == ["escalated"]
    c = row(db, code)
    assert (c.assigned_user_id, c.escalation_level) == (world.users["dean"].id, 2)


def test_escalated_complaint_is_not_sent_back_to_step_one(client, db, world, facilities):
    code = assigned(client, world)
    escalate(db, code)  # now with the Dean at step 2
    start = row(db, code).stage_started_at

    body = review(client, world.h("dean"), code, action="override", category=INFRA).json()
    assert body["assigned_to"]["id"] == world.users["dean"].id
    assert (body["escalation_level"], body["escalated"]) == (2, True)
    # Same authority, so the clock keeps running and there is no reassignment event.
    assert row(db, code).stage_started_at == start
    assert actions(body)[-2:] == ["overridden", "deadline_recalculated"]


def test_same_authority_keeps_the_running_clock(client, db, world):
    code = assigned(client, world)
    age(db, code, 10)
    start = row(db, code).stage_started_at
    body = review(client, world.h("authority"), code, action="override", category="Exam").json()
    assert body["category"] == "Exam" and body["assigned_to"]["id"] == world.users["authority"].id
    c = row(db, code)
    assert (c.stage_started_at, c.deadline_at) == (start, start + timedelta(hours=72))
    assert actions(body)[-2:] == ["overridden", "deadline_recalculated"]


def test_priority_only_override_keeps_a_manual_reroute(client, world):
    code = assigned(client, world)
    target = world.users["authority_cse"].id
    review(client, world.h("authority"), code, action="reroute", target_user_id=target)
    body = review(client, world.h("authority_cse"), code, action="override", priority="High").json()
    assert (body["assigned_to"]["id"], body["tat"]["hours"]) == (target, 24)


def test_category_override_after_a_manual_reroute_uses_the_new_chain(client, world, facilities):
    code = assigned(client, world)
    review(client, world.h("authority"), code, action="reroute", target_user_id=world.users["authority_cse"].id)
    body = review(client, world.h("authority_cse"), code, action="override", category=INFRA).json()
    assert body["assigned_to"]["id"] == facilities["user"].id
    assert body["routing"]["manually_rerouted"] is False


def test_shorter_chain_uses_its_highest_step(client, db, world):
    """Default chain step 3 (Director) -> Safety, whose chain has only 2 steps."""
    code = assigned(client, world)
    escalate(db, code, times=2)
    r = review(client, world.h("director"), code, action="override", category=SAFETY)
    assert r.status_code == 200, r.text
    assert (r.json()["assigned_to"]["id"], r.json()["escalation_level"]) == (world.users["director"].id, 2)
    assert escalate(db, code) == ["exhausted"]


def test_director_keeps_a_safety_complaint_corrected_to_another_category(client, db, world):
    """Safety step 2 is the Director; step 2 of the default chain is the Dean (lower).
    The Director keeps the case, at the Director's step of the new chain."""
    code = assigned(client, world, SAFETY)
    assert escalate(db, code) == ["escalated"]
    start = row(db, code).stage_started_at
    body = review(client, world.h("director"), code, action="override", category="Hostel").json()
    assert (body["assigned_to"]["id"], body["escalation_level"]) == (world.users["director"].id, 3)
    assert row(db, code).stage_started_at == start  # same authority, same clock
    assert "step 3" in body["events"][-1]["remarks"]
    assert escalate(db, code) == ["exhausted"]


def test_nothing_is_saved_when_the_new_category_has_no_available_authority(client, db, world, facilities):
    code = assigned(client, world)
    before = len(row(db, code).events)
    for rule in db.scalars(select(EscalationRule).where(EscalationRule.category == INFRA, EscalationRule.escalation_level > 1)):
        rule.is_active = False
    facilities["user"].is_active = False
    db.commit()
    r = review(client, world.h("authority"), code, action="override", category=INFRA)
    assert r.status_code == 503
    c = row(db, code)
    assert (c.category, c.assigned_user_id, len(c.events)) == ("Hostel", world.users["authority"].id, before)
