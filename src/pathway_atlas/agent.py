"""Raw ReAct agent loop (Lesson 19): a local Ollama model + our MCP tools, no framework.

Loop: send the conversation + tool list to the model -> if it asks for tools, run them through a real MCP client
(our own server over stdio) and append the results -> repeat until it answers without tool calls, or MAX_STEPS.

Where the LLM lives: here, in the CLIENT. The MCP tools stay LLM-free (DECISIONS: no server-side LLM).
Privacy: the question goes only to local Ollama and the local MCP server; the trace goes to stderr, nothing is saved.
"""

import asyncio
import contextlib
import json
import os
import re
import sys
import time
from pathlib import Path

import httpx
from mcp import Client, StdioServerParameters
from mcp.client.stdio import get_default_environment, stdio_client

from pathway_atlas.config import ollama_url

DEFAULT_MODEL = "qwen3.6:35b"
SERVER_LOG = Path("data/cache/logs/mcp-server.log")  # gitignored
MAX_STEPS = 8  # model turns; stops runaway loops
MAX_TOOL_CHARS = 12_000  # tool results longer than this are cut (context budget), and the model is told so

SYSTEM = """You are a career and learning-path assistant for software/ICT jobs.
Use the tools to look things up; do not answer from memory when a tool can answer.
Rules:
- Every factual claim about skills, jobs or prerequisites must come from a tool result. Cite the url from that
  result in brackets, e.g. [https://...]. If the tools do not cover something, say so plainly.
- Prefer few, well-chosen tool calls. When you have enough, answer.
- If the user pastes a job posting (a title or several requirement lines), call analyze_job_requirements with the
  posting text first, even when it starts with a job title (use compare_occupations only when the user names jobs
  without requirement lines). Then, for the skills they lack, use plan_learning_path.
- Learning orders come from plan_learning_path or check_prerequisites; do not invent prerequisite edges.
- For practice, interview preparation or "where can I learn/practise", call get_prep_material for the skill(s).
  If no skill is named (e.g. "coding interviews"), use the closest general skill (e.g. "algorithms").
  Name only websites, courses or resources that appear in a tool result. Never name others from memory.
- Questions about skills, jobs, learning or practice: try the matching tool before deciding it is not covered.
- If the tools do not cover the question (salaries, companies hiring, exam syllabi...), say "The tools do not cover
  this." and stop there. Do not fill the gap from general knowledge.
- Anything you write beyond the tool results (advice, practice questions, study tips, time estimates) is
  AI-generated: put it under a heading that ends with "(AI-generated)".
- Answer in the user's language, concise, with short headings or lists."""


def _server() -> StdioServerParameters:
    """Our MCP server as a subprocess. The SDK passes only a safe minimal environment (PATH, HOME...), so forward
    the service settings explicitly, or OLLAMA_HOST / QDRANT_URL would silently not reach the tools."""
    env = get_default_environment() | {k: os.environ[k] for k in ("OLLAMA_HOST", "QDRANT_URL") if k in os.environ}
    return StdioServerParameters(command="uv", args=["run", "pathway-atlas", "mcp"], env=env)


@contextlib.asynccontextmanager
async def _connect():
    """Start our MCP server and connect. Its stderr (tracebacks when Ollama/Qdrant fail) goes to SERVER_LOG, not
    the user's terminal; the trace line shows ERROR and the CLI points here. Overwritten per run; holds no user text."""
    SERVER_LOG.parent.mkdir(parents=True, exist_ok=True)
    with SERVER_LOG.open("w") as errlog:
        async with Client(stdio_client(_server(), errlog=errlog)) as client:
            yield client


def to_ollama_tools(mcp_tools) -> list[dict]:
    """MCP tool list -> Ollama `tools` format. MCP already gives JSON Schema, so this is a rename."""
    return [{"type": "function", "function": {"name": t.name, "description": t.description or "",
                                              "parameters": t.input_schema}} for t in mcp_tools]


def _chat(model: str, messages: list[dict], tools: list[dict] | None) -> dict:
    body = {"model": model, "messages": messages, "stream": False, "think": False, "options": {"temperature": 0}}
    if tools:
        body["tools"] = tools
    r = httpx.post(ollama_url("/api/chat"), json=body, timeout=900)
    r.raise_for_status()
    return r.json()["message"]


URL = re.compile(r"https?://[^\s\])>\"',]+")


def check_citations(answer: str, tool_texts: list[str]) -> dict:
    """Mechanical check (as in Lesson 7): every url in the answer must appear in some tool result."""
    seen = {_norm(u) for t in tool_texts for u in URL.findall(t)}
    cited = [u.rstrip(".") for u in URL.findall(answer)]
    return {"cited": len(cited), "unknown_urls": sorted({u for u in cited if _norm(u) not in seen})}


