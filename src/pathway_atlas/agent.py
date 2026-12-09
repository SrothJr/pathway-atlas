"""Raw ReAct agent loop (Lesson 19): a local Ollama model + our MCP tools, no framework.

Loop: send the conversation + tool list to the model -> if it asks for tools, run them through a real MCP client
(our own server over stdio) and append the results -> repeat until it answers without tool calls, or MAX_STEPS.

Where the LLM lives: here, in the CLIENT. The MCP tools stay LLM-free (DECISIONS: no server-side LLM).
Privacy: the question goes only to local Ollama and the local MCP server; the trace goes to stderr, nothing is saved.
"""

import asyncio
import json
import re
import sys
import time

import httpx
from mcp import Client, StdioServerParameters

OLLAMA_CHAT = "http://localhost:11434/api/chat"
DEFAULT_MODEL = "qwen3.6:35b"
MAX_STEPS = 8  # model turns; stops runaway loops
MAX_TOOL_CHARS = 12_000  # tool results longer than this are cut (context budget), and the model is told so
SERVER = StdioServerParameters(command="uv", args=["run", "pathway-atlas", "mcp"])

SYSTEM = """You are a career and learning-path assistant for software/ICT jobs.
Use the tools to look things up; do not answer from memory when a tool can answer.
Rules:
- Every factual claim about skills, jobs or prerequisites must come from a tool result. Cite the url from that
  result in brackets, e.g. [https://...]. If the tools do not cover something, say so plainly.
- Prefer few, well-chosen tool calls. When you have enough, answer.
- Learning orders come from plan_learning_path or check_prerequisites; do not invent prerequisite edges.
- Anything you write beyond the tool results (advice, practice questions, time estimates) is AI-generated:
  label it so.
- Answer in the user's language, concise, with short headings or lists."""


def to_ollama_tools(mcp_tools) -> list[dict]:
    """MCP tool list -> Ollama `tools` format. MCP already gives JSON Schema, so this is a rename."""
    return [{"type": "function", "function": {"name": t.name, "description": t.description or "",
                                              "parameters": t.input_schema}} for t in mcp_tools]


def _chat(model: str, messages: list[dict], tools: list[dict] | None) -> dict:
    body = {"model": model, "messages": messages, "stream": False, "think": False, "options": {"temperature": 0}}
    if tools:
        body["tools"] = tools
    r = httpx.post(OLLAMA_CHAT, json=body, timeout=900)
    r.raise_for_status()
    return r.json()["message"]


URL = re.compile(r"https?://[^\s\])>\"',]+")


def check_citations(answer: str, tool_texts: list[str]) -> dict:
    """Mechanical check (as in Lesson 7): every url in the answer must appear in some tool result."""
    seen = {_norm(u) for t in tool_texts for u in URL.findall(t)}
    cited = [u.rstrip(".") for u in URL.findall(answer)]
    return {"cited": len(cited), "unknown_urls": sorted({u for u in cited if _norm(u) not in seen})}


def _norm(url: str) -> str:
    """http and https, and a trailing slash, name the same resource (ESCO ids are http://, models write https://)."""
    return re.sub(r"^https?://", "", url.rstrip("./"))


def _log(text: str) -> None:
    print(text, file=sys.stderr, flush=True)


async def run(question: str, model: str = DEFAULT_MODEL, max_steps: int = MAX_STEPS, verbose: bool = True) -> dict:
    """Returns {"answer", "steps": [{"tool", "arguments", "is_error", "chars", "seconds"}], "turns", "stopped",
    "repaired", "citations": {"cited", "unknown_urls"}} (unknown_urls checked after the repair turn)."""
    log = _log if verbose else (lambda _: None)
    trace, tool_texts = [], []
    async with Client(SERVER) as client:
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
    """Check citations; if the answer cites urls that no tool returned, give the model ONE repair turn (no tools),
    then check again. What is still unknown after that is reported, never hidden."""
    cites = check_citations(answer, tool_texts)
    repaired = False
    if cites["unknown_urls"]:
        log(f"[repair] urls not from tools: {cites['unknown_urls']}")
        messages.append({"role": "user", "content": (
            "These urls in your answer do not appear in any tool result: " + ", ".join(cites["unknown_urls"])
            + ". Rewrite the full answer. Use only urls copied exactly from the tool results, or no url.")})
        answer = (await asyncio.to_thread(_chat, model, messages, None))["content"]
        turns, repaired = turns + 1, True
        cites = check_citations(answer, tool_texts)
    return {"answer": answer, "steps": trace, "turns": turns, "stopped": stopped, "repaired": repaired,
            "citations": cites}
