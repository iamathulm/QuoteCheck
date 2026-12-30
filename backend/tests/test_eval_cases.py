import json
from pathlib import Path

import pytest

from quotecheck.evals.cases import EvalCase, load_cases
from tests.builders import CLEAN_FORM


def case(case_id: str) -> dict:
    return {
        "id": case_id,
        "category": "clean_low_risk",
        "submission": {"form": CLEAN_FORM, "broker_note": "Careful driver."},
        "expected_outcome": "AUTO_APPROVE",
        "expected_rules": ["APP-1"],
    }


def test_reads_the_cases_of_a_split(tmp_path: Path):
    (tmp_path / "dev.json").write_text(json.dumps([case("a"), case("b")]), encoding="utf-8")

    cases = load_cases("dev", tmp_path)

    assert [c.id for c in cases] == ["a", "b"]
    assert isinstance(cases[0], EvalCase)
    assert (cases[0].expected_facts, cases[0].must_find, cases[0].prior_quotes) == ([], [], [])


def test_duplicate_ids_raise(tmp_path: Path):
    (tmp_path / "dev.json").write_text(json.dumps([case("a"), case("a")]), encoding="utf-8")

    with pytest.raises(ValueError, match="a"):
        load_cases("dev", tmp_path)
