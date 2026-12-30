import json
from pathlib import Path

import pytest
from logfire.testing import TestExporter
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from pydantic_ai.exceptions import ModelHTTPError
from pydantic_ai.messages import ModelMessage, ModelResponse
from pydantic_ai.models.function import AgentInfo, FunctionModel

from tests import api as helpers
from tests.api import BROKER, quote, settled, submit
from tests.tracing import finished

API_KEY = "gsk_abcdefghijklmnopqrstuvwxyz0123456789"
OTHER_KEY = "gsk_ZYXWVUTSRQPONMLKJIHGFEDCBA9876543210"
TOKEN = BROKER["Authorization"].removeprefix("Bearer ")
NOTE = "Delivers parcels on Tuesdays."


def everything(exporter: TestExporter) -> str:
    """All the text in all the spans."""
    return json.dumps(
        [
            [
                span.name,
                dict(span.attributes or {}),
                [[event.name, dict(event.attributes or {})] for event in span.events],
                span.status.description,
                dict(span.resource.attributes),
            ]
            for span in finished(exporter)
        ],
        default=str,
    )


def leaking_provider() -> FunctionModel:
    """A provider that repeats secrets back in its error."""

    def respond(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        message = f"Invalid key {API_KEY} or {OTHER_KEY} for {TOKEN}"
        raise ModelHTTPError(401, "scripted", {"error": {"message": message}})

    return FunctionModel(respond)


def full_run(tmp_path: Path, exporter: TestExporter, model: FunctionModel, **settings) -> str:
    processors = [SimpleSpanProcessor(exporter)]
    with helpers.client(tmp_path, model, processors, **settings) as api:
        case_id = submit(api, quote(NOTE))
        settled(api, case_id)
        api.get("/api/cases", headers=BROKER)
    return everything(exporter)


@pytest.mark.parametrize("content", [False, True])
def test_no_span_holds_a_token_or_an_api_key(
    tmp_path: Path, exporter: TestExporter, monkeypatch: pytest.MonkeyPatch, content: bool
):
    monkeypatch.setenv("GROQ_API_KEY", API_KEY)

    text = full_run(tmp_path, exporter, leaking_provider(), trace_content=content)

    assert "stage.intake" in text
    for secret in (API_KEY, OTHER_KEY, TOKEN):
        assert secret not in text


def test_the_note_stays_out_of_traces_by_default(tmp_path: Path, exporter: TestExporter):
    text = full_run(tmp_path, exporter, helpers.scripted_agents())

    assert "stage.intake" in text
    assert NOTE not in text


def test_the_note_is_traced_when_asked_for(tmp_path: Path, exporter: TestExporter):
    text = full_run(tmp_path, exporter, helpers.scripted_agents(), trace_content=True)

    assert NOTE in text


def test_a_provider_error_that_repeats_the_note_does_not_put_it_in_a_trace(
    tmp_path: Path, exporter: TestExporter
):
    def respond(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        raise ModelHTTPError(400, "scripted", {"error": {"failed_generation": NOTE}})

    text = full_run(tmp_path, exporter, FunctionModel(respond))

    assert "stage.intake" in text
    assert NOTE not in text
