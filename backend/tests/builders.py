"""Small builders shared by the tests."""

from typing import Any

from quotecheck.domain.models import (
    FORM_FIELDS,
    CheckedFinding,
    EvidenceRef,
    Finding,
    FindingOrigin,
    MergedQuote,
    QuoteForm,
    Severity,
    Verdict,
    VerdictValue,
)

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


def merged(**overrides: Any) -> MergedQuote:
    """A clean quote after merging, with any form field replaced."""
    form = clean_form(**overrides)
    missing = [field for field in FORM_FIELDS if getattr(form, field) is None]
    return MergedQuote(form=form, missing=missing)


def checked(
    severity: Severity = "material",
    verdict: VerdictValue = "supported",
    origin: FindingOrigin = "investigator",
) -> CheckedFinding:
    """A finding with the critic's verdict."""
    evidence = [EvidenceRef(source="note", ref="note", quote="drives for a delivery app")]
    finding = Finding(id="F-1", claim="Delivery driving", severity=severity, evidence=evidence)
    opinion = Verdict(finding_id="F-1", verdict=verdict, reason="The note says so")
    return CheckedFinding(finding=finding, verdict=opinion, origin=origin)


def finding(finding_id: str = "F-1", quote: str = "Delivers food", **overrides: Any) -> Finding:
    """A material finding quoting the broker's note."""
    values: dict[str, Any] = {
        "id": finding_id,
        "claim": "The car is used for deliveries",
        "severity": "material",
        "evidence": [EvidenceRef(source="note", ref="note", quote=quote)],
    }
    return Finding(**{**values, **overrides})
