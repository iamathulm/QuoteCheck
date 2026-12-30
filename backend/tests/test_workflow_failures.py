import asyncio

import pytest
from pydantic_ai.exceptions import ModelHTTPError
from pydantic_ai.messages import ModelMessage, ModelResponse
from pydantic_ai.models import Model
from pydantic_ai.models.function import AgentInfo, FunctionModel

from quotecheck.agents.investigator import Investigation
from quotecheck.agents.model import RecoveringModel
from quotecheck.domain.models import Fact
from quotecheck.workflow.pipeline import run_case
from quotecheck.workflow.state import CaseState
from quotecheck.workflow.store import CaseStore
from tests.builders import finding
from tests.cases import extraction, new_state, pipeline_deps
from tests.scripted import Script

KEY = "gsk_this_is_a_secret_key"


def raising(error: Exception) -> Model:
    def respond(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        raise error

    return RecoveringModel(FunctionModel(respond))


async def run(store: CaseStore, model: Model, timeout: float = 5, note: str = "n") -> CaseState:
    state = new_state(note=note)
    await store.create(state)
    return await run_case(state, pipeline_deps(store, model, timeout))


def assert_referred(state: CaseState, words: str) -> None:
    assert state.status == "AWAITING_REVIEW"
    assert state.decision is not None
    assert "REF-7" in [hit.rule_id for hit in state.decision.hits]
    assert state.failure is not None and words in state.failure


async def test_a_stage_that_hangs_times_out(store: CaseStore):
    async def hang(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        await asyncio.sleep(5)
        raise AssertionError("not reached")

    state = await run(store, FunctionModel(hang), timeout=0.05)

    assert_referred(state, "intake: timed out")
    assert await store.get(state.id) == state


async def test_a_long_rate_limit_is_not_waited_for(store: CaseStore):
    error = ModelHTTPError(429, "scripted", None, retry_after=3600)

    async with asyncio.timeout(1):
        state = await run(store, raising(error))

    assert_referred(state, "rate limit")


async def test_a_provider_error_goes_to_a_person(store: CaseStore):
    error = ModelHTTPError(500, "scripted", {"error": {"message": f"bad key {KEY}"}})

    state = await run(store, raising(error))

    assert_referred(state, "HTTP 500")
    assert KEY not in state.model_dump_json()


async def test_an_unexpected_error_is_named_without_its_message(store: CaseStore):
    state = await run(store, raising(KeyError(KEY)))

    assert_referred(state, "unexpected KeyError")
    assert KEY not in state.model_dump_json()


async def test_an_answer_that_stays_wrong_goes_to_a_person(store: CaseStore):
    invented = Fact(field="driver_age", value=30, quote="not in the note")

    state = await run(store, Script(extraction(invented)).model)

    assert_referred(state, "intake: the model did not give a usable answer")


@pytest.mark.parametrize("stage", ["investigator", "critic"])
async def test_work_done_before_a_failure_is_kept(store: CaseStore, stage: str):
    investigation = Investigation(findings=[finding(quote="careful")], summary="s")
    good = [extraction(), investigation]
    keep = 1 if stage == "investigator" else 2
    script = Script(*good[:keep], ("final_result", {"nonsense": True}))

    state = await run(store, script.model, note="careful")

    assert_referred(state, stage)
    assert state.extraction is not None and state.merged is not None
    assert (state.investigation is not None) == (stage == "critic")
    assert state.decision is not None and state.decision.risk is not None


@pytest.mark.parametrize(
    ("error", "traced"), [(KeyError("x"), True), (ModelHTTPError(500, "scripted", None), False)]
)
async def test_only_an_unexpected_error_is_logged_with_its_traceback(
    store: CaseStore, caplog: pytest.LogCaptureFixture, error: Exception, traced: bool
):
    await run(store, raising(error))

    (record,) = [r for r in caplog.records if r.name == "quotecheck.workflow.pipeline"]
    assert bool(record.exc_info) is traced
