"""Tracing with OpenTelemetry through Logfire.

Nothing is sent anywhere unless a Logfire token is set, and the application runs the
same without one.
"""

import os
import re
from collections.abc import Callable, Sequence
from typing import Any

import logfire
from fastapi import FastAPI
from opentelemetry.sdk.trace import SpanProcessor

from quotecheck.config import Settings

_KEY_VARIABLES = ("GROQ_API_KEY", "GOOGLE_API_KEY", "GEMINI_API_KEY", "LOGFIRE_TOKEN")
# Secrets that can be recognised by their shape, even if they are not ours.
_KEY_SHAPES = r"gsk_[A-Za-z0-9]{16,}|AIza[0-9A-Za-z_-]{30,}|Bearer\s+[A-Za-z0-9._~+/=-]{8,}"


def _redactor(settings: Settings) -> Callable[[Any], str]:
    """Replace secrets in any text on a span, error messages included.

    Logfire's own scrubbing leaves error messages and model messages alone.
    """
    known = [entry.token.get_secret_value() for entry in settings.tokens]
    known += [value for name in _KEY_VARIABLES if len(value := os.environ.get(name, "")) >= 8]
    pattern = re.compile("|".join([*map(re.escape, known), _KEY_SHAPES]))
    return lambda found: pattern.sub("[redacted]", found.value)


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
        scrubbing=logfire.ScrubbingOptions(transform_string=_redactor(settings)),
    )
    logfire.instrument_pydantic_ai(
        include_content=settings.trace_content, include_binary_content=False
    )
    if app is not None:
        # Endpoint arguments would put the broker's note into the trace.
        logfire.instrument_fastapi(
            app, capture_headers=False, request_attributes_mapper=lambda request, found: None
        )
