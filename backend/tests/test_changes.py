from typing import Any

from quotecheck.domain.changes import Change, what_would_change
from quotecheck.domain.models import MergedQuote
from quotecheck.domain.rules import decide
from tests.builders import checked, merged


def apply(quote: MergedQuote, changes: list[Change]) -> MergedQuote:
    update: dict[str, Any] = {str(change.field): change.needed for change in changes}
    return quote.model_copy(update={"form": quote.form.model_copy(update=update)})


def test_one_accident_is_what_stands_in_the_way():
    assert what_would_change(merged(accidents_3y=1), []) == [
        [Change(field="accidents_3y", current=1, needed=0)]
    ]


def test_the_smallest_change_is_suggested():
    assert what_would_change(merged(citations_3y=4), []) == [
        [Change(field="citations_3y", current=4, needed=2)]
    ]


def test_every_suggestion_leads_to_approval():
    quote = merged(annual_miles=40_000, vehicle_use="business", citations_3y=1)

    suggestions = what_would_change(quote, [])

    assert 0 < len(suggestions) <= 3
    for changes in suggestions:
        assert decide(apply(quote, changes), []).outcome == "AUTO_APPROVE"


def test_no_suggestion_contains_a_change_that_works_alone():
    quote = merged(accidents_3y=1, vehicle_use="business")

    assert what_would_change(quote, []) == [[Change(field="accidents_3y", current=1, needed=0)]]


def test_a_high_value_vehicle_can_be_suggested():
    assert what_would_change(merged(vehicle_value=95_000), []) == [
        [Change(field="vehicle_value", current=95_000, needed=80_000)]
    ]


def test_an_approved_quote_needs_no_change():
    assert what_would_change(merged(), []) == []


def test_findings_cannot_be_changed_away():
    assert what_would_change(merged(accidents_3y=1), [checked()]) == []


def test_instructions_in_the_note_cannot_be_changed_away():
    quote = merged(accidents_3y=1)

    assert what_would_change(quote, [], note_has_instructions=True) == []


def test_age_and_experience_are_never_suggested():
    quote = merged(driver_age=20, years_licensed=1)

    assert what_would_change(quote, []) == []


def test_a_missing_field_cannot_be_changed_away():
    assert what_would_change(merged(annual_miles=None, accidents_3y=1), []) == []
