"""The case endpoints."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from quotecheck.agents.model import PROMPT_VERSION
from quotecheck.api.auth import User, current_user, require_role
from quotecheck.domain.models import FormField, Outcome, Submission
from quotecheck.record import DecisionRecord, build_record
from quotecheck.record_markdown import to_markdown
from quotecheck.workflow.review import apply_review, supply_info
from quotecheck.workflow.state import CaseState, CaseStatus, ReviewAction
from quotecheck.workflow.store import StaleCase

router = APIRouter(prefix="/api/cases", tags=["cases"])

AnyUser = Annotated[User, Depends(current_user)]
Underwriter = Annotated[User, Depends(require_role("underwriter"))]


class Submitted(BaseModel):
    id: str
    status: CaseStatus


class CaseSummary(BaseModel):
    """One line of the case list. The broker's note is left to the detail view."""

    id: str
    status: CaseStatus
    applicant_ref: str
    outcome: Outcome | None
    created_by: str
    created_at: datetime
    updated_at: datetime
    version: int


class CaseDetail(CaseState):
    # Empty until the case has been decided.
    record: DecisionRecord | None


class InfoRequest(BaseModel):
    fields: dict[FormField, int | str]


class ReviewRequest(BaseModel):
    action: ReviewAction
    note: str = Field(default="", max_length=2000)
    fields: list[FormField] = []
    # The version the underwriter was looking at.
    version: int


async def _load(request: Request, case_id: str) -> CaseState:
    state = await request.app.state.store.get(case_id)
    if state is None:
        raise HTTPException(404, "No such case")
    return state


@router.post("", status_code=202)
async def submit(submission: Submission, request: Request, user: AnyUser) -> Submitted:
    state = CaseState.new(submission, user.name, request.app.state.settings.model)
    await request.app.state.store.create(state)
    request.app.state.runner.start(state.id)
    return Submitted(id=state.id, status=state.status)


@router.get("")
async def list_cases(
    request: Request,
    user: AnyUser,
    status: CaseStatus | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> list[CaseSummary]:
    states = await request.app.state.store.list(status=status, limit=limit)
    return [
        CaseSummary(
            id=state.id,
            status=state.status,
            applicant_ref=state.submission.form.applicant_ref,
            outcome=state.decision.outcome if state.decision else None,
            created_by=state.created_by,
            created_at=state.created_at,
            updated_at=state.updated_at,
            version=state.version,
        )
        for state in states
    ]


@router.get("/{case_id}")
async def get_case(case_id: str, request: Request, user: AnyUser) -> CaseDetail:
    state = await _load(request, case_id)
    decided = state.status != "RUNNING" and state.decision is not None
    return CaseDetail(**dict(state), record=build_record(state) if decided else None)


@router.get("/{case_id}/record.md", response_class=PlainTextResponse)
async def record_markdown(case_id: str, request: Request, user: AnyUser) -> PlainTextResponse:
    record = build_record(await _load(request, case_id))
    return PlainTextResponse(to_markdown(record), media_type="text/markdown; charset=utf-8")


@router.post("/{case_id}/info", status_code=202)
async def add_info(case_id: str, body: InfoRequest, request: Request, user: AnyUser) -> CaseState:
    state = await _load(request, case_id)
    # The stages still to run use today's model and prompts, so record those.
    current = {"model": request.app.state.settings.model, "prompt_version": PROMPT_VERSION}
    resumed = supply_info(state, body.fields, user.name).model_copy(update=current)
    saved = await request.app.state.store.save(resumed)
    request.app.state.runner.start(saved.id)
    return saved


@router.post("/{case_id}/review")
async def review_case(
    case_id: str, body: ReviewRequest, request: Request, user: Underwriter
) -> CaseState:
    state = await _load(request, case_id)
    if state.version != body.version:
        raise StaleCase("The case has changed since you opened it. Read it again.")
    reviewed = apply_review(state, user.name, body.action, body.note, body.fields)
    return await request.app.state.store.save(reviewed)
