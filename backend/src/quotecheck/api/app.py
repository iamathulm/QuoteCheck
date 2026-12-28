"""The FastAPI application."""

from fastapi import FastAPI

from quotecheck import __version__
from quotecheck.config import Settings


def create_app(settings: Settings | None = None) -> FastAPI:
    app = FastAPI(title="QuoteCheck", version=__version__)
    app.state.settings = settings or Settings()

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
