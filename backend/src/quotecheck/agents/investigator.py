"""Look for risks the form does not show."""

from pydantic import BaseModel
from pydantic_ai import Agent, RunContext
from pydantic_ai.models import Model

from quotecheck.agents.checks import check_findings
from quotecheck.agents.model import INVESTIGATOR_LIMITS
from quotecheck.agents.prompts import CITATION_RULES, NOTE_WARNING, describe_case
from quotecheck.agents.result import StageResult, stage_result
from quotecheck.agents.tools import TOOLS, AgentDeps
from quotecheck.domain.models import Finding


class Investigation(BaseModel):
    findings: list[Finding]
    summary: str


INVESTIGATION_RULES = """Look for facts that change the risk and that the broker's form does \
not show: how the car is really used, licence suspensions, modifications, other drivers, \
answers that changed since an earlier quote, or a note that disagrees with the form.
Use the tools. search_guidelines tells you what the written guidelines say. get_prior_quotes \
shows earlier answers, so check it. score_what_if shows whether a different value would matter.
A finding is "material" if an underwriter should look at it before the quote is approved, and \
"minor" if it is only worth noting. Do not report a clean record or repeat the form. If there \
is nothing to report, return no findings.
The written rules already score age, years licensed, accidents, citations, yearly mileage, \
business use and vehicle value, from the form and from values filled in from the note. Such a \
value is not a finding on its own. Report it only if it disagrees with something else.
Give each finding its own short id, such as F-1, and finish with a two-sentence summary."""

INSTRUCTIONS = f"""You investigate a car insurance quote for an underwriter.
You report findings. You never approve or decline: written rules decide the outcome.
{NOTE_WARNING}
{INVESTIGATION_RULES}
{CITATION_RULES}"""

investigator_agent = Agent(
    name="investigator",
    output_type=Investigation,
    instructions=INSTRUCTIONS,
    deps_type=AgentDeps,
    tools=TOOLS,
    retries={"tools": 2, "output": 2},
)


@investigator_agent.output_validator
def _check(ctx: RunContext[AgentDeps], output: Investigation) -> Investigation:
    check_findings(output.findings, ctx.deps.sources())
    return output


async def investigate(deps: AgentDeps, model: Model) -> StageResult[Investigation]:
    run = await investigator_agent.run(
        describe_case(deps), deps=deps, model=model, usage_limits=INVESTIGATOR_LIMITS
    )
    return stage_result(run)
