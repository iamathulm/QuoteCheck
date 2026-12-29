"""The written rules. Every decision the application makes comes from here.

The numbers are made up for this project and are not real underwriting guidance.
"""

from quotecheck.domain.models import (
    FORM_FIELDS,
    CheckedFinding,
    Decision,
    MergedQuote,
    Outcome,
    QuoteForm,
    Risk,
    RuleHit,
    Tier,
)

RULES: dict[str, str] = {
    "AGE-1": "Points for drivers under 25 or 75 and over",
    "EXP-1": "Points for drivers licensed under 5 years",
    "ACC-1": "Points for each accident in 3 years",
    "CIT-1": "Points for each citation in 3 years",
    "MIL-1": "Points for more than 20,000 miles a year",
    "USE-1": "Points for business use",
    "REF-1": "3 or more accidents",
    "REF-2": "Vehicle value over $80,000",
    "REF-3": "Risk tier is MEDIUM or HIGH",
    "REF-4": "Note and form disagree",
    "REF-5": "The critic is unsure about a material finding",
    "REF-6": "A material finding is supported, or the critic found a missed one",
    "REF-7": "A step failed or timed out",
    "REF-8": "The note contains instructions aimed at the system",
    "REF-9": "An underwriter asked for information, so a person decides",
    "INF-1": "A required field is missing",
    "APP-1": "No rule requires a person",
}

MEDIUM_FROM = 25
HIGH_FROM = 55
MANY_ACCIDENTS = 3
HIGH_VALUE = 80_000


def tier_for(points: int) -> Tier:
    if points >= HIGH_FROM:
        return "HIGH"
    return "MEDIUM" if points >= MEDIUM_FROM else "LOW"


def _age_points(age: int) -> int:
    if age < 21:
        return 30
    if age < 25:
        return 20
    return 15 if age >= 75 else 0


def _experience_points(years: int) -> int:
    if years < 3:
        return 20
    return 10 if years < 5 else 0


def _mileage_points(miles: int) -> int:
    if miles > 35_000:
        return 20
    return 10 if miles > 20_000 else 0


def score(form: QuoteForm) -> Risk:
    """Add up risk points. Blank fields score nothing."""
    hits: list[RuleHit] = []

    def add(rule_id: str, points: int, explanation: str) -> None:
        if points:
            hits.append(RuleHit(rule_id=rule_id, points=points, explanation=explanation))

    if form.driver_age is not None:
        add("AGE-1", _age_points(form.driver_age), f"Driver aged {form.driver_age}")
    if form.years_licensed is not None:
        years = form.years_licensed
        add("EXP-1", _experience_points(years), f"Licensed for {years} years")
    if form.accidents_3y:
        count = form.accidents_3y
        add("ACC-1", 25 * count, f"Accidents in the last 3 years: {count}")
    if form.citations_3y:
        count = form.citations_3y
        add("CIT-1", 10 * count, f"Citations in the last 3 years: {count}")
    if form.annual_miles is not None:
        miles = form.annual_miles
        add("MIL-1", _mileage_points(miles), f"{miles:,} miles a year")
    if form.vehicle_use == "business":
        add("USE-1", 15, "Vehicle used for business")

    total = sum(hit.points for hit in hits)
    return Risk(points=total, tier=tier_for(total), hits=hits)


def _referrals(
    quote: MergedQuote | None,
    risk: Risk | None,
    findings: list[CheckedFinding],
    note_has_instructions: bool,
    failure: str | None,
    reopened: bool,
) -> list[RuleHit]:
    """Every reason to send the quote to a person."""
    hits: list[RuleHit] = []

    def refer(rule_id: str, explanation: str) -> None:
        hits.append(RuleHit(rule_id=rule_id, points=0, explanation=explanation))

    if quote is not None:
        accidents = quote.form.accidents_3y
        if accidents is not None and accidents >= MANY_ACCIDENTS:
            refer("REF-1", f"Accidents in the last 3 years: {accidents}")
        value = quote.form.vehicle_value
        if value is not None and value > HIGH_VALUE:
            refer("REF-2", f"Vehicle value ${value:,} is over ${HIGH_VALUE:,}")
    if risk is not None and risk.tier != "LOW":
        refer("REF-3", f"Risk tier is {risk.tier} ({risk.points} points)")
    if quote is not None and quote.conflicts:
        fields = ", ".join(dict.fromkeys(conflict.field for conflict in quote.conflicts))
        refer("REF-4", f"The note disagrees on: {fields}")

    unsure = [
        item.finding.claim
        for item in findings
        if item.finding.severity == "material" and item.verdict.verdict == "unsure"
    ]
    if unsure:
        refer("REF-5", f"The critic is unsure about: {'; '.join(unsure)}")
    supported = [
        item.finding.claim
        for item in findings
        if item.verdict.verdict == "supported"
        and (item.finding.severity == "material" or item.origin == "critic")
    ]
    if supported:
        refer("REF-6", f"Supported by the evidence: {'; '.join(supported)}")

    if failure is not None:
        refer("REF-7", f"A step failed: {failure}")
    if note_has_instructions:
        refer("REF-8", RULES["REF-8"])
    if reopened:
        refer("REF-9", RULES["REF-9"])
    return hits


def decide(
    quote: MergedQuote | None,
    findings: list[CheckedFinding],
    *,
    note_has_instructions: bool = False,
    failure: str | None = None,
    reopened: bool = False,
) -> Decision:
    """The only place an outcome is chosen. No AI output can approve a quote.

    ``quote`` is ``None`` only when a step failed before the note was merged.
    """
    if quote is None and failure is None:
        raise ValueError("A quote is needed unless a step failed")

    risk = None if quote is None else score(quote.form)
    outcome: Outcome = "REFER"
    hits = _referrals(quote, risk, findings, note_has_instructions, failure, reopened)

    if not hits and quote is not None:
        # Read from the form itself, so a blank can never slip through as approved.
        missing = [field for field in FORM_FIELDS if getattr(quote.form, field) is None]
        if missing:
            outcome = "REQUEST_INFO"
            explanation = f"Missing: {', '.join(missing)}"
            hits = [RuleHit(rule_id="INF-1", points=0, explanation=explanation)]
        else:
            outcome = "AUTO_APPROVE"
            hits = [RuleHit(rule_id="APP-1", points=0, explanation=RULES["APP-1"])]

    return Decision(outcome=outcome, hits=hits, risk=risk)
