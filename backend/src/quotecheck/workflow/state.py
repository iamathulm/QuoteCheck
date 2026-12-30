"""Everything known about one case. It is saved after every stage."""

from datetime import UTC, datetime
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel

from quotecheck.agents.intake import NoteExtraction
from quotecheck.agents.investigator import Investigation
from quotecheck.agents.model import PROMPT_VERSION
from quotecheck.domain.models import (
    CheckedFinding,
    Decision,
    FormField,
    MergedQuote,
    Submission,
)

CaseStatus = Literal["RUNNING", "AWAITING_INFO", "AWAITING_REVIEW", "APPROVED", "DECLINED"]
ReviewAction = Literal["approve", "decline", "request_info"]


class StageUsage(BaseModel):
    """What one model stage cost."""

    stage: str
    input_tokens: int = 0
    output_tokens: int = 0
    requests: int = 0
    tool_calls: list[str] = []
    seconds: float = 0


class Review(BaseModel):
    """One action by an underwriter."""

    reviewer: str
    action: ReviewAction
    note: str = ""
    fields: list[FormField] = []
    at: datetime


class Amendment(BaseModel):
    """An answer the broker gave after submitting."""

    field: FormField
    before: int | str | None
    after: int | str
    by: str
    at: datetime


class CaseState(BaseModel):
    id: str
    status: CaseStatus = "RUNNING"
    submission: Submission
    created_by: str
    created_at: datetime
    updated_at: datetime
    # Goes up on every save, so two writers cannot overwrite each other.
    version: int = 1

    extraction: NoteExtraction | None = None
    merged: MergedQuote | None = None
    investigation: Investigation | None = None
    checked: list[CheckedFinding] | None = None
    decision: Decision | None = None
    failure: str | None = None

    usage: list[StageUsage] = []
    reviews: list[Review] = []
    amendments: list[Amendment] = []
    # The fields the broker is being asked for.
    info_needed: list[FormField] = []
    trace_id: str | None = None
    # Lets a resumed case carry on in the same trace.
    trace_parent: str | None = None
    model: str
    prompt_version: str

    @property
    def reopened(self) -> bool:
        """Whether an underwriter has sent it back to the broker."""
        return any(review.action == "request_info" for review in self.reviews)

    @classmethod
    def new(cls, submission: Submission, created_by: str, model: str) -> "CaseState":
        now = datetime.now(UTC)
        return cls(
            id=uuid4().hex,
            submission=submission,
            created_by=created_by,
            created_at=now,
            updated_at=now,
            model=model,
            prompt_version=PROMPT_VERSION,
        )
