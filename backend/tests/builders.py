"""Small builders shared by the tests."""

from typing import Any

from quotecheck.domain.models import QuoteForm

CLEAN_FORM: dict[str, Any] = {
    "applicant_ref": "A-1",
    "driver_age": 40,
    "years_licensed": 20,
    "accidents_3y": 0,
    "citations_3y": 0,
    "annual_miles": 10_000,
    "vehicle_use": "commute",
    "vehicle_value": 20_000,
    "coverage": "balanced",
}


def clean_form(**overrides: Any) -> QuoteForm:
    """A complete low-risk form, with any field replaced."""
    return QuoteForm(**{**CLEAN_FORM, **overrides})
