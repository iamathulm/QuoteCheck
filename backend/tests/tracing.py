"""Set tracing up for a test and read back what it recorded."""

from logfire.testing import TestExporter
from opentelemetry.sdk.trace import ReadableSpan
from opentelemetry.sdk.trace.export import SimpleSpanProcessor

from quotecheck.config import Settings
from quotecheck.telemetry import setup_telemetry


def record_to(exporter: TestExporter, app=None, **settings) -> None:
    config = Settings(_env_file=None, **settings)
    setup_telemetry(app, config, [SimpleSpanProcessor(exporter)])


def finished(exporter: TestExporter) -> list[ReadableSpan]:
    """Finished spans in the order they started."""
    spans = [
        span
        for span in exporter.exported_spans
        if (span.attributes or {}).get("logfire.span_type") != "pending_span"
    ]
    return sorted(spans, key=lambda span: span.start_time or 0)


def named(exporter: TestExporter, prefix: str) -> list[ReadableSpan]:
    return [span for span in finished(exporter) if span.name.startswith(prefix)]


def trace_id(span: ReadableSpan) -> str:
    assert span.context is not None
    return format(span.context.trace_id, "032x")
