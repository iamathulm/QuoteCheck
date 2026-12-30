"""Run one case through the workflow, or through the single agent it is compared with."""

from datetime import UTC, datetime, time
from typing import Literal, get_args

from pydantic_ai.models import Model

from quotecheck.agents.single import run_single
from quotecheck.agents.tools import AgentDeps
from quotecheck.domain.merge import merge
from quotecheck.domain.models import CheckedFinding, PriorQuote, Verdict
from quotecheck.domain.rules import decide
from quotecheck.evals.cases import EvalCase
from quotecheck.evals.scoring import EvalOutput
from quotecheck.guidelines.index import GuidelineIndex
from quotecheck.workflow.pipeline import (
    STATUS_FOR,
    PipelineDeps,
    StageFailed,
    run_case,
    run_stage,
)
from quotecheck.workflow.state import CaseState
from quotecheck.workflow.store import CaseStore

Arm = Literal["workflow", "single"]
ARMS: tuple[Arm, ...] = get_args(Arm)
# Long, because a stage may spend minutes waiting out a free tier's rate limit.
STAGE_TIMEOUT_S = 600


def _earlier(case: EvalCase, prior: PriorQuote, model: str) -> CaseState:
    """An earlier quote as the store would hold it."""
    submission = case.submission.model_copy(update={"form": prior.form, "broker_note": ""})
    state = CaseState.new(submission, "eval", model)
    at = datetime.combine(prior.submitted_on, time(12), UTC)
    return state.model_copy(update={"status": "APPROVED", "created_at": at, "updated_at": at})


async def _workflow(case: EvalCase, model: Model, timeout_s: float) -> CaseState:
    store = CaseStore("sqlite+aiosqlite:///:memory:")
    await store.init()
    try:
        for prior in case.prior_quotes:
            await store.create(_earlier(case, prior, model.model_name))
        state = CaseState.new(case.submission, "eval", model.model_name)
        await store.create(state)
        deps = PipelineDeps(model, GuidelineIndex.load(), store, timeout_s)
        return await run_case(state, deps)
    finally:
        await store.close()


async def _single(case: EvalCase, model: Model, timeout_s: float) -> CaseState:
    """One agent reads and investigates. There is no critic, so every finding counts."""
    state = CaseState.new(case.submission, "eval", model.model_name)
    deps = AgentDeps(
        submission=case.submission,
        quote=None,
        guidelines=GuidelineIndex.load(),
        prior_quotes=sorted(case.prior_quotes, key=lambda p: p.submitted_on, reverse=True),
    )
    try:
        output, usage = await run_stage("single", run_single(deps, model), timeout_s)
    except StageFailed as failed:
        decision = decide(None, [], failure=str(failed))
        changes: dict[str, object] = {"failure": str(failed)}
    else:
        quote = merge(case.submission.form, output.extraction.facts)
        checked = [
            CheckedFinding(
                finding=item,
                verdict=Verdict(finding_id=item.id, verdict="supported", reason="Not checked"),
                origin="investigator",
            )
            for item in output.investigation.findings
        ]
        flagged = output.extraction.contains_instructions
        decision = decide(quote, checked, note_has_instructions=flagged)
        changes = {
            "extraction": output.extraction,
            "merged": quote,
            "investigation": output.investigation,
            "checked": checked,
            "usage": usage,
        }
    return state.model_copy(
        update={**changes, "decision": decision, "status": STATUS_FOR[decision.outcome]}
    )


async def run_arm(
    case: EvalCase, arm: Arm, model: Model, timeout_s: float = STAGE_TIMEOUT_S
) -> EvalOutput:
    run = _workflow if arm == "workflow" else _single
    return EvalOutput(state=await run(case, model, timeout_s))
