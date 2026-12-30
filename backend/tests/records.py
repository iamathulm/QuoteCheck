"""Finished cases, decided by the real rules, for record and Markdown tests."""

from datetime import UTC, datetime
from typing import Any

from quotecheck.agents.investigator import Investigation
from quotecheck.domain.merge import merge
from quotecheck.domain.models import CheckedFinding, Fact, QuoteForm, Submission
from quotecheck.domain.rules import decide
from quotecheck.workflow.state import CaseState, CaseStatus, Review, StageUsage
from tests.builders import clean_form

SUMMARY = "The note suggests delivery driving."
_STATUS = {"AUTO_APPROVE": "APPROVED", "REQUEST_INFO": "AWAITING_INFO", "REFER": "AWAITING_REVIEW"}


def decided(
    *findings: CheckedFinding,
    note: str = "Careful driver.",
    facts: tuple[Fact, ...] = (),
    failure: str | None = None,
    reviews: tuple[Review, ...] = (),
    status: CaseStatus | None = None,
    **form: Any,
) -> CaseState:
    submitted: QuoteForm = clean_form(**form)
    quote = merge(submitted, list(facts))
    reopened = any(review.action == "request_info" for review in reviews)
    decision = decide(quote, list(findings), failure=failure, reopened=reopened)
    state = CaseState.new(
        Submission(form=submitted, broker_note=note), created_by="Asha", model="scripted"
    )
    investigation = Investigation(findings=[f.finding for f in findings], summary=SUMMARY)
    usage = [
        StageUsage(stage="intake", input_tokens=10, output_tokens=2, requests=1, seconds=0.5),
        StageUsage(
            stage="investigator",
            input_tokens=30,
            output_tokens=5,
            requests=2,
            tool_calls=["search_guidelines"],
            seconds=1.25,
        ),
    ]
    return state.model_copy(
        update={
            "status": status or _STATUS[decision.outcome],
            "merged": quote,
            "investigation": investigation,
            "checked": list(findings),
            "decision": decision,
            "failure": failure,
            "usage": usage,
            "reviews": list(reviews),
            "trace_id": "0af7651916cd43dd8448eb211c80319c",
        }
    )


def review(action: str, note: str = "", reviewer: str = "Uma") -> Review:
    return Review(reviewer=reviewer, action=action, note=note, at=datetime.now(UTC))  # ty: ignore[invalid-argument-type]
