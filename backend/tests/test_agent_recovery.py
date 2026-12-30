import pytest
from pydantic import BaseModel
from pydantic_ai import Agent
from pydantic_ai.exceptions import ModelHTTPError
from pydantic_ai.messages import ModelMessage, ModelResponse, ToolCallPart
from pydantic_ai.models.function import AgentInfo, FunctionModel

from quotecheck.agents.model import RecoveringModel, build_model


class Answer(BaseModel):
    value: int


def rejecting_once(code: str) -> FunctionModel:
    """Refuses the first request the way Groq does, then answers."""
    requests: list[int] = []

    def respond(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        requests.append(1)
        if len(requests) == 1:
            body = {"error": {"code": code, "failed_generation": "Thinking out loud"}}
            raise ModelHTTPError(400, "scripted", body)
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, {"value": 1})])

    return FunctionModel(respond)


async def test_a_reply_that_could_not_be_parsed_is_asked_for_again():
    model = RecoveringModel(rejecting_once("output_parse_failed"))

    run = await Agent(output_type=Answer).run("hi", model=model)

    assert run.output.value == 1
    assert run.usage.requests == 2


async def test_other_rejections_are_not_hidden():
    model = RecoveringModel(rejecting_once("context_length_exceeded"))

    with pytest.raises(ModelHTTPError):
        await Agent(output_type=Answer).run("hi", model=model)


def test_the_model_named_in_settings_is_built_with_the_recovery(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("GROQ_API_KEY", "not-a-real-key")

    model = build_model("groq:openai/gpt-oss-120b")

    assert isinstance(model, RecoveringModel)
    assert model.model_name == "openai/gpt-oss-120b"


def rate_limited(times: int, retry_after: float, requests: list[int]) -> RecoveringModel:
    """Answers 429 the given number of times, then succeeds."""

    def respond(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        requests.append(1)
        if len(requests) <= times:
            raise ModelHTTPError(429, "scripted", None, retry_after=retry_after)
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, {"value": 1})])

    return RecoveringModel(FunctionModel(respond))


async def test_a_short_rate_limit_is_waited_out():
    requests: list[int] = []

    run = await Agent(output_type=Answer).run("hi", model=rate_limited(2, 0.01, requests))

    assert (run.output.value, len(requests), run.usage.requests) == (1, 3, 1)


@pytest.mark.parametrize(("retry_after", "attempts"), [(0.01, 3), (3600, 1)])
async def test_a_rate_limit_is_not_waited_out_forever(retry_after: float, attempts: int):
    requests: list[int] = []

    with pytest.raises(ModelHTTPError):
        await Agent(output_type=Answer).run("hi", model=rate_limited(9, retry_after, requests))

    assert len(requests) == attempts
