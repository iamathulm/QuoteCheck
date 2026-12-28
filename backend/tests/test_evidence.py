from datetime import date

import pytest

from quotecheck.domain.evidence import Sources, find_invalid, normalise
from quotecheck.domain.models import EvidenceRef, EvidenceSource, PriorQuote
from tests.builders import clean_form

GUIDELINE = "# GL-08: Ride-share\n\nFood delivery and ride-share driving\nneed an underwriter."


def ref(source: EvidenceSource, name: str, quote: str) -> EvidenceRef:
    return EvidenceRef(source=source, ref=name, quote=quote)


def sources(note: str = "") -> Sources:
    return Sources(
        note=note,
        form=clean_form(annual_miles=12_000, accidents_3y=None),
        guidelines={"GL-08": GUIDELINE},
        prior_quotes=[PriorQuote(submitted_on=date(2026, 3, 1), form=clean_form(accidents_3y=2))],
    )


def is_valid(reference: EvidenceRef, note: str = "") -> bool:
    return find_invalid([reference], sources(note)) == []


def test_normalise_evens_out_quote_marks_and_line_breaks():
    assert normalise("“two\n  crashes”") == normalise('"two crashes"')


def test_normalise_evens_out_dashes_apostrophes_and_case():
    assert normalise("Driver\u2019s\u00a0ride\u2013share") == normalise("driver's ride-share")


@pytest.mark.parametrize("quote", ["two  crashes", "Two crashes", "had two\ncrashes"])
def test_a_quote_from_the_note_is_valid(quote: str):
    assert is_valid(ref("note", "note", quote), note="had two crashes")


@pytest.mark.parametrize("quote", ["three crashes", "  ", "two crash"])
def test_a_quote_the_note_does_not_contain_is_invalid(quote: str):
    assert not is_valid(ref("note", "note", quote), note="had two crashes")


def test_part_of_a_number_does_not_count_as_a_quote():
    assert not is_valid(ref("note", "note", "2 crashes"), note="had 12 crashes")


def test_a_guideline_quote_may_span_a_line_break():
    assert is_valid(ref("guideline", "GL-08", "ride-share driving need an underwriter"))


@pytest.mark.parametrize("quote", ["12000", "annual_miles: 12000"])
def test_a_form_quote_is_the_value_of_the_named_field(quote: str):
    assert is_valid(ref("form", "annual_miles", quote))


@pytest.mark.parametrize(
    ("field", "quote"),
    [("annual_miles", "12"), ("accidents_3y", "0"), ("applicant_ref", "A-1"), ("nope", "0")],
)
def test_a_form_quote_that_is_not_the_whole_value_is_invalid(field: str, quote: str):
    assert not is_valid(ref("form", field, quote))


def test_a_prior_quote_is_cited_one_whole_field_at_a_time():
    assert is_valid(ref("prior_quote", "prior:0", "accidents_3y: 2"))
    assert is_valid(ref("prior_quote", "prior:0", "submitted_on: 2026-03-01"))
    assert not is_valid(ref("prior_quote", "prior:0", "accidents_3y: 0"))
    assert not is_valid(ref("prior_quote", "prior:0", "2"))


@pytest.mark.parametrize(
    ("source", "name"),
    [
        ("guideline", "GL-99"),
        ("prior_quote", "prior:1"),
        ("prior_quote", "prior:-1"),
        ("prior_quote", "latest"),
        ("note", "form"),
    ],
)
def test_an_unknown_source_is_invalid(source: EvidenceSource, name: str):
    assert not is_valid(ref(source, name, "had two crashes"), note="had two crashes")


def test_only_the_invalid_references_are_returned():
    good = ref("note", "note", "two crashes")
    bad = ref("note", "note", "no crashes")

    assert find_invalid([good, bad], sources(note="had two crashes")) == [bad]


@pytest.mark.parametrize("quote", [".", ",", "-", '"', "..."])
def test_punctuation_alone_is_not_evidence(quote: str):
    assert not is_valid(ref("note", "note", quote), note='Fine driver, - no "issues"... at all.')
