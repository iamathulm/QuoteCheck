"""Run a case through intake, merge, investigator, critic and the rules.

The order is fixed. The case is saved after every stage, and a stage already saved is
not run again, so a paused or interrupted case carries on where it stopped.
"""

import time
from collections.abc import Awaitable
from dataclasses import dataclass

from pydantic_ai.models import Model

from quotecheck.agents.critic import combine, critique
from quotecheck.agents.intake import extract
from quotecheck.agents.investigator import investigate
from quotecheck.agents.result import StageResult
from quotecheck.agents.tools import AgentDeps
from quotecheck.domain.merge import merge
from quotecheck.domain.models import Decision, Outcome
from quotecheck.domain.rules import decide
from quotecheck.guidelines.index import GuidelineIndex
from quotecheck.workflow.state import CaseState, CaseStatus, StageUsage
from quotecheck.workflow.store import CaseStore

_STATUS_FOR: dict[Outcome, CaseStatus] = {
    "AUTO_APPROVE": "APPROVED",
    "REQUEST_INFO": "AWAITING_INFO",
    "REFER": "AWAITING_REVIEW",
}


@dataclass
class PipelineDeps:
    model: Model
    guidelines: GuidelineIndex
    store: CaseStore
    stage_timeout_s: float


async def _run_stage[T](name: str, call: Awaitable[StageResult[T]]) -> tuple[T, list[StageUsage]]:
    started = time.perf_counter()
    result = await call
    if not result.requests:
        return result.output, []
    usage = StageUsage(
        stage=name,
        input_tokens=result.input_tokens,
        output_tokens=result.output_tokens,
        requests=result.requests,
        tool_calls=result.tool_calls,
        seconds=round(time.perf_counter() - started, 3),
    )
    return result.output, [usage]


async def _finish(state: CaseState, decision: Decision, deps: PipelineDeps) -> CaseState:
    asking = decision.outcome == "REQUEST_INFO" and state.merged is not None
    return await deps.store.save(
        state.model_copy(
            update={
                "decision": decision,
                "status": _STATUS_FOR[decision.outcome],
                "info_needed": state.merged.missing if asking else [],
            }
        )
    )


async def run_case(state: CaseState, deps: PipelineDeps) -> CaseState:
    """Carry a running case as far as it can go."""
    if state.status != "RUNNING":
        return state

    async def save(**changes: object) -> CaseState:
        return await deps.store.save(state.model_copy(update=changes))

    extraction = state.extraction
    if extraction is None:
        note = state.submission.broker_note
        extraction, usage = await _run_stage("intake", extract(note, deps.model))
        state = await save(extraction=extraction, usage=state.usage + usage)
    flagged = extraction.contains_instructions

    quote = state.merged
    if quote is None:
        quote = merge(state.submission.form, extraction.facts)
        state = await save(merged=quote)

    # Without findings, the only way to ask the broker is that nothing else is wrong.
    early = decide(quote, [], note_has_instructions=flagged)
    if early.outcome == "REQUEST_INFO":
        return await _finish(state, early, deps)

    case = AgentDeps(
        submission=state.submission,
        quote=quote,
        guidelines=deps.guidelines,
        prior_quotes=await deps.store.prior_quotes(
            state.submission.form.applicant_ref, before=state.created_at
        ),
    )

    investigation = state.investigation
    if investigation is None:
        call = investigate(case, deps.model)
        investigation, usage = await _run_stage("investigator", call)
        state = await save(investigation=investigation, usage=state.usage + usage)

    checked = state.checked
    if checked is None:
        call = critique(case, investigation, deps.model)
        review, usage = await _run_stage("critic", call)
        checked = combine(investigation, review)
        state = await save(checked=checked, usage=state.usage + usage)

    decision = decide(quote, checked, note_has_instructions=flagged)
    return await _finish(state, decision, deps)
