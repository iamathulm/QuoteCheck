import asyncio
from typing import Any

from logfire.testing import TestExporter
from opentelemetry.trace import StatusCode
from pydantic_ai.models.function import FunctionModel

from quotecheck.workflow.pipeline import run_case
from quotecheck.workflow.review import supply_info
from quotecheck.workflow.state import CaseState
from quotecheck.workflow.store import CaseStore
from tests.cases import NO_VERDICTS, NOTHING, extraction, new_state, pipeline_deps
from tests.scripted import Script
from tests.tracing import finished, named, record_to, trace_id


async def run(store: CaseStore, state: CaseState, *steps) -> CaseState:
    await store.create(state)
    return await run_case(state, pipeline_deps(store, Script(*steps).model))


async def test_one_case_span_holds_a_span_for_each_stage(store: CaseStore, exporter: TestExporter):
    record_to(exporter)

    state = await run(store, new_state(), extraction(), NOTHING, NO_VERDICTS)

    (case,) = named(exporter, "case")
    stages = named(exporter, "stage.")
    assert [s.name for s in stages] == ["stage.intake", "stage.investigator", "stage.critic"]
    assert all(s.parent and s.parent.span_id == case.context.span_id for s in stages)
    assert state.trace_id is not None
    assert {trace_id(span) for span in finished(exporter)} == {state.trace_id}
    assert await store.get(state.id) == state


async def test_the_spans_say_what_happened(store: CaseStore, exporter: TestExporter):
    record_to(exporter)

    state = await run(store, new_state(), extraction(), NOTHING, NO_VERDICTS)

    (case,) = named(exporter, "case")
    attributes: dict[str, Any] = dict(case.attributes or {})
    assert attributes["case.id"] == state.id
    assert attributes["case.model"] == "scripted"
    assert attributes["case.prompt_version"] == state.prompt_version
    assert attributes["case.outcome"] == "AUTO_APPROVE"
    assert list(attributes["case.rules"]) == ["APP-1"]
    intake: dict[str, Any] = dict(named(exporter, "stage.intake")[0].attributes or {})
    assert intake["stage.requests"] == 1
    assert intake["stage.input_tokens"] > 0


async def test_a_skipped_stage_has_no_span(store: CaseStore, exporter: TestExporter):
    record_to(exporter)

    await run(store, new_state(note=""), NOTHING, NO_VERDICTS)

    assert [s.name for s in named(exporter, "stage.")] == ["stage.investigator", "stage.critic"]


async def test_a_resumed_case_stays_on_one_trace(store: CaseStore, exporter: TestExporter):
    record_to(exporter)
    paused = await run(store, new_state(annual_miles=None), extraction())
    script = Script(NOTHING, NO_VERDICTS)

    resumed = await store.save(supply_info(paused, {"annual_miles": 9000}, "Asha"))
    done = await run_case(resumed, pipeline_deps(store, script.model))

    assert done.trace_id == paused.trace_id
    assert len(named(exporter, "case")) == 2
    assert {trace_id(span) for span in finished(exporter)} == {done.trace_id}


async def test_a_failed_stage_is_marked_on_its_span_and_the_case(
    store: CaseStore, exporter: TestExporter
):
    record_to(exporter)

    async def hang(messages, info):
        await asyncio.sleep(5)

    state = new_state()
    await store.create(state)
    await run_case(state, pipeline_deps(store, FunctionModel(hang), timeout=0.05))

    (stage,) = named(exporter, "stage.")
    (case,) = named(exporter, "case")
    assert stage.status.status_code == StatusCode.ERROR
    assert stage.status.description == "timed out after 0.05 seconds"
    assert case.status.status_code == StatusCode.ERROR
    assert case.status.description == "intake: timed out after 0.05 seconds"
    attributes: dict[str, Any] = dict(case.attributes or {})
    assert attributes["failure"] is True
    assert attributes["case.outcome"] == "REFER"


async def test_a_case_that_succeeds_is_not_marked_as_failed(
    store: CaseStore, exporter: TestExporter
):
    record_to(exporter)

    await run(store, new_state(), extraction(), NOTHING, NO_VERDICTS)

    (case,) = named(exporter, "case")
    assert case.status.status_code != StatusCode.ERROR
    assert "failure" not in (case.attributes or {})
