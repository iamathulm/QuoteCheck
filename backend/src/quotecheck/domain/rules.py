"""The written rules. Every decision the application makes comes from here.

The numbers are made up for this project and are not real underwriting guidance.
"""

from quotecheck.domain.models import QuoteForm, Risk, RuleHit, Tier

RULES: dict[str, str] = {
    "AGE-1": "Points for drivers under 25 or 75 and over",
    "EXP-1": "Points for drivers licensed under 5 years",
    "ACC-1": "Points for each accident in 3 years",
    "CIT-1": "Points for each citation in 3 years",
    "MIL-1": "Points for more than 20,000 miles a year",
    "USE-1": "Points for business use",
}

MEDIUM_FROM = 25
HIGH_FROM = 55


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
