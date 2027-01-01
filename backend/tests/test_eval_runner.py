from pathlib import Path

import pytest
from pydantic_ai.exceptions import ModelHTTPError
from pydantic_ai.messages import ModelMessage, ModelResponse
from pydantic_ai.models.function import AgentInfo, FunctionModel

from quotecheck.evals.__main__ import main
from quotecheck.evals.cases import load_cases
from quotecheck.evals.runner import run_evals
from tests.eval_models import Answers

CASES = load_cases("dev")[:5]


class Limited(Answers):
    """Fails with an HTTP error once it has answered ``after`` requests."""

    def __init__(self, after: int, status: int = 429) -> None:
        super().__init__()
        self.after, self.status = after, status

    def respond(self, messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        if self.calls >= self.after:
            raise ModelHTTPError(self.status, "scripted", {})
        return super().respond(messages, info)


async def run(tmp_path: Path, model, arms=("single",), **options):
    return await run_evals(
        CASES, arms, model, "scripted", tmp_path, say=lambda line: None, **options
    )


async def test_a_second_run_makes_no_model_calls(tmp_path: Path):
    first, second = Answers(), Answers()

    done = await run(tmp_path, first.model, arms=("workflow", "single"))
    again = await run(tmp_path, second.model, arms=("workflow", "single"))

    assert first.calls > 0
    assert second.calls == 0
    assert again.results == done.results
    assert (len(again.results), again.remaining, again.stopped) == (10, 0, None)


async def test_a_new_prompt_version_runs_again(tmp_path: Path):
    await run(tmp_path, Answers().model, prompt_version="1")
    answers = Answers()

    done = await run(tmp_path, answers.model, prompt_version="2")

    assert answers.calls == 5
    assert {result.prompt_version for result in done.results} == {"2"}


async def test_each_repeat_is_run_on_its_own(tmp_path: Path):
    answers = Answers()

    done = await run(tmp_path, answers.model, repeat=2)

    assert (answers.calls, len(done.results)) == (10, 10)
    assert {result.repeat for result in done.results} == {0, 1}


async def test_a_stopped_run_carries_on_where_it_left_off(tmp_path: Path):
    first = Limited(after=2)

    stopped = await run(tmp_path, first.model)
    answers = Answers()
    finished = await run(tmp_path, answers.model)

    assert (len(stopped.results), stopped.remaining) == (2, 3)
    assert "rate limit" in (stopped.stopped or "")
    assert answers.calls == 3
    assert (len(finished.results), finished.remaining) == (5, 0)


@pytest.mark.parametrize("status", [401, 503])
async def test_a_provider_outage_is_not_counted_as_a_result(tmp_path: Path, status: int):
    done = await run(tmp_path, Limited(after=0, status=status).model, arms=("workflow",))

    assert (done.results, done.remaining) == ([], 5)
    assert str(status) in (done.stopped or "")
    assert list(tmp_path.glob("*.json")) == []


async def test_a_model_that_answers_badly_is_a_result(tmp_path: Path):
    def nonsense(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        return ModelResponse(parts=[])

    done = await run(tmp_path, FunctionModel(nonsense, model_name="scripted"))

    assert (len(done.results), done.stopped) == (5, None)
    assert all(result.state.failure for result in done.results)


def command(tmp_path: Path, *extra: str) -> list[str]:
    folders = ["--cache", str(tmp_path / "cache"), "--out", str(tmp_path / "results")]
    return ["run", "--split", "dev", "--arm", "single", *folders, *extra]


def test_the_command_exits_3_when_a_limit_stops_it(tmp_path: Path, capsys):
    assert main(command(tmp_path), model=Limited(after=4).model) == 3
    assert "6 of 10 runs remain" in capsys.readouterr().out
    assert main(command(tmp_path), model=Answers().model) == 0


def test_the_command_can_run_chosen_cases(tmp_path: Path):
    answers = Answers()

    assert main(command(tmp_path, "--case", "dev-turbo"), model=answers.model) == 0
    assert answers.calls == 1
