"""A test server with a scripted model that answers each agent by what it asks for."""

import asyncio
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
from opentelemetry.sdk.trace import SpanProcessor
from pydantic_ai.messages import ModelMessage, ModelResponse, ToolCallPart
from pydantic_ai.models import Model
from pydantic_ai.models.function import AgentInfo, FunctionModel

from quotecheck.api.app import create_app
from quotecheck.config import ApiToken, Settings
from tests.builders import CLEAN_FORM, finding
from tests.cases import NOTE

BROKER = {"Authorization": "Bearer broker-token-0123456789"}
UNDERWRITER = {"Authorization": "Bearer underwriter-token-0123456789"}


def settings_for(folder: Path, **changes: Any) -> Settings:
    return Settings(
        _env_file=None,
        **changes,
        database_url=f"sqlite+aiosqlite:///{(folder / 'api.db').as_posix()}",
        tokens=[
            ApiToken(name="Asha", role="broker", token="broker-token-0123456789"),
            ApiToken(name="Ben", role="underwriter", token="underwriter-token-0123456789"),
        ],
    )


def scripted_agents(find: str | None = None) -> FunctionModel:
    """Intake reads nothing. The investigator reports ``find`` if given, and is upheld."""
    findings = [] if find is None else [finding(quote=find).model_dump(mode="json")]
    verdicts = [{"finding_id": f["id"], "verdict": "supported", "reason": "r"} for f in findings]

    def respond(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        output = info.output_tools[0]
        wanted = output.parameters_json_schema["properties"]
        if "facts" in wanted:
            answer: dict[str, Any] = {"facts": [], "contains_instructions": False}
        elif "verdicts" in wanted:
            answer = {"verdicts": verdicts, "missed": []}
        else:
            answer = {"findings": findings, "summary": "s"}
        return ModelResponse(parts=[ToolCallPart(output.name, answer)])

    return FunctionModel(respond)


def hanging_model() -> FunctionModel:
    async def hang(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        await asyncio.sleep(30)
        raise AssertionError("not reached")

    return FunctionModel(hang)


def client(
    folder: Path, model: Model, span_processors: Sequence[SpanProcessor] = (), **changes: Any
) -> TestClient:
    settings = settings_for(folder, **changes)
    return TestClient(create_app(settings, model=model, span_processors=span_processors))


def quote(note: str = NOTE, **form: Any) -> dict[str, Any]:
    return {"form": {**CLEAN_FORM, **form}, "broker_note": note}


def submit(api: TestClient, body: dict[str, Any] | None = None) -> str:
    response = api.post("/api/cases", json=body or quote(), headers=BROKER)
    assert response.status_code == 202, response.text
    return response.json()["id"]


def settled(api: TestClient, case_id: str) -> dict[str, Any]:
    """Poll until the case stops running."""
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        case = api.get(f"/api/cases/{case_id}", headers=BROKER).json()
        if case["status"] != "RUNNING":
            return case
        time.sleep(0.01)
    raise AssertionError("The case did not finish")
