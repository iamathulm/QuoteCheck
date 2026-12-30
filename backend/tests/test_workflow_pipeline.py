from datetime import timedelta

from pydantic_ai.messages import ToolReturnPart

from quotecheck.domain.models import Fact
from quotecheck.workflow.pipeline import run_case
from quotecheck.workflow.state import CaseState
from quotecheck.workflow.store import CaseStore
from tests.cases import (
    NO_VERDICTS,
    NOTHING,
    extraction,
    new_state,
    pipeline_deps,
)
from tests.scripted import Script


async def run(store: CaseStore, state: CaseState, script: Script) -> CaseState:
    await store.create(state)
    return await run_case(state, pipeline_deps(store, script.model))


async def test_a_clean_quote_is_approved_by_the_rules(store: CaseStore):
    state = await run(store, new_state(), Script(extraction(), NOTHING, NO_VERDICTS))

    assert state.status == "APPROVED"
    assert state.decision is not None and state.decision.outcome == "AUTO_APPROVE"
    assert [u.stage for u in state.usage] == ["intake", "investigator", "critic"]
    assert all(u.requests == 1 and u.seconds >= 0 for u in state.usage)
    assert await store.get(state.id) == state


async def test_a_conflict_waits_for_an_underwriter(store: CaseStore):
    fact = Fact(field="driver_age", value=22, quote="known to us for years")
    state = await run(store, new_state(), Script(extraction(fact), NOTHING, NO_VERDICTS))

    assert state.status == "AWAITING_REVIEW"
    assert state.decision is not None
    assert [hit.rule_id for hit in state.decision.hits] == ["REF-4"]


async def test_a_missing_field_waits_for_the_broker_without_investigating(store: CaseStore):
    script = Script(extraction())

    state = await run(store, new_state(annual_miles=None), script)

    assert (state.status, state.info_needed) == ("AWAITING_INFO", ["annual_miles"])
    assert state.investigation is None
    assert len(script.requests) == 1


async def test_an_empty_note_skips_intake(store: CaseStore):
    state = await run(store, new_state(note=""), Script(NOTHING, NO_VERDICTS))

    assert state.status == "APPROVED"
    assert [u.stage for u in state.usage] == ["investigator", "critic"]


async def test_stages_already_saved_are_not_repeated(store: CaseStore):
    script = Script(NOTHING, NO_VERDICTS)
    state = new_state().model_copy(update={"extraction": extraction()})

    state = await run(store, state, script)

    assert state.status == "APPROVED"
    assert len(script.requests) == 2


async def test_a_finished_case_is_left_alone(store: CaseStore):
    script = Script(NOTHING)
    state = new_state().model_copy(update={"status": "DECLINED"})

    assert await run(store, state, script) == state
    assert script.requests == []


async def test_the_investigator_can_see_earlier_quotes(store: CaseStore):
    earlier = new_state(citations_3y=2)
    earlier.created_at -= timedelta(days=30)
    await store.create(earlier)
    script = Script(extraction(), ("get_prior_quotes", {}), NOTHING, NO_VERDICTS)

    await run(store, new_state(), script)

    returned = [p for p in script.requests[2][-1].parts if isinstance(p, ToolReturnPart)]
    content = returned[0].content
    assert isinstance(content, list) and len(content) == 1
