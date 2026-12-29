"""Builders for workflow and API tests."""

from typing import Any

from pydantic_ai.models import Model

from quotecheck.agents.critic import Critique
from quotecheck.agents.intake import NoteExtraction
from quotecheck.agents.investigator import Investigation
from quotecheck.domain.models import Fact, Submission
from quotecheck.guidelines.index import GuidelineIndex
from quotecheck.workflow.pipeline import PipelineDeps
from quotecheck.workflow.state import CaseState
from quotecheck.workflow.store import CaseStore
from tests.builders import clean_form

NOTE = "Careful driver, known to us for years."
NOTHING = Investigation(findings=[], summary="Nothing to report.")
NO_VERDICTS = Critique(verdicts=[], missed=[])


def extraction(*facts: Fact, instructions: bool = False) -> NoteExtraction:
    return NoteExtraction(facts=list(facts), contains_instructions=instructions)


def new_state(note: str = NOTE, **form: Any) -> CaseState:
    submission = Submission(form=clean_form(**form), broker_note=note)
    return CaseState.new(submission, created_by="Asha", model="scripted")


def pipeline_deps(store: CaseStore, model: Model, timeout: float = 5) -> PipelineDeps:
    return PipelineDeps(
        model=model, guidelines=GuidelineIndex.load(), store=store, stage_timeout_s=timeout
    )
