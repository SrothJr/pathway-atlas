"""Job prep mode, part 1: practice set (Lesson 27). A WORKFLOW, not an agent.

Agent (agent.py): the model decides which tools to call. With "posting + help me prepare" it called one tool and
wrote the learning order and practice sites from memory (Session 14 baseline).
Workflow (here): code calls the MCP tools in a fixed order, then the model is called ONCE, without tools, to write
only the part that needs writing:

  analyze_job_requirements(posting) -> target skills per requirement line (jobs.pick: rule-based, no LLM)
  plan_learning_path(targets, known)  -> learning order; known targets are skipped by the tool
  get_prep_material(skill, job)       -> per requested gap skill (definition, importance, practice links)
  code renders the facts (every url comes straight from a tool result)
  model writes "Practice set (AI-generated)": questions + model answers, no urls, no site names

Limitation: lines whose wording differs from the map's names ("REST APIs" vs "RESTful API") are not matched;
they are listed, not guessed.
Privacy: posting and known skills go only to the local MCP server and local Ollama; nothing is saved.
"""

import asyncio
import json
import time

from pathway_atlas.agent import (
    DEFAULT_MODEL,
    URL,
    _chat,
    _connect,
    _log,
    red_lines,
    strip_red_lines,
)
from pathway_atlas.jobs import pick
from pathway_atlas.prereq import cards_by_id

MAX_SKILLS = 5  # practice is written for at most this many gap skills (model context, answer length)
DEFINITION_CHARS = 600  # per skill, the card text given to the model

WRITER = """You write practice material for a job seeker. You get, per skill, the skill's definition and how
important it is for the target job (from ESCO / O*NET). Write {n} practice questions per skill, from basic to
harder, each followed by a short model answer.
Rules:
- Start with the heading "## Practice set (AI-generated)". Then one "### <skill>" heading per skill, in the given
  order.
- This is skill practice, not the employer's real test. Do not claim otherwise.
- No urls, no website, course or book names. Do not add sources or citations: the answers are your own.
- Use the definition to choose what to ask; keep the questions on the skill as the job would use it.
- Concise. English."""


async def _call(client, name: str, args: dict, trace: list, log) -> dict:
    t = time.perf_counter()
    res = await client.call_tool(name, args)
    step = {"tool": name, "arguments": args, "is_error": bool(res.is_error), "seconds": round(time.perf_counter() - t, 2)}
    trace.append(step)
    log(f"  -> {name}({json.dumps(args, ensure_ascii=False)[:120]}) {'ERROR ' if step['is_error'] else ''}"
        f"{step['seconds']}s")
    if res.is_error:
        raise RuntimeError(f"{name} failed: {res.content[0].text if res.content else ''}")
    return res.structured_content or {}


def target_skills(analysis: dict, cards: dict[str, dict]) -> tuple[list[str], list[dict]]:
    """Targets from all requirement lines, in posting order, without duplicates; plus the lines with no confident
    match (with the search's candidates, so the user can see what was near)."""
    targets, unmatched = [], []
    for r in analysis.get("requirements", []):
        chosen = pick(r["requirement"], [cards.get(m["id"], m) for m in r["matches"]])
        if not chosen:
            unmatched.append({"requirement": r["requirement"], "near": [m["title"] for m in r["matches"]]})
        targets += [t for t in chosen if t not in targets]
    return targets, unmatched


def render_facts(job: str | None, plan: dict, prep: list[dict], unmatched: list[dict]) -> str:
    """The cited part, written by code: nothing here comes from the model."""
    lines = [f"# Job prep: {job or 'pasted posting'}", ""]
    known = [s for s in plan["skipped"] if s["reason"] == "already known"]
    other = [s for s in plan["skipped"] if s["reason"] != "already known"]
    if known:
        lines.append("Already known (skipped): " + ", ".join(s["input"] for s in known))
    if other:
        lines.append("Not planned: " + "; ".join(f"{s['input']} ({s['reason']})" for s in other))
    for u in unmatched:
        lines.append(f"Not matched confidently (not covered by the map, or worded differently): {u['requirement']}"
                     f" (near: {', '.join(u['near']) or 'nothing'})")
    lines += ["", "## Learning order (from the prerequisite graph)"]
    for i, s in enumerate(plan["steps"], 1):
        role = "gap skill" if s["requested"] else "prerequisite"
        before = ", ".join(sorted({e["needed_for"]["title"] for e in s["needed_for"]}))
        lines.append(f"{i}. {s['skill']['title']} ({role}{'; before ' + before if before else ''}) [{s['url']}]")
    if plan.get("note"):
        lines.append(f"\n{plan['note']}")
    lines += ["", "## Per gap skill: importance and where to practise"]
    for p in prep:
        lines.append(f"### {p['skill']['title']}")
        for e in p["evidence"]:
            lines.append(f"- {e['statement']} [{e['url']}]")
        for s in p["practice_sources"]:
            lines.append(f"- Practise: {s['title']} ({s['verdict']}: {s['use']}) [{s['url']}]")
        if not p["practice_sources"]:
            lines.append("- No cleared practice source for this skill in our list.")
    return "\n".join(lines)


