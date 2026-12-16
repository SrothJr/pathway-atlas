"""Raw ReAct agent loop (Lesson 19): a local Ollama model + our MCP tools, no framework.

Loop: send the conversation + tool list to the model -> if it asks for tools, run them through a real MCP client
(our own server over stdio) and append the results -> repeat until it answers without tool calls, or MAX_STEPS.

Where the LLM lives: here, in the CLIENT. The MCP tools stay LLM-free (DECISIONS: no server-side LLM).
Privacy: the question goes only to local Ollama and the local MCP server; the trace goes to stderr, nothing is saved.
Optional OpenTelemetry spans (tracing.py): off unless ATLAS_TRACING=1; timings and counts only, no text by default.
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

from pathway_atlas import tracing
from pathway_atlas.config import ollama_url
from pathway_atlas.tracing import INPUT, MODEL, OPERATION, OUTPUT, TOOL_NAME

DEFAULT_MODEL = "qwen3.6:35b"
SERVER_LOG = Path("data/cache/logs/mcp-server.log")  # gitignored
MAX_STEPS = 12  # model turns; stops runaway loops. 8 was too few: a posting with 5 gap skills needs 1 analyze + 1 nudge + 5 prep calls, one per turn (dev d24, Session 26)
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


# Lines like "- React", "* SQL", "• Git", "1. Docker": requirement lines of a pasted posting.
REQ_LINE = re.compile(r"^\s*(?:[-*\u2022]|\d+[.)])\s+\S", re.MULTILINE)

POSTING_NOTE = """
This message contains a pasted job posting. Call analyze_job_requirements with the posting text first (not
compare_occupations), then compare its requirements with the skills the user says they have. Put practice tips,
project ideas and time estimates under a heading ending with "(AI-generated)"."""


def looks_like_posting(question: str) -> bool:
    """Rule-based router (no LLM): 2+ bullet or numbered lines = a pasted posting. The model alone kept choosing
    compare_occupations for a short titled posting (dev d08), whatever the prompt or tool descriptions said."""
    return len(REQ_LINE.findall(question)) >= 2


# "practise", "practice", "practising": the user asks where/how to practise, so the answer needs get_prep_material
# (the only tool that returns open-licensed practice sources).
PRACTICE = re.compile(r"\bpracti[cs]", re.IGNORECASE)

PRACTICE_NUDGE = ("The user asked where to practise, but you have not called get_prep_material. Call it now for "
                  "the most important skill(s) the user still needs, then write the full answer again, naming only "
                  "practice sources from the tool results.")

NO_CITE_NUDGE = ("Your answer cites no url, but the tool results contain urls. Rewrite the full answer and cite, in "
                 "brackets, the url from the tool result behind each claim about skills, jobs or requirements, "
                 "e.g. [https://...]. Use only urls copied exactly from the tool results.")


def wants_practice(question: str) -> bool:
    """Rule-based (no LLM): the question asks about practising. The model alone answered dev d11 ("where can I
    practise?" after a pasted posting) from analyze_job_requirements only, whatever the system prompt said."""
    return bool(PRACTICE.search(question))


MEMORY_NUDGE = ("Your draft names learning sites or urls that come from no tool result (from memory): {names}. "
                "Do not answer from memory. Call get_prep_material now for the skill(s) the user asks about, then "
                "write the full answer again, naming only sources and urls from the tool results. If the tools "
                "return no practice source for a skill, say so and cite the url the tool did return.")


EXERCISE_NUDGE = ("Your draft contains exercises or practice material written without calling any tool. Call "
                  "get_prep_material now for the skill(s) the user asks about, then write the full answer again: cite "
                  "the url of a practice source from the tool results, and label every exercise you write yourself "
                  "as AI-generated.")

# A fenced code block, or "Task 1" / "**Exercise 2.**" / "### Question 3:" style headings (numbered practice items).
_CODE_BLOCK = re.compile(r"^\s*```", re.MULTILINE)
_EXERCISE_ITEM = re.compile(r"^[#*\s]*(task|exercise|question|problem|quiz)\s*\d", re.IGNORECASE | re.MULTILINE)


def looks_like_exercises(draft: str) -> bool:
    """Rule-based (no LLM): the draft is practice material (dev d21, "make me three small Git tasks": the model
    wrote exercises from its own knowledge, with no tool, no "practise" and no site name, so no other nudge fired).
    Plain numbered steps ("1. Learn the basics") do not count: only a code block or 3+ numbered practice items."""
    return bool(_CODE_BLOCK.search(draft)) or len(_EXERCISE_ITEM.findall(draft)) >= 3


def prep_nudge(question: str, draft: str, tool_texts: list[str], called: set[str]) -> str | None:
    """Rule-based (no LLM): the nudge to send before accepting a draft, or None. Only while get_prep_material has
    not been called. Two triggers: the question says "practise" (dev d11), or the DRAFT names sites/urls that no
    tool returned (dev d02, d18: "learn", "one link only" never said "practise"; the model answered from memory
    and the no-tools repair could only delete or decline). Checking the draft, not more question keywords.
    Third trigger: NO tool called and the draft looks like exercises (dev d21)."""
    if "get_prep_material" in called:
        return None
    if wants_practice(question):
        return PRACTICE_NUDGE
    memory = check_citations(draft, tool_texts)["unknown_urls"] + unsourced_names(draft, tool_texts) + red_names(draft)
    if memory:
        return MEMORY_NUDGE.format(names=", ".join(memory))
    return EXERCISE_NUDGE if not called and looks_like_exercises(draft) else None


_NUDGE_KIND = {PRACTICE_NUDGE: "practice", EXERCISE_NUDGE: "exercise"}  # trace label; any other nudge = "memory"


def system_prompt(question: str) -> str:
    return SYSTEM + (POSTING_NOTE if looks_like_posting(question) else "")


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
    with SERVER_LOG.open("w") as errlog:  # noqa: ASYNC230 - opened once at startup, before any concurrent work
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
    data = r.json()
    tracing.record_ollama(data)  # Ollama's token counts + durations onto the chat span (no-op when tracing is off)
    return data["message"]


async def _ask(model: str, messages: list[dict], tools: list[dict] | None) -> dict:
    """One model turn, off the event loop, inside a `chat {model}` span (a no-op when tracing is off)."""
    with tracing.span(f"chat {model}", "LLM", **{OPERATION: "chat", MODEL: model}) as s:
        msg = await asyncio.to_thread(_chat, model, messages, tools)
        s.set_attribute("atlas.tool_calls", len(msg.get("tool_calls") or []))
        tracing.content(s, OUTPUT, msg.get("content"))
        return msg


URL = re.compile(r"https?://[^\s\])>\"',]+")
DECLINED = re.compile(r"tools do not cover", re.IGNORECASE)  # the decline sentence the system prompt asks for


def check_citations(answer: str, tool_texts: list[str]) -> dict:
    """Mechanical check (as in Lesson 7): every url in the answer must appear in some tool result."""
    seen = {_norm(u) for t in tool_texts for u in URL.findall(t)}
    cited = [u.rstrip(".") for u in URL.findall(answer)]
    return {"cited": len(cited), "unknown_urls": sorted({u for u in cited if _norm(u) not in seen})}


# RED in docs/research/prep-sources-survey.md and red-alternatives-survey.md (ToS forbid reuse, or terms unclear).
RED_NAMES = ["LeetCode", "HackerRank", "GeeksforGeeks", "W3Schools", "Javatpoint", "IndiaBix", "10 Minute School",
             "Muktopaath", "Shikkhok Batayon", "Codewars"]


# Well-known learning sites (our own list, not from any source). An answer that names one which no tool returned
# named it from the model's memory. They trigger the single repair turn; never removed by code (not RED).
# Only distinctive names: a plain English word ("Medium") would match normal prose. RED names are excluded (own check).
KNOWN_SITES = ["Kaggle", "Coursera", "Udemy", "edX", "Udacity", "Pluralsight", "YouTube", "Scrimba", "Codecademy",
               "DataCamp", "Khan Academy", "freeCodeCamp", "Exercism", "SQLZoo", "The Odin Project", "MDN",
               "Stack Overflow", "Real Python", "Frontend Mentor", "CS50", "Mimo", "Brilliant.org", "SoloLearn"]


def unsourced_names(answer: str, tool_texts: list[str]) -> list[str]:
    """Rule-based (no LLM): KNOWN_SITES named in the answer but in no tool result, in list order, each once."""
    src = " ".join(tool_texts)

    def named(name: str, text: str) -> bool:
        return bool(re.search(rf"\b{re.escape(name)}", text, re.IGNORECASE))

    return [n for n in KNOWN_SITES if named(n, answer) and not named(n, src)]


def red_names(answer: str) -> list[str]:
    low = answer.lower()
    return [n for n in RED_NAMES if n.lower() in low]


def red_lines(answer: str) -> list[str]:
    """The lines of the answer that name a RED source (quoted back to the model in the repair turn)."""
    return [ln.strip() for ln in answer.splitlines() if red_names(ln)]


def strip_unknown_urls(answer: str, urls: list[str]) -> str:
    """Last resort when the repair turn still cites urls that no tool returned (dev d02: the model built O*NET urls by
    pattern, ?e=Git from a real ?e=Oracle%20Java). Markdown links keep their text, bracketed citations go with the
    ", " or space before them, bare urls go. The caller reports what was removed; nothing is hidden."""
    for u in sorted(urls, key=len, reverse=True):
        e = re.escape(u)
        answer = re.sub(rf"\[([^\]]*)\]\({e}\)", r"\1", answer)       # [text](url) -> text
        answer = re.sub(rf"(?:,\s*|[ \t]*)\[{e}\]", "", answer)         # " [url]" / ", [url]" -> ""
        answer = re.sub(rf"[ \t]*\(?{e}\)?", "", answer)                 # bare url (maybe in parentheses)
    answer = re.sub(r"^(\s*\w[^:\n]*:)\s*,\s*", r"\1 ", answer, flags=re.MULTILINE)  # "Skills: , [x]" -> "Skills: [x]"
    return re.sub(r"[ \t]+([.,;])", r"\1", answer)                       # "or  today ." -> no space before punctuation


def strip_red_lines(answer: str) -> str:
    """Last resort when the repair turn still names a RED source: drop every line that names one. Whole lines go,
    because a half-cut list item reads worse than a missing one; the run records what was removed."""
    return "\n".join(ln for ln in answer.splitlines() if not red_names(ln))


def _norm(url: str) -> str:
    """http and https, and a trailing slash, name the same resource (ESCO ids are http://, models write https://)."""
    return re.sub(r"^https?://", "", url.rstrip("./"))


def _log(text: str) -> None:
    print(text, file=sys.stderr, flush=True)


async def run(question: str, model: str = DEFAULT_MODEL, max_steps: int = MAX_STEPS, verbose: bool = True) -> dict:
    """Returns {"answer", "steps": [{"tool", "arguments", "is_error", "chars", "seconds"}], "turns", "stopped",
    "repaired", "citations": {"cited", "unknown_urls"}, "red_names", "red_removed", "unsourced_names"} (checked after
    the repair turn; unsourced_names = KNOWN_SITES named but in no tool result, after repair;
    red_removed = lines the code deleted because they still named a RED source; urls_removed = urls the code
    deleted because no tool returned them, even after the repair turn; tool_texts = the tool result texts the model
    saw, after the MAX_TOOL_CHARS cut, one per step in the same order, kept so a judge can check the answer later)."""
    with tracing.span("invoke_agent", "AGENT", **{OPERATION: "invoke_agent", MODEL: model,
                                                   "atlas.max_steps": max_steps}) as s:
        tracing.content(s, INPUT, question)
        out = await _run(question, model, max_steps, verbose)
        for key in ("turns", "stopped", "repaired"):
            s.set_attribute(f"atlas.{key}", out[key])
        s.set_attribute("atlas.tool_calls", len(out["steps"]))
        tracing.content(s, OUTPUT, out["answer"])
        return out


async def _run(question: str, model: str, max_steps: int, verbose: bool) -> dict:
    log = _log if verbose else (lambda _: None)
    trace, tool_texts, nudged = [], [], False
    async with _connect() as client:
        tools = to_ollama_tools((await client.list_tools()).tools)
        messages = [{"role": "system", "content": system_prompt(question)}, {"role": "user", "content": question}]
        for turn in range(1, max_steps + 1):
            t = time.perf_counter()
            msg = await _ask(model, messages, tools)
            log(f"[turn {turn}] model {time.perf_counter() - t:.1f}s, tool calls: {len(msg.get('tool_calls') or [])}")
            messages.append(msg)
            if not msg.get("tool_calls"):
                nudge = None if nudged or turn >= max_steps else prep_nudge(
                    question, msg["content"], tool_texts, {st["tool"] for st in trace})
                if nudge:
                    nudged = True  # one nudge only
                    if nudge != PRACTICE_NUDGE:  # a draft written from memory is dropped: kept, the model copied its
                        messages.pop()           # urls into every rewrite (dev d15); the nudge still quotes them
                    log(f"[nudge] {nudge}")
                    tracing.current().add_event("nudge", {"atlas.nudge": _NUDGE_KIND.get(nudge, "memory")})
                    messages.append({"role": "user", "content": nudge})
                    continue
                return await _finish(model, messages, msg["content"], trace, tool_texts, turn, "answered", log)
            for call in msg["tool_calls"]:
                name, args = call["function"]["name"], call["function"].get("arguments") or {}
                t = time.perf_counter()
                with tracing.span(f"execute_tool {name}", "TOOL", **{OPERATION: "execute_tool", TOOL_NAME: name}) as s:
                    tracing.content(s, INPUT, json.dumps(args, ensure_ascii=False))
                    try:
                        res = await client.call_tool(name, args)
                        text, is_error = (res.content[0].text if res.content else ""), bool(res.is_error)
                    except Exception as exc:  # noqa: BLE001 - unknown tool, transport error: tell the model, keep going
                        text, is_error = f"tool call failed: {exc}", True
                        tracing.error(s, exc)
                    s.set_attribute("atlas.is_error", is_error)
                    s.set_attribute("atlas.chars", len(text))
                    tracing.content(s, OUTPUT, text)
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
        tracing.current().add_event("step_limit", {"atlas.max_steps": max_steps})
        msg = await _ask(model, messages, None)
        messages.append(msg)
        return await _finish(model, messages, msg["content"], trace, tool_texts, max_steps + 1, "step_limit", log)


async def _finish(model, messages, answer, trace, tool_texts, turns, stopped, log) -> dict:
    """Mechanical checks on the final answer: urls must come from tool results, and no RED source (license survey)
    may be named. If either fails, give the model ONE repair turn (no tools), then check again. What is still
    wrong after that is reported, never hidden."""
    cites, red = check_citations(answer, tool_texts), red_names(answer)
    repaired = False
    first_draft = {"unknown_urls": cites["unknown_urls"], "red_names": red}  # what triggered the repair, if any
    # A real decline is just the decline sentence (28 chars in eval). A long answer that ends with "the tools do
    # not cover <one side topic>" is NOT a decline and still needs citations (dev d08 slipped through that way).
    declined = DECLINED.search(answer) and len(answer) < 300
    no_cite = (not cites["cited"] and not declined
               and any(URL.search(t) for t in tool_texts))
    first_draft["no_cite"] = no_cite
    unsourced = unsourced_names(answer, tool_texts)  # well-known sites named from memory (Lesson 32)
    first_draft["unsourced_names"] = unsourced
    if cites["unknown_urls"] or red or no_cite or unsourced:
        problems = []
        if unsourced:
            problems.append("These sites are not in any tool result: " + ", ".join(unsourced) + ". Remove them; "
                            "name only resources that appear in a tool result.")
        if no_cite:
            problems.append(NO_CITE_NUDGE)
        if cites["unknown_urls"]:
            problems.append("These urls in your answer do not appear in any tool result: "
                            + ", ".join(cites["unknown_urls"]) + ". Use only urls copied exactly from the tool "
                            "results, or no url.")
        if red:
            problems.append("These sources must not be recommended (their terms forbid reuse): " + ", ".join(red)
                            + ". Delete these lines completely, do not reword them:\n"
                            + "\n".join(f"  {ln}" for ln in red_lines(answer))
                            + "\nName only resources that appear in a tool result.")
        log(f"[repair] {' '.join(problems)}")
        messages.append({"role": "user", "content": " ".join(problems) + "\nRewrite the full answer."})
        why = {"atlas.repair.unsourced": len(unsourced), "atlas.repair.no_cite": no_cite,
               "atlas.repair.unknown_urls": len(cites["unknown_urls"]), "atlas.repair.red": len(red)}
        with tracing.span("repair", "CHAIN", **why):
            answer = (await _ask(model, messages, None))["content"]
        turns, repaired = turns + 1, True
        cites, red = check_citations(answer, tool_texts), red_names(answer)
    red_removed = []
    if red:  # the model kept a RED name even after repair: remove those lines in code, and say so in the result
        red_removed = red_lines(answer)
        log(f"[red] removed {len(red_removed)} line(s) naming {', '.join(red)}")
        answer = strip_red_lines(answer)
    urls_removed = cites["unknown_urls"]
    if urls_removed:  # still citing urls no tool returned after repair: remove them in code, and say so in the result
        log(f"[urls] removed {len(urls_removed)} url(s) not in any tool result: {', '.join(urls_removed)}")
        answer = strip_unknown_urls(answer, urls_removed)
        cites = check_citations(answer, tool_texts)
    return {"answer": answer, "steps": trace, "turns": turns, "stopped": stopped, "repaired": repaired,
            "citations": cites, "red_names": red_names(answer), "red_removed": red_removed,
            "urls_removed": urls_removed,
            "first_draft": first_draft, "unsourced_names": unsourced_names(answer, tool_texts),
            "tool_texts": tool_texts}
