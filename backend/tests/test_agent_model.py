import os

import pytest
from pydantic_ai import Agent

from quotecheck.agents.model import INVESTIGATOR_LIMITS, PROMPT_VERSION, SINGLE_CALL_LIMITS


async def test_tests_cannot_reach_a_real_model(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("GROQ_API_KEY", "not-a-real-key")

    with pytest.raises(RuntimeError, match="ALLOW_MODEL_REQUESTS"):
        await Agent().run("hello", model="groq:openai/gpt-oss-120b")


def test_every_agent_has_a_request_limit():
    assert INVESTIGATOR_LIMITS.request_limit == 8
    assert SINGLE_CALL_LIMITS.request_limit == 3
    assert PROMPT_VERSION.isdigit()


def test_the_library_does_not_check_for_updates_over_the_network():
    import quotecheck.agents  # noqa: F401

    assert os.environ["PYDANTIC_AI_NO_VERSION_CHECK"] == "1"
    assert os.environ["PYDANTIC_AI_NO_BANNER"] == "1"