def writer_input(prep: list[dict]) -> str:
    """What the model sees: titles, definitions, importance. No urls, so it has none to copy."""
    return json.dumps([{"skill": p["skill"]["title"], "definition": p["skill"]["text"][:DEFINITION_CHARS],
                        "importance": p["importance"]} for p in prep], ensure_ascii=False, indent=1)


def clean_practice(text: str) -> tuple[str, list[str]]:
    """Guard in code: the practice set may not contain urls or RED source names. Drop such lines, report them."""
    bad = [ln.strip() for ln in text.splitlines() if URL.search(ln)] + red_lines(text)
    kept = "\n".join(ln for ln in strip_red_lines(text).splitlines() if not URL.search(ln))
    return kept, bad


async def gather(posting: str, known: list[str], log=_log) -> dict:
    """The tool part of the workflow (no chat model), shared by `prep` and `interview`.
    Returns {"job", "plan", "prep", "unmatched", "targets", "steps", "facts"}."""
    trace = []
    async with _connect() as client:
        analysis = await _call(client, "analyze_job_requirements", {"posting": posting}, trace, log)
        targets, unmatched = target_skills(analysis, cards_by_id())
        job, plan, prep = analysis.get("title"), {"steps": [], "skipped": []}, []
        if targets:
            args = {"target_skills": targets, "known_skills": known or None}
            if job:
                args["occupation"] = job
            plan = await _call(client, "plan_learning_path", args, trace, log)
            for g in [s["skill"]["title"] for s in plan["steps"] if s["requested"]][:MAX_SKILLS]:
                p = await _call(client, "get_prep_material", {"skill": g, **({"occupation": job} if job else {})},
                                trace, log)
                if p.get("skill"):
                    prep.append(p)
    return {"job": job, "plan": plan, "prep": prep, "unmatched": unmatched, "targets": targets, "steps": trace,
            "facts": render_facts(job, plan, prep, unmatched)}


async def write_practice(prep: list[dict], model: str = DEFAULT_MODEL, questions: int = 3,
                         log=_log) -> tuple[str, list[str]]:
    """The one model call: practice questions for the gap skills in `prep`, then the code guard.
    Returns (practice markdown, removed lines); ("", []) when there is no gap skill."""
    if not prep:
        return "", []
    t = time.perf_counter()
    msg = await asyncio.to_thread(_chat, model, [{"role": "system", "content": WRITER.format(n=questions)},
                                                 {"role": "user", "content": writer_input(prep)}], None)
    log(f"[writer] model {time.perf_counter() - t:.1f}s")
    practice, removed = clean_practice(msg["content"])
    if removed:
        log(f"[guard] removed {len(removed)} line(s) with a url or RED source")
    return practice, removed


async def prepare(posting: str, known: list[str], model: str = DEFAULT_MODEL, questions: int = 3,
                  verbose: bool = True) -> dict:
    """Returns {"answer", "facts", "practice", "removed", "steps", "targets", "unmatched", "gap_skills"}."""
    log = _log if verbose else (lambda _: None)
    g = await gather(posting, known, log)
    facts, prep = g["facts"], g["prep"]
    if not g["targets"]:
        facts += "\n\nNo skill in the posting matched the map confidently."
    practice, removed = await write_practice(prep, model, questions, log)
    return {"answer": facts + ("\n\n" + practice if practice else ""), "facts": facts, "practice": practice,
            "removed": removed, "steps": g["steps"], "targets": g["targets"], "unmatched": g["unmatched"],
            "gap_skills": [p["skill"]["title"] for p in prep]}
