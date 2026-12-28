from concurrent.futures import ThreadPoolExecutor

import pytest

from quotecheck.domain.evidence import Sources, find_invalid
from quotecheck.domain.models import EvidenceRef
from quotecheck.guidelines.index import GuidelineIndex
from tests.builders import clean_form


@pytest.fixture(scope="module")
def index() -> GuidelineIndex:
    return GuidelineIndex.load()


def test_every_guideline_is_loaded(index: GuidelineIndex):
    assert sorted(index.texts) == [f"GL-{number:02}" for number in range(1, 13)]


@pytest.mark.parametrize(
    ("query", "guideline"),
    [
        ("uber driver", "GL-08"),
        ("food delivery", "GL-08"),
        ("delivering food at weekends", "GL-08"),
        ("speeding tickets", "GL-04"),
        ("suspended licence", "GL-10"),
        ("turbo modification", "GL-09"),
    ],
)
def test_the_most_relevant_guideline_comes_first(index: GuidelineIndex, query: str, guideline: str):
    assert index.search(query)[0].id == guideline


def test_a_hit_has_a_title_and_an_excerpt_that_can_be_quoted(index: GuidelineIndex):
    hit = index.search("food delivery")[0]
    quote = EvidenceRef(source="guideline", ref=hit.id, quote=hit.excerpt)

    assert hit.title == "Ride-share and delivery driving"
    assert hit.excerpt in index.texts[hit.id]
    assert find_invalid([quote], Sources("", clean_form(), index.texts, [])) == []


@pytest.mark.parametrize("query", ["zebra", "", "   ", "the of and"])
def test_a_query_that_matches_nothing_returns_nothing(index: GuidelineIndex, query: str):
    assert index.search(query) == []


@pytest.mark.parametrize("query", ['" OR *', "title:accident NEAR(", "-^({[", "AND NOT"])
def test_search_syntax_in_a_query_is_harmless(index: GuidelineIndex, query: str):
    index.search(query)


def test_the_number_of_hits_can_be_limited(index: GuidelineIndex):
    assert len(index.search("driver vehicle", limit=2)) == 2
    assert index.search("driver", limit=0) == []
    assert index.search("driver", limit=-1) == []


def test_search_works_from_another_thread(index: GuidelineIndex):
    # Agent tools run in worker threads.
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(index.search, ["food delivery"] * 20))

    assert all(hits[0].id == "GL-08" for hits in results)
