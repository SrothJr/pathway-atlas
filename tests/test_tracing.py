"""Optional tracing (tracing.py): off = no-op with no opentelemetry import, on = the expected span tree.
All SYNTHETIC: the model (_chat) and the MCP client are stubs; spans go to an in-memory exporter, never the network."""

import asyncio
import contextlib
import sys
from types import SimpleNamespace

import pytest

from pathway_atlas import agent, tracing

TOOL_TEXT = "Card: Example Skill. Source: https://example.org/skill"


class FakeClient:
    async def list_tools(self):
        return SimpleNamespace(tools=[SimpleNamespace(name="search_skills", description="d", input_schema={})])

    async def call_tool(self, name, args):
        if name == "broken_tool":
            raise RuntimeError("synthetic transport error")
        return SimpleNamespace(content=[SimpleNamespace(text=TOOL_TEXT)], is_error=False)


def _fake_run(monkeypatch, replies):
    """agent.run() with a scripted model: each _chat call returns the next reply (Ollama stats included)."""
    replies = iter(replies)

    def fake_chat(model, messages, tools):
        data = {"message": next(replies), "prompt_eval_count": 120, "eval_count": 30, "total_duration": 5_000_000}
        tracing.record_ollama(data)  # what the real _chat does with Ollama's response
        return data["message"]

    @contextlib.asynccontextmanager
    async def fake_connect():
        yield FakeClient()

    monkeypatch.setattr(agent, "_chat", fake_chat)
    monkeypatch.setattr(agent, "_connect", fake_connect)
    return asyncio.run(agent.run("Synthetic question about Example Skill?", model="m", verbose=False))


def _call(name):
    return {"function": {"name": name, "arguments": {"query": "example"}}}


REPLIES = [{"role": "assistant", "content": "", "tool_calls": [_call("search_skills"), _call("broken_tool")]},
           {"role": "assistant", "content": "Learn Example Skill [https://example.org/skill]."}]


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    for var in ("ATLAS_TRACING", "ATLAS_TRACE_CONTENT"):
        monkeypatch.delenv(var, raising=False)
    tracing.reset()
    yield
    tracing.reset()


def test_tracing_off_is_a_no_op_and_needs_no_opentelemetry(monkeypatch):
    for mod in [m for m in sys.modules if m.startswith("opentelemetry")]:
        monkeypatch.delitem(sys.modules, mod)
    monkeypatch.setitem(sys.modules, "opentelemetry", None)  # any `import opentelemetry...` now fails
    out = _fake_run(monkeypatch, REPLIES)
    assert out["answer"] == "Learn Example Skill [https://example.org/skill]."
    assert [s["tool"] for s in out["steps"]] == ["search_skills", "broken_tool"] and out["steps"][1]["is_error"]
    assert tracing.current() is tracing.NO_SPAN


def test_tracing_on_without_the_extra_stays_off_quietly(monkeypatch):
    monkeypatch.setenv("ATLAS_TRACING", "1")
    monkeypatch.setitem(sys.modules, "opentelemetry", None)
    assert tracing.current() is tracing.NO_SPAN


def _in_memory(monkeypatch, replies):
    sdk = pytest.importorskip("opentelemetry.sdk.trace")
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
        InMemorySpanExporter,
    )
    exporter, provider = InMemorySpanExporter(), sdk.TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    tracing.use_provider(provider)
    out = _fake_run(monkeypatch, replies)
    return out, {s.name: s for s in exporter.get_finished_spans()}, exporter.get_finished_spans()


def test_tracing_on_gives_one_root_chat_and_tool_spans(monkeypatch):
    out, by_name, spans = _in_memory(monkeypatch, REPLIES)
    assert sorted(s.name for s in spans) == ["chat m", "chat m", "execute_tool broken_tool",
                                             "execute_tool search_skills", "invoke_agent"]
    root = by_name["invoke_agent"]
    assert all(s.parent.span_id == root.context.span_id for s in spans if s is not root)
    assert root.attributes["atlas.turns"] == out["turns"] == 2 and root.attributes["atlas.tool_calls"] == 2
    chat = by_name["chat m"]
    assert chat.attributes["gen_ai.usage.input_tokens"] == 120 and chat.attributes["gen_ai.usage.output_tokens"] == 30
    broken = by_name["execute_tool broken_tool"]
    assert broken.attributes["atlas.is_error"] and not broken.status.is_ok and broken.events[0].name == "exception"
    # no question, answer or tool text without the second opt-in
    assert not any(k in s.attributes for s in spans for k in (tracing.INPUT, tracing.OUTPUT))


def test_repair_turn_gets_a_span_and_content_needs_the_second_opt_in(monkeypatch):
    monkeypatch.setenv("ATLAS_TRACE_CONTENT", "1")
    replies = [REPLIES[0], {"role": "assistant", "content": "Learn Example Skill. " * 20},  # long, no url -> repair
               {"role": "assistant", "content": "Learn it [https://example.org/skill]."}]
    out, by_name, spans = _in_memory(monkeypatch, replies)
    assert out["repaired"] and by_name["repair"].attributes["atlas.repair.no_cite"] is True
    assert [s.name for s in spans].count("chat m") == 3
    assert by_name["invoke_agent"].attributes[tracing.INPUT] == "Synthetic question about Example Skill?"
