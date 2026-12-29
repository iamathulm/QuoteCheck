from datetime import date

import pytest
from pydantic_ai import ModelRetry, RunContext
from pydantic_ai.models.test import TestModel
from pydantic_ai.usage import RunUsage

from quotecheck.agents.tools import (
    AgentDeps,
    get_prior_quotes,
    score_what_if,
    search_guidelines,
)
from quotecheck.domain.models import PriorQuote, Submission
from quotecheck.guidelines.index import GuidelineIndex
from tests.builders import clean_form, merged

PRIOR = PriorQuote(submitted_on=date(2026, 3, 1), form=clean_form(accidents_3y=1))


def context(deps: AgentDeps) -> RunContext[AgentDeps]:
    return RunContext(deps=deps, model=TestModel(), usage=RunUsage())


@pytest.fixture
def deps() -> AgentDeps:
    return AgentDeps(
        submission=Submission(form=clean_form(driver_age=None), broker_note="Aged 40."),
        quote=merged(),
        guidelines=GuidelineIndex.load(),
        prior_quotes=[PRIOR],
    )


def test_search_returns_matching_guidelines(deps: AgentDeps):
    assert search_guidelines(context(deps), "uber driver")[0].id == "GL-08"


def test_prior_quotes_are_returned_without_the_applicant_reference(deps: AgentDeps):
    (prior,) = get_prior_quotes(context(deps))

    assert (prior.submitted_on, prior.form.accidents_3y) == (PRIOR.submitted_on, 1)
    assert prior.form.applicant_ref == "hidden"
    assert PRIOR.form.applicant_ref == "A-1"


def test_what_if_scores_a_changed_form(deps: AgentDeps):
    risk = score_what_if(context(deps), {"accidents_3y": 2})

    assert (risk.points, risk.tier) == (50, "MEDIUM")


def test_what_if_leaves_the_quote_unchanged(deps: AgentDeps):
    score_what_if(context(deps), {"accidents_3y": 2})

    assert deps.quote is not None
    assert deps.quote.form.accidents_3y == 0


def test_what_if_asks_for_a_retry_on_an_impossible_value(deps: AgentDeps):
    with pytest.raises(ModelRetry, match="driver_age"):
        score_what_if(context(deps), {"driver_age": 5})


def test_what_if_uses_the_brokers_form_before_merging(deps: AgentDeps):
    deps.quote = None

    assert score_what_if(context(deps), {"vehicle_use": "business"}).points == 15


def test_evidence_from_the_form_means_the_brokers_form(deps: AgentDeps):
    sources = deps.sources()

    # The note filled the age in, so it is not something the broker entered.
    assert sources.form.driver_age is None
    assert sources.note == "Aged 40."
    assert sources.prior_quotes == [PRIOR]
    assert "GL-08" in sources.guidelines
