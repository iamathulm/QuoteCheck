"""What a person can do to a paused case. Saving and running are up to the caller."""

from collections.abc import Sequence
from datetime import UTC, datetime

from pydantic import ValidationError

from quotecheck.domain.models import FormField, QuoteForm
from quotecheck.workflow.state import (
    Amendment,
    CaseState,
    CaseStatus,
    Review,
    ReviewAction,
)

_STATUS_AFTER: dict[ReviewAction, CaseStatus] = {
    "approve": "APPROVED",
    "decline": "DECLINED",
    "request_info": "AWAITING_INFO",
}


class WrongStatus(Exception):
    """The case is not waiting for this."""


class InvalidRequest(Exception):
    """What was sent cannot be used."""


def _require(state: CaseState, status: CaseStatus) -> None:
    if state.status != status:
        raise WrongStatus(f"The case is {state.status}, not {status}.")


def supply_info(state: CaseState, fields: dict[FormField, int | str], by: str) -> CaseState:
    """Add the answers asked for and set the case running again from the merge."""
    _require(state, "AWAITING_INFO")
    if not fields:
        raise InvalidRequest("Give at least one field.")
    unasked = [field for field in fields if field not in state.info_needed]
    if unasked:
        raise InvalidRequest(f"Not asked for: {', '.join(unasked)}")
    try:
        form = QuoteForm.model_validate({**state.submission.form.model_dump(), **fields})
    except ValidationError as error:
        problems = "; ".join(f"{e['loc'][0]}: {e['msg']}" for e in error.errors())
        raise InvalidRequest(problems) from error

    now = datetime.now(UTC)
    changes = [
        Amendment(
            field=field,
            before=getattr(state.submission.form, field),
            after=getattr(form, field),
            by=by,
            at=now,
        )
        for field in fields
    ]
    # The note has not changed, so what intake read from it still stands.
    return state.model_copy(
        update={
            "submission": state.submission.model_copy(update={"form": form}),
            "status": "RUNNING",
            "amendments": [*state.amendments, *changes],
            "info_needed": [],
            "merged": None,
            "investigation": None,
            "checked": None,
            "decision": None,
            "failure": None,
        }
    )


def apply_review(
    state: CaseState,
    reviewer: str,
    action: ReviewAction,
    note: str,
    fields: Sequence[FormField] = (),
) -> CaseState:
    """Record an underwriter's action. Only a person can decline."""
    _require(state, "AWAITING_REVIEW")
    note = note.strip()
    if action == "decline" and not note:
        raise InvalidRequest("A decline needs a reason.")
    asked = list(dict.fromkeys(fields)) if action == "request_info" else []
    if action == "request_info" and not asked:
        raise InvalidRequest("Say which fields are needed.")

    review = Review(reviewer=reviewer, action=action, note=note, fields=asked, at=datetime.now(UTC))
    return state.model_copy(
        update={
            "status": _STATUS_AFTER[action],
            "reviews": [*state.reviews, review],
            "info_needed": asked,
        }
    )
