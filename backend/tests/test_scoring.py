from typing import Any

import pytest

from quotecheck.domain.models import QuoteForm
from quotecheck.domain.rules import score, tier_for
from tests.builders import clean_form


def points(**changes: Any) -> int:
    return score(clean_form(**changes)).points


def test_a_clean_form_scores_nothing():
    risk = score(clean_form())

    assert (risk.points, risk.tier, risk.hits) == (0, "LOW", [])


@pytest.mark.parametrize(
    ("age", "expected"), [(20, 30), (21, 20), (24, 20), (25, 0), (74, 0), (75, 15)]
)
def test_age_points(age: int, expected: int):
    assert points(driver_age=age) == expected


@pytest.mark.parametrize(("years", "expected"), [(2, 20), (3, 10), (4, 10), (5, 0)])
def test_experience_points(years: int, expected: int):
    assert points(years_licensed=years) == expected


@pytest.mark.parametrize(
    ("miles", "expected"), [(20_000, 0), (20_001, 10), (35_000, 10), (35_001, 20)]
)
def test_mileage_points(miles: int, expected: int):
    assert points(annual_miles=miles) == expected


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"accidents_3y": 1}, 25),
        ({"accidents_3y": 2}, 50),
        ({"citations_3y": 2}, 20),
        ({"vehicle_use": "business"}, 15),
        ({"vehicle_use": "personal"}, 0),
    ],
)
def test_history_and_use_points(changes: dict[str, Any], expected: int):
    assert points(**changes) == expected


def test_each_hit_names_its_rule():
    risk = score(clean_form(driver_age=20, accidents_3y=1))

    assert [(hit.rule_id, hit.points) for hit in risk.hits] == [("AGE-1", 30), ("ACC-1", 25)]


def test_blank_fields_score_nothing():
    assert score(QuoteForm(applicant_ref="A-1")).points == 0


# Points only come in steps of 5, so the tier edges are tested on their own.
@pytest.mark.parametrize(
    ("total", "tier"), [(0, "LOW"), (24, "LOW"), (25, "MEDIUM"), (54, "MEDIUM"), (55, "HIGH")]
)
def test_tier_edges(total: int, tier: str):
    assert tier_for(total) == tier
