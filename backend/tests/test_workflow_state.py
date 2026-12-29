from datetime import UTC, date, datetime

from quotecheck.agents.intake import NoteExtraction
from quotecheck.agents.investigator import Investigation
from quotecheck.domain.models import Conflict, Submission
from quotecheck.domain.rules import decide
from quotecheck.workflow.state import CaseState, Review, StageUsage
from tests.builders import checked, clean_form, merged

EXTRACTION = NoteExtraction(facts=[], contains_instructions=False)
NOTHING = Investigation(findings=[], summary="Nothing to report.")


def test_a_new_case_is_running_with_nothing_done_yet():
    state = CaseState.new(Submission(form=clean_form()), created_by="Asha", model="m")

    assert (state.status, state.version, state.created_by) == ("RUNNING", 1, "Asha")
    assert state.extraction is None and state.decision is None
    assert state.created_at.tzinfo is not None
    assert state.id != CaseState.new(Submission(form=clean_form()), "Asha", "m").id


def test_a_full_state_survives_a_json_round_trip():
    conflict = Conflict(field="driver_age", form_value=40, note_value=22, quote="22")
    quote = merged().model_copy(update={"conflicts": [conflict]})
    review = Review(
        reviewer="Ben",
        action="request_info",
        note="Confirm the miles",
        fields=["annual_miles"],
        at=datetime(2026, 12, 29, tzinfo=UTC),
    )
    state = CaseState.new(Submission(form=clean_form(), broker_note="n"), "Asha", "m").model_copy(
        update={
            "status": "AWAITING_INFO",
            "extraction": EXTRACTION,
            "merged": quote,
            "investigation": NOTHING,
            "checked": [checked()],
            "decision": decide(quote, [checked()]),
            "failure": "investigator timed out",
            "usage": [StageUsage(stage="intake", requests=1, tool_calls=["x"], seconds=1.5)],
            "reviews": [review],
            "info_needed": ["annual_miles"],
            "trace_id": "abc",
        }
    )

    assert CaseState.model_validate_json(state.model_dump_json()) == state
    assert date(2026, 12, 29) == state.reviews[0].at.date()
