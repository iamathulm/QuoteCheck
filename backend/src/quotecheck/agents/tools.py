"""Tools the investigating agents may use. All of them only read."""

from dataclasses import dataclass

from pydantic import ValidationError
from pydantic_ai import ModelRetry, RunContext

from quotecheck.domain.evidence import Sources
from quotecheck.domain.models import (
    FormField,
    MergedQuote,
    PriorQuote,
    QuoteForm,
    Risk,
    Submission,
)
from quotecheck.domain.rules import score
from quotecheck.guidelines.index import GuidelineHit, GuidelineIndex


@dataclass
class AgentDeps:
    """What an agent knows about one case."""

    submission: Submission
    quote: MergedQuote | None
    guidelines: GuidelineIndex
    prior_quotes: list[PriorQuote]

    def sources(self) -> Sources:
        """What evidence may quote. "form" means what the broker typed."""
        return Sources(
            note=self.submission.broker_note,
            form=self.submission.form,
            guidelines=self.guidelines.texts,
            prior_quotes=self.prior_quotes,
        )


def search_guidelines(ctx: RunContext[AgentDeps], query: str) -> list[GuidelineHit]:
    """Search the written underwriting guidelines.

    Args:
        query: A few words describing the risk, such as "food delivery".
    """
    return ctx.deps.guidelines.search(query)


def get_prior_quotes(ctx: RunContext[AgentDeps]) -> list[PriorQuote]:
    """Earlier submissions for this applicant, which may show changed answers.

    To cite one, use source "prior_quote" and ref "prior:N", where N is its position
    in this list starting at 0, and quote one value such as "accidents_3y: 1".
    """
    # The applicant reference is free text that no agent needs.
    return [
        prior.model_copy(update={"form": prior.form.model_copy(update={"applicant_ref": "hidden"})})
        for prior in ctx.deps.prior_quotes
    ]


def score_what_if(ctx: RunContext[AgentDeps], changes: dict[FormField, int | str]) -> Risk:
    """Score the form with some values changed, to see whether a detail matters.

    Args:
        changes: Form fields and the values to try, such as {"vehicle_use": "business"}.
    """
    quote = ctx.deps.quote
    form = quote.form if quote else ctx.deps.submission.form
    try:
        changed = QuoteForm.model_validate({**form.model_dump(), **changes})
    except ValidationError as error:
        problems = "; ".join(f"{e['loc'][0]}: {e['msg']}" for e in error.errors())
        raise ModelRetry(f"Those values are not allowed. {problems}") from error
    return score(changed)


TOOLS = [search_guidelines, get_prior_quotes, score_what_if]
