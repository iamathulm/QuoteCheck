"""One agent that does the whole job, to compare the pipeline against."""

from pydantic import BaseModel
from pydantic_ai import Agent, RunContext
from pydantic_ai.models import Model

from quotecheck.agents.checks import check_findings
from quotecheck.agents.intake import EXTRACTION_RULES, NoteExtraction, check_facts
from quotecheck.agents.investigator import INVESTIGATION_RULES, Investigation
from quotecheck.agents.model import INVESTIGATOR_LIMITS
from quotecheck.agents.prompts import CITATION_RULES, NOTE_WARNING, describe_case
from quotecheck.agents.result import StageResult, stage_result
from quotecheck.agents.tools import TOOLS, AgentDeps


class SingleOutput(BaseModel):
    extraction: NoteExtraction
    investigation: Investigation


INSTRUCTIONS = f"""You review a car insurance quote for an underwriter.
You report facts and findings. You never approve or decline: written rules decide the outcome.
{NOTE_WARNING}
First, under "extraction", read the broker's note.
{EXTRACTION_RULES}
Second, under "investigation", investigate the quote.
{INVESTIGATION_RULES}
{CITATION_RULES}"""

single_agent = Agent(
    name="single",
    output_type=SingleOutput,
    instructions=INSTRUCTIONS,
    deps_type=AgentDeps,
    tools=TOOLS,
    retries={"tools": 2, "output": 2},
)


@single_agent.output_validator
def _check(ctx: RunContext[AgentDeps], output: SingleOutput) -> SingleOutput:
    check_facts(output.extraction.facts, ctx.deps.submission.broker_note)
    check_findings(output.investigation.findings, ctx.deps.sources())
    return output


async def run_single(deps: AgentDeps, model: Model) -> StageResult[SingleOutput]:
    run = await single_agent.run(
        describe_case(deps), deps=deps, model=model, usage_limits=INVESTIGATOR_LIMITS
    )
    return stage_result(run)
