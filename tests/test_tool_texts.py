"""agent.run() returns the tool result texts the model saw (after the MAX_TOOL_CHARS cut), and the agent eval saves
them in each row, so a faithfulness judge can run later on cached rows. All inputs are SYNTHETIC (made-up tool
results and example.org urls); the MCP client and the model are stubs, nothing is started or called."""

import asyncio
import contextlib
from types import SimpleNamespace

from pathway_atlas import agent
from pathway_atlas.eval import agent as eval_agent

SHORT = "SQL card [https://example.org/sql]"
LONG = "x" * (agent.MAX_TOOL_CHARS + 50)


class FakeClient:
    async def list_tools(self):
        tool = SimpleNamespace(name="search_skills", description="", input_schema={"type": "object"})
        return SimpleNamespace(tools=[tool])

    async def call_tool(self, name, args):
        text = LONG if args.get("q") == "long" else SHORT
        return SimpleNamespace(content=[SimpleNamespace(text=text)], is_error=False)


def _stub(monkeypatch):
    @contextlib.asynccontextmanager
    async def fake_connect():
        yield FakeClient()

    replies = iter([
        {"content": "", "tool_calls": [{"function": {"name": "search_skills", "arguments": {"q": "sql"}}},
                                       {"function": {"name": "search_skills", "arguments": {"q": "long"}}}]},
        {"content": "Learn SQL basics first [https://example.org/sql]"},
    ])
    monkeypatch.setattr(agent, "_connect", fake_connect)
    monkeypatch.setattr(agent, "_chat", lambda model, messages, tools: next(replies))


def test_run_returns_tool_texts_in_step_order_after_the_cut(monkeypatch):
    _stub(monkeypatch)
    out = asyncio.run(agent.run("How do I start with SQL?", "m", verbose=False))
    assert len(out["tool_texts"]) == len(out["steps"]) == 2
    assert out["tool_texts"][0] == SHORT
    assert out["tool_texts"][1].startswith("x" * agent.MAX_TOOL_CHARS)
    assert out["tool_texts"][1].endswith(f"[cut: result was {len(LONG)} characters]")
    assert [len(t) for t in out["tool_texts"]] == [s["chars"] for s in out["steps"]]


def test_eval_row_saves_tool_texts(monkeypatch):
    async def fake_run(question, model, verbose=True):
        return {"answer": "Learn SQL [https://example.org/sql]", "steps": [{"tool": "search_skills"}],
                "tool_texts": [SHORT], "repaired": False, "first_draft": {"red_names": []}, "red_removed": [],
                "citations": {"cited": 1, "unknown_urls": []}, "urls_removed": [], "unsourced_names": []}
    monkeypatch.setattr(eval_agent, "run", fake_run)
    monkeypatch.setattr(eval_agent, "score", lambda case, result: {"ok": True})
    rows = asyncio.run(eval_agent._run_all([{"id": "s1", "q": "How do I start with SQL?"}], "m", 1))
    assert rows[0]["tool_texts"] == [SHORT]
