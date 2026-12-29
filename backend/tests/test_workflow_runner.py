import asyncio

import pytest

from quotecheck.workflow import runner as runner_module
from quotecheck.workflow.runner import CaseRunner
from quotecheck.workflow.store import CaseStore
from tests.cases import NO_VERDICTS, NOTHING, extraction, new_state, pipeline_deps
from tests.scripted import Script


def runner_for(store: CaseStore, script: Script, max_concurrent: int = 2) -> CaseRunner:
    return CaseRunner(pipeline_deps(store, script.model), max_concurrent)


async def add_cases(store: CaseStore, count: int) -> list[str]:
    states = [new_state() for _ in range(count)]
    for state in states:
        await store.create(state)
    return [state.id for state in states]


class Gate:
    """Stands in for the pipeline: records calls and holds them until opened."""

    def __init__(self) -> None:
        self.calls: list[str] = []
        self.active = self.most = 0
        self.open = asyncio.Event()

    async def __call__(self, state, deps):
        self.calls.append(state.id)
        self.active += 1
        self.most = max(self.most, self.active)
        try:
            await self.open.wait()
        finally:
            self.active -= 1
        return state

    async def until(self, calls: int) -> None:
        async with asyncio.timeout(2):
            while len(self.calls) < calls:
                await asyncio.sleep(0.001)


@pytest.fixture
def gate(monkeypatch: pytest.MonkeyPatch) -> Gate:
    fake = Gate()
    monkeypatch.setattr(runner_module, "run_case", fake)
    return fake


async def test_an_interrupted_case_is_finished_without_repeating_stages(store: CaseStore):
    state = new_state().model_copy(update={"extraction": extraction()})
    await store.create(state)
    script = Script(NOTHING, NO_VERDICTS)
    runner = runner_for(store, script)

    await runner.recover()
    await runner.wait()

    finished = await store.get(state.id)
    assert finished is not None and finished.status == "APPROVED"
    assert len(script.requests) == 2


async def test_only_running_cases_are_recovered(store: CaseStore, gate: Gate):
    done = new_state().model_copy(update={"status": "APPROVED"})
    running = new_state()
    await store.create(done)
    await store.create(running)
    runner = runner_for(store, Script(NOTHING))
    gate.open.set()

    await runner.recover()
    await runner.wait()

    assert gate.calls == [running.id]


async def test_starting_the_same_case_twice_runs_its_stages_once(store: CaseStore):
    (case_id,) = await add_cases(store, 1)
    script = Script(extraction(), NOTHING, NO_VERDICTS)
    runner = runner_for(store, script)

    runner.start(case_id)
    runner.start(case_id)
    await runner.wait()

    assert len(script.requests) == 3


async def test_a_start_while_running_is_not_lost(store: CaseStore, gate: Gate):
    (case_id,) = await add_cases(store, 1)
    runner = runner_for(store, Script(NOTHING))
    runner.start(case_id)
    await gate.until(1)

    runner.start(case_id)
    gate.open.set()
    await runner.wait()

    assert gate.calls == [case_id, case_id]


async def test_only_so_many_cases_run_at_once(store: CaseStore, gate: Gate):
    runner = runner_for(store, Script(NOTHING), max_concurrent=2)
    for case_id in await add_cases(store, 4):
        runner.start(case_id)
    await gate.until(2)
    await asyncio.sleep(0.05)
    assert len(gate.calls) == 2

    gate.open.set()
    await runner.wait()

    assert (len(gate.calls), gate.most) == (4, 2)


async def test_shutting_down_leaves_unfinished_cases_to_be_recovered(store: CaseStore, gate: Gate):
    ids = await add_cases(store, 3)
    runner = runner_for(store, Script(NOTHING), max_concurrent=1)
    for case_id in ids:
        runner.start(case_id)
    await gate.until(1)

    async with asyncio.timeout(2):
        await runner.shutdown()

    assert [c.status for c in await store.list()] == ["RUNNING"] * 3


async def test_a_case_that_crashes_does_not_stop_the_others(
    store: CaseStore, monkeypatch: pytest.MonkeyPatch
):
    ran: list[str] = []

    async def crash_first(state, deps):
        ran.append(state.id)
        if len(ran) == 1:
            raise RuntimeError("boom")

    monkeypatch.setattr(runner_module, "run_case", crash_first)
    runner = runner_for(store, Script(NOTHING), max_concurrent=1)
    for case_id in await add_cases(store, 2):
        runner.start(case_id)

    await runner.wait()

    assert len(ran) == 2
