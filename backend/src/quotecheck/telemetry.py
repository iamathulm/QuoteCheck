"""Tracing with OpenTelemetry through Logfire.

Nothing is sent anywhere unless a Logfire token is set, and the application runs the
same without one.
"""

from collections.abc import Sequence

import logfire
from fastapi import FastAPI
from opentelemetry.sdk.trace import SpanProcessor

from quotecheck.config import Settings


def setup_telemetry(
    app: FastAPI | None, settings: Settings, span_processors: Sequence[SpanProcessor] = ()
) -> None:
    """``span_processors`` receive the spans as well, which the tests use."""
    logfire.configure(
        send_to_logfire="if-token-present",
        service_name="quotecheck",
        console=False,
        inspect_arguments=False,
        additional_span_processors=list(span_processors),
    )
    logfire.instrument_pydantic_ai(
        include_content=settings.trace_content, include_binary_content=False
    )
    if app is not None:
        logfire.instrument_fastapi(app, capture_headers=False)
