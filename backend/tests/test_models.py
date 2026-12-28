from typing import get_args

import pytest
from pydantic import ValidationError

from quotecheck.domain.models import (
    Decision,
    Finding,
    FormField,
    QuoteForm,
    Risk,
    RuleHit,
    Submission,
)
from tests.builders import clean_form


@pytest.mark.parametrize("age", [15, 101])
def test_age_outside_the_range_is_rejected(age: int):
    with pytest.raises(ValidationError):
        clean_form(driver_age=age)


@pytest.mark.parametrize("age", [16, 100])
def test_age_at_the_edge_of_the_range_is_accepted(age: int):
    assert clean_form(driver_age=age).driver_age == age


def test_every_form_field_may_be_left_blank():
    form = QuoteForm(applicant_ref="A-1")

    assert all(getattr(form, field) is None for field in get_args(FormField))


def test_the_form_fields_match_the_form():
    assert set(get_args(FormField)) == set(QuoteForm.model_fields) - {"applicant_ref"}


def test_a_blank_applicant_ref_is_rejected():
    with pytest.raises(ValidationError):
        QuoteForm(applicant_ref="   ")


def test_a_misspelled_form_field_is_rejected():
    with pytest.raises(ValidationError):
        QuoteForm.model_validate({"applicant_ref": "A-1", "accident_3y": 5})


def test_a_broker_note_is_limited_to_4000_characters():
    Submission(form=clean_form(), broker_note="x" * 4000)

    with pytest.raises(ValidationError):
        Submission(form=clean_form(), broker_note="x" * 4001)


def test_a_finding_needs_evidence():
    with pytest.raises(ValidationError):
        Finding(id="F-1", claim="Drives for a ride-share app", severity="material", evidence=[])


def test_a_decision_survives_a_json_round_trip():
    hit = RuleHit(rule_id="ACC-1", points=25, explanation="1 accident in 3 years")
    decision = Decision(
        outcome="REFER", hits=[hit], risk=Risk(points=25, tier="MEDIUM", hits=[hit])
    )

    assert Decision.model_validate_json(decision.model_dump_json()) == decision
