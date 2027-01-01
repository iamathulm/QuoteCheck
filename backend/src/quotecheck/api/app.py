"""The FastAPI application.

Run it from ``backend`` with
``uv run uvicorn --factory quotecheck.api.app:create_app``.
"""

from collections.abc import AsyncGenerator, Sequence
from contextlib import asynccontextmanager
from typing import Annotated

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from opentelemetry.sdk.trace import SpanProcessor
from pydantic_ai.models import Model

from quotecheck import __version__
from quotecheck.agents.model import build_model
from quotecheck.api import cases, evals
from quotecheck.api.auth import User, current_user
from quotecheck.config import Settings
from quotecheck.guidelines.index import GuidelineIndex
from quotecheck.telemetry import setup_telemetry
from quotecheck.workflow.pipeline import PipelineDeps
from quotecheck.workflow.review import InvalidRequest, WrongStatus
from quotecheck.workflow.runner import CaseRunner
from quotecheck.workflow.store import CaseStore, StaleCase

_ERROR_CODES: dict[type[Exception], int] = {WrongStatus: 409, StaleCase: 409, InvalidRequest: 422}


async def _refuse(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=_ERROR_CODES[type(error)])


def create_app(
    settings: Settings | None = None,
    model: Model | None = None,
    span_processors: Sequence[SpanProcessor] = (),
) -> FastAPI:
    """Tests pass a scripted ``model``, and ``span_processors`` to read the traces."""
    settings = settings or Settings()
    if model is None:
        # The provider and Logfire libraries read their keys from the environment.
        load_dotenv(".env")

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        chosen = model if model is not None else build_model(settings.model)
        store = CaseStore(settings.database_url)
        await store.init()
        deps = PipelineDeps(chosen, GuidelineIndex.load(), store, settings.stage_timeout_s)
        runner = CaseRunner(deps)
        app.state.store, app.state.runner = store, runner
        await runner.recover()
        try:
            yield
        finally:
            await runner.shutdown()
            await store.close()

    app = FastAPI(title="QuoteCheck", version=__version__, lifespan=lifespan)
    app.state.settings = settings
    setup_telemetry(app, settings, span_processors)
    app.include_router(cases.router)
    app.include_router(evals.router)
    for error_type in _ERROR_CODES:
        app.add_exception_handler(error_type, _refuse)

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/me")
    async def me(user: Annotated[User, Depends(current_user)]) -> User:
        """Who the token belongs to, so a client can show what that role may do."""
        return user

    return app
