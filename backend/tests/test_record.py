import pytest

from quotecheck.agents.investigator import Investigation
from quotecheck.domain.models import Fact
from quotecheck.record import build_record
from quotecheck.workflow.review import WrongStatus
from tests.builders import checked
from tests.cases import new_state
from tests.records import SUMMARY, decided, review


def test_an_approved_case_says_the_rules_approved_it():
    state = decided()

    record = build_record(state)

    assert (record.outcome, record.status, record.closed_by) == (
        "AUTO_APPROVE",
        "APPROVED",
        "rules",
    )
    assert [rule.rule_id for rule in record.rules] == ["APP-1"]
    assert record.changes == []
    assert record.no_changes_reason is None
    assert record.ai_summary == SUMMARY
    assert record.trace_id == state.trace_id
    assert (record.model, record.prompt_version) == ("scripted", state.prompt_version)


def test_totals_the_usage_of_every_stage():
    usage = build_record(decided()).usage

    assert (usage.input_tokens, usage.output_tokens, usage.requests) == (40, 7, 3)
    assert usage.tool_calls == 1
    assert usage.seconds == 1.75


def test_a_dropped_finding_is_listed_apart_with_the_critics_reason():
    dropped = checked(verdict="not_supported")

    record = build_record(decided(dropped))

    assert record.findings == []
    assert record.dropped == [dropped]
    assert record.dropped[0].verdict.reason == "The note says so"


def test_a_referral_from_the_form_says_what_would_change_it():
    record = build_record(decided(accidents_3y=3))

    assert record.no_changes_reason is None
    assert record.changes[0][0].field == "accidents_3y"
    assert record.risk is not None
    assert record.risk.points > 0


def test_a_referral_from_a_finding_suggests_no_change():
    record = build_record(decided(checked()))

    assert record.outcome == "REFER"
    assert record.changes == []
    assert record.no_changes_reason is not None
    assert "note" in record.no_changes_reason


def test_a_disagreement_with_the_note_suggests_no_change():
    fact = Fact(field="annual_miles", value=30_000, quote="about 30,000 miles")

    record = build_record(decided(facts=(fact,)))

    assert [conflict.field for conflict in record.conflicts] == ["annual_miles"]
    assert record.changes == []
    assert record.no_changes_reason is not None


@pytest.mark.parametrize(
    ("state", "words"),
    [
        (decided(failure="critic: timed out", accidents_3y=1), "step failed"),
        (decided(reviews=(review("request_info"),), accidents_3y=1), "underwriter"),
        (decided(driver_age=19), "one or two"),
    ],
)
def test_says_why_no_change_would_approve_it(state, words):
    record = build_record(state)

    assert record.changes == []
    assert words in (record.no_changes_reason or "")


def test_findings_the_critic_never_saw_are_shown_as_unchecked():
    state = decided(failure="critic: timed out")
    findings = [checked().finding]
    investigation = Investigation(findings=findings, summary=SUMMARY)
    state = state.model_copy(update={"investigation": investigation, "checked": None})

    record = build_record(state)

    assert record.unchecked == findings
    assert record.findings == []


def test_a_reviewed_case_names_who_closed_it():
    state = decided(checked(), reviews=(review("decline", "Delivery use"),), status="DECLINED")

    record = build_record(state)

    assert record.closed_by == "Uma"
    assert record.closed_at == state.reviews[-1].at
    assert record.reviews == state.reviews


def test_a_case_still_waiting_has_nobody_closing_it():
    record = build_record(decided(checked()))

    assert (record.closed_by, record.closed_at) == (None, None)


def test_an_unfinished_case_has_no_record():
    with pytest.raises(WrongStatus):
        build_record(new_state())
