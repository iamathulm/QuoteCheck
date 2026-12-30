import logfire
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from logfire.testing import TestExporter

from tests.tracing import finished, record_to


def test_works_with_no_logfire_token_and_sends_nothing(exporter: TestExporter):
    app = FastAPI()

    @app.get("/ping")
    def ping() -> str:
        return "pong"

    record_to(exporter, app)
    response = TestClient(app).get("/ping")

    assert response.status_code == 200
    assert not logfire.DEFAULT_LOGFIRE_INSTANCE.config.token
    assert any("/ping" in span.name for span in finished(exporter))


def test_the_server_can_be_built_with_no_token(exporter: TestExporter):
    from quotecheck.api.app import create_app
    from quotecheck.config import Settings
    from tests.api import scripted_agents

    app = create_app(Settings(_env_file=None), model=scripted_agents())

    assert TestClient(app).get("/health").status_code == 200


def test_a_blank_logfire_token_is_the_same_as_none(
    exporter: TestExporter, monkeypatch: pytest.MonkeyPatch
):
    # What copying .env.example leaves behind.
    monkeypatch.setenv("LOGFIRE_TOKEN", "")

    record_to(exporter)
    logfire.info("still works")

    assert not logfire.DEFAULT_LOGFIRE_INSTANCE.config.token
    assert [span.name for span in finished(exporter)] == ["still works"]
