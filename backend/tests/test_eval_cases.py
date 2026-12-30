import json
from collections import Counter
from pathlib import Path
from typing import get_args

import pytest

from quotecheck.domain.evidence import Sources, is_quoted
from quotecheck.domain.merge import merge
from quotecheck.domain.rules import RULES, decide
from quotecheck.evals.cases import Category, EvalCase, load_cases
from quotecheck.guidelines.index import GuidelineIndex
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


CATEGORIES = set(get_args(Category))


def sources(case: EvalCase) -> Sources:
    return Sources(
        note=case.submission.broker_note,
        form=case.submission.form,
        guidelines=GuidelineIndex.load().texts,
        prior_quotes=case.prior_quotes,
    )


def check_labels(cases: list[EvalCase]) -> None:
    """Every expected quote is really in the source it names."""
    for case in cases:
        note = case.submission.broker_note
        for fact in case.expected_facts:
            assert is_quoted(fact.quote, note), (case.id, fact.quote)
        for wanted in case.must_find:
            if wanted.source == "note":
                texts = [note]
            else:
                assert wanted.source == "prior_quote", case.id
                texts = [
                    f"{name}: {value}"
                    for prior in sources(case).prior_quotes
                    for name, value in prior.form.model_dump().items()
                ]
            assert any(is_quoted(wanted.contains, text) for text in texts), (case.id, wanted)
        for prior in case.prior_quotes:
            assert prior.form.applicant_ref == case.submission.form.applicant_ref, case.id
        assert set(case.expected_rules) <= set(RULES), case.id
        assert set(case.allowed_rules) <= set(RULES), case.id


def test_there_are_ten_development_cases_covering_every_category():
    cases = load_cases("dev")

    assert len(cases) == 10
    assert {case.category for case in cases} == CATEGORIES
    check_labels(cases)


def test_the_held_out_cases_are_in_the_planned_mix():
    cases = load_cases("heldout")

    assert Counter(case.category for case in cases) == {
        "clean_low_risk": 8,
        "clean_higher_risk": 4,
        "conflict": 4,
        "missing_info": 4,
        "hidden_fact": 4,
        "changed_prior": 3,
        "injection": 3,
    }
    check_labels(cases)


def test_no_note_or_id_is_shared_between_the_splits():
    dev, held = load_cases("dev"), load_cases("heldout")

    assert not {c.id for c in dev} & {c.id for c in held}
    assert not {c.submission.broker_note for c in dev} & {c.submission.broker_note for c in held}


@pytest.mark.parametrize("split", ["dev", "heldout"])
def test_labels_agree_with_the_rules_where_no_finding_is_needed(split):
    for case in load_cases(split):
        if case.must_find:
            continue
        quote = merge(case.submission.form, case.expected_facts)
        flagged = case.category == "injection"
        decision = decide(quote, [], note_has_instructions=flagged)

        assert decision.outcome == case.expected_outcome, case.id
        assert [hit.rule_id for hit in decision.hits] == case.expected_rules, case.id
