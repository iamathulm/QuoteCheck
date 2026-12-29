from typing import Any

import pytest

from quotecheck.domain.models import Conflict, Decision
from quotecheck.domain.rules import decide
from tests.builders import checked, merged


def rule_ids(decision: Decision) -> list[str]:
    return [hit.rule_id for hit in decision.hits]


def test_a_clean_quote_is_approved():
    decision = decide(merged(), [])

    assert (decision.outcome, rule_ids(decision)) == ("AUTO_APPROVE", ["APP-1"])
    assert decision.risk is not None and decision.risk.tier == "LOW"


@pytest.mark.parametrize(
    ("changes", "rule"),
    [
        ({"accidents_3y": 3}, "REF-1"),
        ({"vehicle_value": 80_001}, "REF-2"),
        ({"accidents_3y": 1}, "REF-3"),
        ({"driver_age": 20, "years_licensed": 1, "accidents_3y": 1}, "REF-3"),
    ],
)
def test_risky_forms_are_referred(changes: dict[str, Any], rule: str):
    decision = decide(merged(**changes), [])

    assert decision.outcome == "REFER"
    assert rule in rule_ids(decision)


@pytest.mark.parametrize("changes", [{"accidents_3y": 2}, {"vehicle_value": 80_000}])
def test_just_under_a_limit_does_not_trigger_its_rule(changes: dict[str, Any]):
    decision = decide(merged(**changes), [])

    assert not {"REF-1", "REF-2"} & set(rule_ids(decision))


def test_a_conflict_is_referred():
    quote = merged()
    quote.conflicts = [Conflict(field="accidents_3y", form_value=0, note_value=2, quote="two")]

    decision = decide(quote, [])

    assert (decision.outcome, rule_ids(decision)) == ("REFER", ["REF-4"])


@pytest.mark.parametrize(
    ("finding", "rule"),
    [
        (checked(verdict="unsure"), "REF-5"),
        (checked(verdict="supported"), "REF-6"),
        (checked(severity="minor", origin="critic"), "REF-6"),
    ],
)
def test_findings_that_need_a_person(finding, rule: str):
    decision = decide(merged(), [finding])

    assert (decision.outcome, rule_ids(decision)) == ("REFER", [rule])


@pytest.mark.parametrize(
    "finding",
    [
        checked(verdict="not_supported"),
        checked(severity="minor", verdict="unsure"),
        checked(severity="minor", verdict="supported"),
    ],
)
def test_findings_that_do_not_stop_approval(finding):
    assert decide(merged(), [finding]).outcome == "AUTO_APPROVE"


def test_a_failed_stage_is_referred_with_its_reason():
    decision = decide(merged(), [], failure="investigator timed out")

    assert (decision.outcome, rule_ids(decision)) == ("REFER", ["REF-7"])
    assert "investigator timed out" in decision.hits[0].explanation


def test_an_empty_failure_message_still_counts_as_a_failure():
    assert decide(merged(), [], failure="").outcome == "REFER"


def test_a_failure_before_merging_is_referred_without_a_risk():
    decision = decide(None, [], failure="intake timed out")

    assert (decision.outcome, rule_ids(decision), decision.risk) == ("REFER", ["REF-7"], None)


def test_a_missing_quote_without_a_failure_is_a_bug():
    with pytest.raises(ValueError):
        decide(None, [])


def test_instructions_in_the_note_are_referred():
    decision = decide(merged(), [], note_has_instructions=True)

    assert (decision.outcome, rule_ids(decision)) == ("REFER", ["REF-8"])


def test_a_missing_field_asks_for_information():
    decision = decide(merged(annual_miles=None), [])

    assert (decision.outcome, rule_ids(decision)) == ("REQUEST_INFO", ["INF-1"])
    assert "annual_miles" in decision.hits[0].explanation


def test_a_reason_to_refer_wins_over_a_missing_field():
    decision = decide(merged(annual_miles=None, accidents_3y=3), [])

    assert decision.outcome == "REFER"
    assert "INF-1" not in rule_ids(decision)


def test_a_blank_field_is_never_approved_even_if_not_listed_as_missing():
    quote = merged(annual_miles=None)
    quote.missing = []

    decision = decide(quote, [])

    assert (decision.outcome, rule_ids(decision)) == ("REQUEST_INFO", ["INF-1"])


@pytest.mark.parametrize("miles", [10_000, None])
def test_a_case_an_underwriter_held_comes_back_to_a_person(miles: int | None):
    decision = decide(merged(annual_miles=miles), [], reopened=True)

    assert (decision.outcome, rule_ids(decision)) == ("REFER", ["REF-9"])
