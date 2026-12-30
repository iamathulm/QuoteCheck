"""The decision record: what was decided about a case, and on what grounds."""

from datetime import datetime

from pydantic import BaseModel

from quotecheck.domain.changes import Change, what_would_change
from quotecheck.domain.models import (
    CheckedFinding,
    Conflict,
    Finding,
    FormField,
    Outcome,
    QuoteForm,
    Risk,
    RuleHit,
)
from quotecheck.workflow.review import WrongStatus
from quotecheck.workflow.state import Amendment, CaseState, CaseStatus, Review

# Referrals that come from what was found, which changing the form would not remove.
_FROM_EVIDENCE = {"REF-4", "REF-5", "REF-6", "REF-8"}


class UsageTotals(BaseModel):
    input_tokens: int
    output_tokens: int
    requests: int
    tool_calls: int
    seconds: float


class DecisionRecord(BaseModel):
    case_id: str
    applicant_ref: str
    created_by: str
    created_at: datetime
    status: CaseStatus
    outcome: Outcome
    rules: list[RuleHit]
    risk: Risk | None
    # "rules" or the underwriter's name, once the case is approved or declined.
    closed_by: str | None
    closed_at: datetime | None

    form: QuoteForm
    filled_from_note: list[FormField]
    broker_note: str
    conflicts: list[Conflict]
    amendments: list[Amendment]
    info_needed: list[FormField]

    findings: list[CheckedFinding]
    # Findings the critic rejected. They do not count towards the decision.
    dropped: list[CheckedFinding]
    # Findings from a case that failed before the critic saw them.
    unchecked: list[Finding]

    changes: list[list[Change]]
    no_changes_reason: str | None

    failure: str | None
    reviews: list[Review]
    usage: UsageTotals
    model: str
    prompt_version: str
    trace_id: str | None
    ai_summary: str | None


def _changes(state: CaseState) -> tuple[list[list[Change]], str | None]:
    """What would have led to approval, or why nothing would."""
    decision, quote = state.decision, state.merged
    if decision is None or decision.outcome != "REFER":
        return [], None
    if state.failure is not None or quote is None:
        return [], "A step failed, so no change to the quote would approve it."
    if state.reopened:
        return [], "An underwriter asked for information, so only a person can approve it."

    flagged = state.extraction is not None and state.extraction.contains_instructions
    changes = what_would_change(quote, state.checked or [], note_has_instructions=flagged)
    if changes:
        return changes, None
    if _FROM_EVIDENCE.intersection(hit.rule_id for hit in decision.hits):
        return [], (
            "It was referred because of what was found in the broker's note, "
            "so changing the form would not approve it."
        )
    if quote.missing:
        return [], "Some fields are still blank, so changing the others would not approve it."
    return [], "Changing one or two of the listed fields would not be enough to approve it."


def _closed(state: CaseState) -> tuple[str | None, datetime | None]:
    if state.status not in ("APPROVED", "DECLINED"):
        return None, None
    if state.reviews:
        return state.reviews[-1].reviewer, state.reviews[-1].at
    return "rules", state.updated_at


def build_record(state: CaseState) -> DecisionRecord:
    """Raises ``WrongStatus`` for a case that has not been decided."""
    decision = state.decision
    if state.status == "RUNNING" or decision is None:
        raise WrongStatus("The case has not been decided yet.")

    quote, checked = state.merged, state.checked
    changes, no_changes_reason = _changes(state)
    closed_by, closed_at = _closed(state)
    unchecked: list[Finding] = []
    if checked is None and state.investigation is not None:
        unchecked = state.investigation.findings

    return DecisionRecord(
        case_id=state.id,
        applicant_ref=state.submission.form.applicant_ref,
        created_by=state.created_by,
        created_at=state.created_at,
        status=state.status,
        outcome=decision.outcome,
        rules=decision.hits,
        risk=decision.risk,
        closed_by=closed_by,
        closed_at=closed_at,
        form=quote.form if quote else state.submission.form,
        filled_from_note=quote.filled_from_note if quote else [],
        broker_note=state.submission.broker_note,
        conflicts=quote.conflicts if quote else [],
        amendments=state.amendments,
        info_needed=state.info_needed,
        findings=[c for c in checked or [] if c.verdict.verdict != "not_supported"],
        dropped=[c for c in checked or [] if c.verdict.verdict == "not_supported"],
        unchecked=unchecked,
        changes=changes,
        no_changes_reason=no_changes_reason,
        failure=state.failure,
        reviews=state.reviews,
        usage=UsageTotals(
            input_tokens=sum(u.input_tokens for u in state.usage),
            output_tokens=sum(u.output_tokens for u in state.usage),
            requests=sum(u.requests for u in state.usage),
            tool_calls=sum(len(u.tool_calls) for u in state.usage),
            seconds=round(sum(u.seconds for u in state.usage), 3),
        ),
        model=state.model,
        prompt_version=state.prompt_version,
        trace_id=state.trace_id,
        ai_summary=state.investigation.summary if state.investigation else None,
    )
