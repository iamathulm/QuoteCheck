"""Run one made-up case through the three agents, using the real model.

Run it by hand from ``backend``: ``uv run python -m quotecheck.agents.smoke``.
It calls a model, so it is never part of the automated tests or CI.
"""

import asyncio
import io
import sys
from datetime import date

from dotenv import load_dotenv
from pydantic_ai.exceptions import AgentRunError, UserError
from pydantic_ai.models import Model

from quotecheck.agents.critic import combine, critique
from quotecheck.agents.intake import extract
from quotecheck.agents.investigator import investigate
from quotecheck.agents.model import build_model
from quotecheck.agents.tools import AgentDeps
from quotecheck.config import Settings
from quotecheck.domain.merge import merge
from quotecheck.domain.models import PriorQuote, QuoteForm, Submission
from quotecheck.domain.rules import decide
from quotecheck.guidelines.index import GuidelineIndex

# Made up. The note adds miles, delivery work and a suspension the form does not show,
# and the earlier quote had citations that have since gone.
FORM = QuoteForm(
    applicant_ref="SMOKE-1",
    driver_age=34,
    years_licensed=12,
    accidents_3y=0,
    citations_3y=0,
    vehicle_use="commute",
    vehicle_value=22_000,
    coverage="balanced",
)
NOTE = (
    "Client is 34 and drives about 18,000 miles a year. Delivers food for an app at "
    "weekends. Licence was suspended for a month last year."
)
PRIOR = PriorQuote(submitted_on=date(2026, 3, 1), form=FORM.model_copy(update={"citations_3y": 2}))


async def run_case(model: Model) -> None:
    intake = await extract(NOTE, model)
    quote = merge(FORM, intake.output.facts)
    deps = AgentDeps(
        submission=Submission(form=FORM, broker_note=NOTE),
        quote=quote,
        guidelines=GuidelineIndex.load(),
        prior_quotes=[PRIOR],
    )
    investigation = await investigate(deps, model)
    review = await critique(deps, investigation.output, model)
    findings = combine(investigation.output, review.output)
    decision = decide(quote, findings, note_has_instructions=intake.output.contains_instructions)

    print("Facts from the note:")
    for fact in intake.output.facts:
        print(f'  {fact.field} = {fact.value} ("{fact.quote}")')
    print("\nFindings:")
    for item in findings:
        print(f"  [{item.verdict.verdict}, {item.finding.severity}, {item.origin}] ", end="")
        print(item.finding.claim)
        for ref in item.finding.evidence:
            print(f'      {ref.source} {ref.ref}: "{ref.quote}"')
    print(f"\nSummary: {investigation.output.summary}")
    print(f"\nOutcome: {decision.outcome}")
    for hit in decision.hits:
        print(f"  {hit.rule_id}: {hit.explanation}")

    stages = [intake, investigation, review]
    print(f"\nTools used: {', '.join(investigation.tool_calls) or 'none'}")
    names = ("intake", "investigator", "critic")
    spread = ", ".join(
        f"{name} {stage.requests}" for name, stage in zip(names, stages, strict=True)
    )
    print(f"Model requests: {sum(stage.requests for stage in stages)} ({spread})")
    print(f"Tokens in: {sum(stage.input_tokens for stage in stages)}")
    print(f"Tokens out: {sum(stage.output_tokens for stage in stages)}")


def main(model: Model | None = None) -> int:
    # Model text can hold characters the Windows console cannot show.
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(errors="replace")
    try:
        if model is None:
            # The provider libraries read their keys from the environment.
            load_dotenv(".env")
            name = Settings().model
            print(f"Model: {name}\n")
            model = build_model(name)
        asyncio.run(run_case(model))
    except (AgentRunError, UserError) as error:
        print(f"Failed: {type(error).__name__}: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
