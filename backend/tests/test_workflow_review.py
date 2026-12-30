import pytest

from quotecheck.workflow.pipeline import run_case
from quotecheck.workflow.review import InvalidRequest, WrongStatus, apply_review, supply_info
from quotecheck.workflow.state import CaseState
from quotecheck.workflow.store import CaseStore, StaleCase
from tests.cases import NO_VERDICTS, NOTHING, extraction, new_state, pipeline_deps
from tests.scripted import Script


def waiting_for_review(**changes) -> CaseState:
    return new_state().model_copy(update={"status": "AWAITING_REVIEW", **changes})


def waiting_for_miles() -> CaseState:
    update = {"status": "AWAITING_INFO", "info_needed": ["annual_miles"]}
    return new_state(annual_miles=None).model_copy(update=update)


async def test_supplying_a_missing_field_carries_on_to_approval(store: CaseStore):
    script = Script(extraction(), NOTHING, NO_VERDICTS)
    deps = pipeline_deps(store, script.model)
    state = new_state(annual_miles=None)
    await store.create(state)
    paused = await run_case(state, deps)

    resumed = await store.save(supply_info(paused, {"annual_miles": 9000}, "Asha"))
    finished = await run_case(resumed, deps)

    assert finished.status == "APPROVED"
    assert finished.submission.form.annual_miles == 9000
    # Intake ran before the pause, and is not run again.
    assert [u.stage for u in finished.usage] == ["intake", "investigator", "critic"]


def test_new_information_throws_away_what_was_built_on_the_old():
    paused = waiting_for_miles().model_copy(
        update={"extraction": extraction(), "failure": "x", "checked": []}
    )

    resumed = supply_info(paused, {"annual_miles": 9000}, "Asha")

    assert (resumed.status, resumed.info_needed) == ("RUNNING", [])
    assert resumed.extraction == extraction()
    assert (resumed.merged, resumed.investigation, resumed.checked) == (None, None, None)
    assert (resumed.decision, resumed.failure) == (None, None)


@pytest.mark.parametrize(
    ("fields", "words"),
    [
        ({}, "at least one"),
        ({"accidents_3y": 0}, "Not asked for: accidents_3y"),
        ({"annual_miles": -5}, "annual_miles"),
    ],
)
def test_only_usable_answers_to_what_was_asked_are_taken(fields: dict, words: str):
    with pytest.raises(InvalidRequest, match=words):
        supply_info(waiting_for_miles(), fields, "Asha")


def test_information_cannot_be_supplied_to_a_case_not_waiting_for_it():
    with pytest.raises(WrongStatus):
        supply_info(waiting_for_review(), {"annual_miles": 9000}, "Asha")


@pytest.mark.parametrize(("action", "status"), [("approve", "APPROVED"), ("decline", "DECLINED")])
def test_an_underwriter_closes_a_case(action, status: str):
    closed = apply_review(waiting_for_review(), "Ben", action, "  Checked the licence.  ")

    assert closed.status == status
    (review,) = closed.reviews
    assert (review.reviewer, review.action, review.note) == ("Ben", action, "Checked the licence.")
    assert review.at.tzinfo is not None


def test_a_case_already_closed_cannot_be_reviewed():
    with pytest.raises(WrongStatus):
        apply_review(waiting_for_review(status="APPROVED"), "Ben", "approve", "")


def test_a_decline_needs_a_reason():
    with pytest.raises(InvalidRequest, match="reason"):
        apply_review(waiting_for_review(), "Ben", "decline", "   ")


def test_asking_for_information_needs_at_least_one_field():
    with pytest.raises(InvalidRequest, match="fields"):
        apply_review(waiting_for_review(), "Ben", "request_info", "Confirm")


def test_asking_for_information_pauses_for_those_fields():
    state = apply_review(
        waiting_for_review(), "Ben", "request_info", "", ["annual_miles", "annual_miles"]
    )

    assert (state.status, state.info_needed) == ("AWAITING_INFO", ["annual_miles"])


async def test_the_rules_cannot_approve_a_case_the_underwriter_asked_about(store: CaseStore):
    script = Script(NOTHING, NO_VERDICTS)
    state = waiting_for_review(extraction=extraction())
    await store.create(state)

    asked = await store.save(apply_review(state, "Ben", "request_info", "", ["annual_miles"]))
    answered = await store.save(supply_info(asked, {"annual_miles": 9000}, "Asha"))
    finished = await run_case(answered, pipeline_deps(store, script.model))

    assert finished.status == "AWAITING_REVIEW"
    assert finished.decision is not None
    assert [hit.rule_id for hit in finished.decision.hits] == ["REF-9"]


async def test_the_second_of_two_reviews_of_the_same_copy_is_refused(store: CaseStore):
    state = waiting_for_review()
    await store.create(state)
    first = apply_review(state, "Ben", "approve", "")
    second = apply_review(state, "Cy", "decline", "No")

    await store.save(first)

    with pytest.raises(StaleCase):
        await store.save(second)


def test_the_record_keeps_what_was_there_before_and_who_changed_it():
    asked = apply_review(
        waiting_for_review(), "Ben", "request_info", "", ["accidents_3y", "annual_miles"]
    )

    answered = supply_info(asked, {"accidents_3y": 1, "annual_miles": 10_000}, "Asha")

    assert [(a.field, a.before, a.after, a.by) for a in answered.amendments] == [
        ("accidents_3y", 0, 1, "Asha"),
        ("annual_miles", 10_000, 10_000, "Asha"),
    ]
    assert answered.amendments[0].at.tzinfo is not None
