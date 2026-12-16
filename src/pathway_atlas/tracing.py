"""Optional OpenTelemetry tracing for the agent loop (Session 26; docs/knowledge/tracing.md). OFF by default.

On only when ATLAS_TRACING=1 AND the extra is installed (`uv sync --extra tracing`). Otherwise every helper here is
a no-op and no opentelemetry module is imported, so the base install and the agent's behaviour are unchanged.
Spans go over OTLP/HTTP to OTEL_EXPORTER_OTLP_ENDPOINT (default http://127.0.0.1:6006 = local Phoenix) + /v1/traces,
or to OTEL_EXPORTER_OTLP_TRACES_ENDPOINT as given.

Privacy: spans hold timings, counts, model and tool names only. Question, answer, tool arguments and tool results
are added ONLY when ATLAS_TRACE_CONTENT=1 as well (a second, separate opt-in).

Attribute names are pinned here, in one place: the OTel GenAI conventions are still "Development" and may change.
"""

import contextlib
import os

MODEL = "gen_ai.request.model"
OPERATION = "gen_ai.operation.name"
TOOL_NAME = "gen_ai.tool.name"
INPUT_TOKENS = "gen_ai.usage.input_tokens"
OUTPUT_TOKENS = "gen_ai.usage.output_tokens"
KIND = "openinference.span.kind"  # Phoenix groups spans by this: AGENT, LLM, TOOL, CHAIN
INPUT, OUTPUT = "input.value", "output.value"  # content attributes (only with ATLAS_TRACE_CONTENT=1)

# Ollama /api/chat (non-streaming) response fields -> span attributes. Durations are nanoseconds.
OLLAMA_FIELDS = {"prompt_eval_count": INPUT_TOKENS, "eval_count": OUTPUT_TOKENS,
                 "total_duration": "ollama.total_duration_ns", "load_duration": "ollama.load_duration_ns",
                 "prompt_eval_duration": "ollama.prompt_eval_duration_ns", "eval_duration": "ollama.eval_duration_ns"}

_tracer = None   # an OTel Tracer once set up; None = tracing off
_ready = False   # setup attempted (only once per process)


def content_enabled() -> bool:
    return os.environ.get("ATLAS_TRACE_CONTENT") == "1"


def _endpoint() -> str:
    if os.environ.get("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT"):
        return os.environ["OTEL_EXPORTER_OTLP_TRACES_ENDPOINT"]
    return os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "http://127.0.0.1:6006").rstrip("/") + "/v1/traces"


def _setup():
    """Build the tracer once, if ATLAS_TRACING=1 and the extra is installed. Never raises."""
    global _tracer, _ready
    if _ready:
        return _tracer
    _ready = True
    if os.environ.get("ATLAS_TRACING") != "1":
        return None
    try:  # imported here, not at the top: the base install has no opentelemetry
        from opentelemetry import trace
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import (
            OTLPSpanExporter,
        )
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
    except ImportError:
        return None  # extra not installed: tracing stays off, quietly
    provider = TracerProvider(resource=Resource.create({"service.name": "pathway-atlas-agent"}))
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=_endpoint())))  # flushed at exit
    trace.set_tracer_provider(provider)
    _tracer = provider.get_tracer("pathway_atlas.agent")
    return _tracer


def use_provider(provider) -> None:
    """Tests: send spans to a given TracerProvider (e.g. with an InMemorySpanExporter). None = tracing off again."""
    global _tracer, _ready
    _tracer, _ready = (provider.get_tracer("pathway_atlas.agent") if provider else None), True


def reset() -> None:
    """Tests: forget the setup, so the next span() reads ATLAS_TRACING again."""
    global _tracer, _ready
    _tracer, _ready = None, False


class _NoSpan:
    """What span() yields when tracing is off: accepts the same calls and does nothing."""

    def set_attribute(self, key, value):
        pass

    def add_event(self, name, attributes=None):
        pass

    def record_exception(self, exc):
        pass


NO_SPAN = _NoSpan()


@contextlib.contextmanager
def span(name: str, kind: str, **attributes):
    """A span around a block: `with span("chat qwen", "LLM", **{MODEL: m}) as s: ...`. Exceptions are recorded on
    the span (error status) and re-raised unchanged."""
    tracer = _setup()
    if tracer is None:
        yield NO_SPAN
        return
    with tracer.start_as_current_span(name, attributes={KIND: kind, **attributes}) as s:
        yield s


def current():
    """The active span (inside span()), or NO_SPAN when tracing is off. Works in asyncio.to_thread workers too,
    because to_thread copies the context."""
    if _setup() is None:
        return NO_SPAN
    from opentelemetry import trace
    return trace.get_current_span()


def record_ollama(response: dict) -> None:
    """Copy Ollama's own token counts and durations from a /api/chat response onto the current chat span."""
    s = current()
    if s is NO_SPAN:
        return
    for field, attr in OLLAMA_FIELDS.items():
        if isinstance(response.get(field), int):
            s.set_attribute(attr, response[field])


def error(s, exc: BaseException) -> None:
    """Mark a span failed for an exception the caller catches and handles (e.g. a failed MCP tool call)."""
    if s is NO_SPAN:
        return
    from opentelemetry.trace import Status, StatusCode
    s.record_exception(exc)
    s.set_status(Status(StatusCode.ERROR, type(exc).__name__))


def content(s, key: str, text) -> None:
    """Attach text (question, answer, tool args/result) ONLY when ATLAS_TRACE_CONTENT=1."""
    if s is not NO_SPAN and content_enabled() and text is not None:
        s.set_attribute(key, text if isinstance(text, str) else str(text))