# RED in docs/research/prep-sources-survey.md (ToS forbid reuse, or terms unclear): never point users there.
RED_NAMES = ["LeetCode", "HackerRank", "GeeksforGeeks", "W3Schools", "Javatpoint", "IndiaBix", "10 Minute School",
             "Muktopaath", "Shikkhok Batayon"]


def red_names(answer: str) -> list[str]:
    low = answer.lower()
    return [n for n in RED_NAMES if n.lower() in low]


def _norm(url: str) -> str:
    """http and https, and a trailing slash, name the same resource (ESCO ids are http://, models write https://)."""
    return re.sub(r"^https?://", "", url.rstrip("./"))


def _log(text: str) -> None:
    print(text, file=sys.stderr, flush=True)


async def run(question: str, model: str = DEFAULT_MODEL, max_steps: int = MAX_STEPS, verbose: bool = True) -> dict:
    """Returns {"answer", "steps": [{"tool", "arguments", "is_error", "chars", "seconds"}], "turns", "stopped",
    "repaired", "citations": {"cited", "unknown_urls"}, "red_names"} (both checked after the repair turn)."""
    log = _log if verbose else (lambda _: None)
    trace, tool_texts = [], []
    async with _connect() as client:
        tools = to_ollama_tools((await client.list_tools()).tools)
        messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
        for turn in range(1, max_steps + 1):
            t = time.perf_counter()
            msg = await asyncio.to_thread(_chat, model, messages, tools)
            log(f"[turn {turn}] model {time.perf_counter() - t:.1f}s, tool calls: {len(msg.get('tool_calls') or [])}")
            messages.append(msg)
            if not msg.get("tool_calls"):
                return await _finish(model, messages, msg["content"], trace, tool_texts, turn, "answered", log)
            for call in msg["tool_calls"]:
                name, args = call["function"]["name"], call["function"].get("arguments") or {}
                t = time.perf_counter()
                try:
                    res = await client.call_tool(name, args)
                    text, is_error = (res.content[0].text if res.content else ""), bool(res.is_error)
                except Exception as exc:  # unknown tool name, transport error: tell the model, keep going
                    text, is_error = f"tool call failed: {exc}", True
                if len(text) > MAX_TOOL_CHARS:
                    text = text[:MAX_TOOL_CHARS] + f"\n[cut: result was {len(text)} characters]"
                step = {"tool": name, "arguments": args, "is_error": is_error, "chars": len(text),
                        "seconds": round(time.perf_counter() - t, 2)}
                trace.append(step)
                log(f"  -> {name}({json.dumps(args, ensure_ascii=False)[:160]}) "
                    f"{'ERROR ' if is_error else ''}{len(text)} chars, {step['seconds']}s")
                tool_texts.append(text)
                messages.append({"role": "tool", "tool_name": name, "content": text})
        # Out of steps: one last turn without tools, so the user still gets an answer from what was found.
        messages.append({"role": "user", "content": "Step limit reached. Answer now from the tool results above; "
                                                    "say what is missing."})
        msg = await asyncio.to_thread(_chat, model, messages, None)
        messages.append(msg)
        return await _finish(model, messages, msg["content"], trace, tool_texts, max_steps + 1, "step_limit", log)


async def _finish(model, messages, answer, trace, tool_texts, turns, stopped, log) -> dict:
    """Mechanical checks on the final answer: urls must come from tool results, and no RED source (license survey)
    may be named. If either fails, give the model ONE repair turn (no tools), then check again. What is still
    wrong after that is reported, never hidden."""
    cites, red = check_citations(answer, tool_texts), red_names(answer)
    repaired = False
    if cites["unknown_urls"] or red:
        problems = []
        if cites["unknown_urls"]:
            problems.append("These urls in your answer do not appear in any tool result: "
                            + ", ".join(cites["unknown_urls"]) + ". Use only urls copied exactly from the tool "
                            "results, or no url.")
        if red:
            problems.append("These sources must not be recommended (their terms forbid reuse): " + ", ".join(red)
                            + ". Remove them; name only resources that appear in a tool result.")
        log(f"[repair] {' '.join(problems)}")
        messages.append({"role": "user", "content": " ".join(problems) + " Rewrite the full answer."})
        answer = (await asyncio.to_thread(_chat, model, messages, None))["content"]
        turns, repaired = turns + 1, True
        cites, red = check_citations(answer, tool_texts), red_names(answer)
    return {"answer": answer, "steps": trace, "turns": turns, "stopped": stopped, "repaired": repaired,
            "citations": cites, "red_names": red}
