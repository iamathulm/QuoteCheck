import pytest

from quotecheck.domain.merge import merge
from quotecheck.domain.models import Conflict, Fact, FormField
from tests.builders import clean_form


def fact(field: FormField, value: int | str, quote: str = "from the note") -> Fact:
    return Fact(field=field, value=value, quote=quote)


def test_a_note_that_disagrees_with_the_form_is_a_conflict():
    merged = merge(clean_form(accidents_3y=0), [fact("accidents_3y", 2, "two crashes")])

    assert merged.conflicts == [
        Conflict(field="accidents_3y", form_value=0, note_value=2, quote="two crashes")
    ]
    assert merged.form.accidents_3y == 0


def test_the_note_fills_a_blank_field():
    form = clean_form(annual_miles=None)

    merged = merge(form, [fact("annual_miles", 12_000)])

    assert merged.form.annual_miles == 12_000
    assert merged.filled_from_note == ["annual_miles"]
    assert merged.missing == []
    assert form.annual_miles is None


def test_a_blank_field_the_note_does_not_mention_is_missing():
    assert merge(clean_form(annual_miles=None), []).missing == ["annual_miles"]


def test_zero_is_an_answer_not_a_missing_field():
    assert merge(clean_form(accidents_3y=0), []).missing == []


def test_a_note_that_contradicts_itself_leaves_the_field_blank():
    facts = [fact("accidents_3y", 1), fact("accidents_3y", 2)]

    merged = merge(clean_form(accidents_3y=None), facts)

    assert [(c.form_value, c.note_value) for c in merged.conflicts] == [(None, 1), (None, 2)]
    assert merged.form.accidents_3y is None
    assert merged.missing == ["accidents_3y"]


def test_the_same_fact_twice_is_not_a_conflict():
    merged = merge(clean_form(annual_miles=None), [fact("annual_miles", 9_000)] * 2)

    assert merged.conflicts == []
    assert merged.form.annual_miles == 9_000


@pytest.mark.parametrize(
    ("field", "value"),
    [("vehicle_use", "Commute"), ("vehicle_use", " COMMUTE "), ("annual_miles", "10000")],
)
def test_the_same_answer_written_differently_is_not_a_conflict(field: FormField, value: str):
    assert merge(clean_form(), [fact(field, value)]).conflicts == []


@pytest.mark.parametrize(
    ("field", "value"),
    [("accidents_3y", "two"), ("driver_age", 200), ("vehicle_use", "racing")],
)
def test_a_value_the_field_cannot_hold_is_a_conflict(field: FormField, value: int | str):
    merged = merge(clean_form(**{field: None}), [fact(field, value)])

    assert [c.note_value for c in merged.conflicts] == [value]
    assert merged.missing == [field]
