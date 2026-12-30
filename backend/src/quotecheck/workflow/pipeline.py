"""Run a case through intake, merge, investigator, critic and the rules.

The order is fixed. The case is saved after every stage, and a stage already saved is
not run again, so a paused or interrupted case carries on where it stopped.
"""

import asyncio
import logging
import time
from collections.abc import Awaitable
from dataclasses import dataclass

from pydantic_ai.exceptions import (
    AgentRunError,
    ModelAPIError,
    ModelHTTPError,
    UnexpectedModelBehavior,
    UsageLimitExceeded,
    UserError,
)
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


logger = logging.getLogger(__name__)


class StageFailed(Exception):
    """A stage could not finish. The message is safe to store and show."""


@dataclass
class PipelineDeps:
    model: Model
    guidelines: GuidelineIndex
    store: CaseStore
    stage_timeout_s: float


def _reason(error: Exception, timeout_s: float) -> str:
    """Why a stage failed. Never the error's own message, which could hold a secret."""
    match error:
        case TimeoutError():
            return f"timed out after {timeout_s:g} seconds"
        case ModelHTTPError(status_code=429):
            return "the model's rate limit was reached"
        case ModelHTTPError():
            return f"the model provider returned HTTP {error.status_code}"
        case UsageLimitExceeded():
            return "used up its request limit"
        case UnexpectedModelBehavior():
            return "the model did not give a usable answer"
        case ModelAPIError():
            return "could not reach the model"
        case UserError():
            return "the model is not set up correctly"
        case _:
            return f"unexpected {type(error).__name__}"


async def _run_stage[T](
    name: str, call: Awaitable[StageResult[T]], timeout_s: float
) -> tuple[T, list[StageUsage]]:
    started = time.perf_counter()
    try:
        async with asyncio.timeout(timeout_s):
            result = await call
    except Exception as error:
        reason = _reason(error, timeout_s)
        # A traceback only for the unexpected: a provider error can echo what was sent.
        expected = isinstance(error, (AgentRunError, TimeoutError, UserError))
        logger.warning("Stage %s failed: %s", name, reason, exc_info=not expected)
        raise StageFailed(f"{name}: {reason}") from error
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

    timeout = deps.stage_timeout_s
    try:
        extraction = state.extraction
        if extraction is None:
            note = state.submission.broker_note
            extraction, usage = await _run_stage("intake", extract(note, deps.model), timeout)
            state = await save(extraction=extraction, usage=state.usage + usage)
        flagged = extraction.contains_instructions

        quote = state.merged
        if quote is None:
            quote = merge(state.submission.form, extraction.facts)
            state = await save(merged=quote)

        # Without findings, the only way to ask the broker is that nothing else is wrong.
        early = decide(quote, [], note_has_instructions=flagged, reopened=state.reopened)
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
            investigation, usage = await _run_stage("investigator", call, timeout)
            state = await save(investigation=investigation, usage=state.usage + usage)

        checked = state.checked
        if checked is None:
            call = critique(case, investigation, deps.model)
            review, usage = await _run_stage("critic", call, timeout)
            checked = combine(investigation, review)
            state = await save(checked=checked, usage=state.usage + usage)

        decision = decide(quote, checked, note_has_instructions=flagged, reopened=state.reopened)
        return await _finish(state, decision, deps)
    except StageFailed as failed:
        flagged = state.extraction is not None and state.extraction.contains_instructions
        decision = decide(
            state.merged,
            state.checked or [],
            note_has_instructions=flagged,
            failure=str(failed),
            reopened=state.reopened,
        )
        failed_state = state.model_copy(update={"failure": str(failed)})
        return await _finish(failed_state, decision, deps)
