"""Job prep mode, part 2: mock interview (Lesson 29). A workflow with a conversation loop.

Code holds the state (which skill, which question, the answers); the model plays two separate roles:
  interviewer: one question for a gap skill (sees the skill's definition and the questions already asked)
  grader:      verdict + feedback + a better answer for the user's answer to that question
Both replies use Ollama structured output (a JSON schema), so code never parses free text.
Skills, order and practice links come from `prep_mode.gather` (MCP tools, cited). Everything the model writes is
AI-generated and shown so. Privacy: answers go only to local Ollama; nothing is saved.
"""

import asyncio
import json
from collections.abc import Callable

import httpx

from pathway_atlas.agent import DEFAULT_MODEL, _log
from pathway_atlas.config import ollama_url
from pathway_atlas.prep_mode import DEFINITION_CHARS, clean_practice, gather

VERDICTS = ["good", "partial", "wrong", "no answer"]
# Commands are handled by code and never sent to the model (owner typed "next" and it was graded as an answer).
SKIP = {"skip", "next", "pass", "s", "n"}
QUIT = {"quit", "exit", "stop", "q"}

INTERVIEWER = """You are the interviewer in a practice interview for a job seeker (skill practice, not the
employer's real interview). You get one skill, its definition, the target job and the questions already asked.
Ask ONE new question about this skill as the job would use it: question {k} of {n}, so start basic and get harder.
Short and clear, answerable in a few sentences. No urls, no website or book names."""

GRADER = """You grade one answer in a practice interview for a job seeker. You get the skill, its definition, the
question and the candidate's answer. Judge the content, not the English. Talk to the candidate as "you".
- feedback: only judge the answer, in at most 2 sentences: what was right, what was missing or wrong. Do not
  explain the correct answer here. For "no answer", one short sentence is enough.
- better_answer: the correct answer, in at most 3 sentences. This is the only place to explain it.
No urls, no website or book names. Verdicts: good (correct and complete enough), partial (on the right track, key
parts missing), wrong (mostly incorrect), no answer (empty, off-topic or "I don't know")."""

QUESTION_SCHEMA = {"type": "object", "properties": {"question": {"type": "string"}}, "required": ["question"]}
GRADE_SCHEMA = {"type": "object", "properties": {
    "verdict": {"type": "string", "enum": VERDICTS}, "feedback": {"type": "string"},
    "better_answer": {"type": "string"}}, "required": ["verdict", "feedback", "better_answer"]}


def json_chat(model: str, system: str, user: dict, schema: dict) -> dict:
    """One chat call whose reply must match `schema` (Ollama structured output). Temperature 0, no thinking."""
    body = {"model": model, "stream": False, "think": False, "options": {"temperature": 0}, "format": schema,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": json.dumps(user, ensure_ascii=False)}]}
    r = httpx.post(ollama_url("/api/chat"), json=body, timeout=900)
    r.raise_for_status()
    return json.loads(r.json()["message"]["content"])


def clean(text: str) -> str:
    """Same guard as `prep`: lines with a url or a RED source name are dropped."""
    return clean_practice(text)[0].strip()


def _material(p: dict, job: str | None) -> dict:
    return {"skill": p["skill"]["title"], "definition": p["skill"]["text"][:DEFINITION_CHARS], "job": job or "",
            "importance": p["importance"]}


def brief(g: dict, prep: list[dict]) -> str:
    """Code-written, short version of `prep_mode.render_facts` for the interview (the owner found the full block
    too long before the first question). One line per practised skill: its first cited fact, its url, and how many
    more facts and practice links `--details` shows. Every fact shown keeps its url; nothing comes from the model."""
    plan = g["plan"]
    lines = [f"# Mock interview: {g['job'] or 'pasted posting'} (facts from the tools; --details shows all)"]
    known = [s["input"] for s in plan["skipped"] if s["reason"] == "already known"]
    if known:
        lines.append("Already known (skipped): " + ", ".join(known))
    lines.append("Skills to practise, in learning order:")
    for i, p in enumerate(prep, 1):
        ev, ps = p["evidence"], p["practice_sources"]
        fact = f"{ev[0]['statement']} [{ev[0]['url']}]" if ev else "no importance data in our sources"
        more = [f"+{len(ev) - 1} fact(s)" if len(ev) > 1 else "", f"{len(ps)} practice link(s)"]
        lines.append(f"{i}. {p['skill']['title']}: {fact} ({', '.join(m for m in more if m)})")
    rest = [p["skill"]["title"] for p in g["prep"][len(prep):]]
    if rest:
        lines.append("Other gap skills (not in this interview): " + ", ".join(rest))
    pre = sum(not s["requested"] for s in plan["steps"])
    other = len(plan["skipped"]) - len(known)
    notes = ([f"{pre} prerequisite(s) to learn first"] if pre else []) + \
        ([f"{other} skill(s) not planned"] if other else []) + \
        ([f"{len(g['unmatched'])} posting line(s) not matched"] if g["unmatched"] else [])
    if notes:
        lines.append("Also: " + "; ".join(notes) + " (see --details).")
    return "\n".join(lines)


def summary(results: list[dict], prep: list[dict]) -> str:
    """Code-written: per skill, the verdicts ("skipped", "not reached" included); for skills not answered well,
    the cited practice links."""
    lines = ["## Interview summary", "(verdicts are AI-generated; practice links come from the tools)"]
    for p in prep:
        title = p["skill"]["title"]
        # A skill skipped (or never reached after quit) is still a gap: keep its practice links.
        mine = [r["verdict"] for r in results if r["skill"] == title] or ["not reached"]
        lines.append(f"- {title}: " + ", ".join(mine))
        if any(v != "good" for v in mine):
            for s in p["practice_sources"]:
                lines.append(f"  - practise: {s['title']} ({s['verdict']}: {s['use']}) [{s['url']}]")
            if not p["practice_sources"]:
                lines.append("  - no cleared practice source for this skill in our list")
    return "\n".join(lines)


async def interview(posting: str, known: list[str], ask: Callable[[str], str], say: Callable[[str], None],
                    model: str = DEFAULT_MODEL, questions: int = 2, skills: int = 3, verbose: bool = True,
                    details: bool = False) -> dict:
    """Run the interview. `ask(prompt) -> answer` and `say(text)` do the I/O (terminal, or scripted in tests).
    Answer a SKIP word (skip, next...) = next skill, a QUIT word (quit, exit...) = stop.
    Before the first question: the short `brief`, or with `details` the full cited facts (same block as `prep`).
    Returns {"results", "summary", "facts", "steps"}."""
    log = _log if verbose else (lambda _: None)
    g = await gather(posting, known, log)
    prep = g["prep"][:skills]
    say(g["facts"] if details or not prep else brief(g, prep))
    if not prep:
        say("\nNo gap skill to practise (nothing matched the map, or you already have the skills).")
        return {"results": [], "summary": "", "facts": g["facts"], "steps": g["steps"]}
    say(f"\n## Mock interview (AI-generated questions and feedback)\n{len(prep)} skill(s), up to {questions} "
        f"question(s) each. Type your answer; 'skip' or 'next' = next skill, 'quit' = stop. Skill practice, not the "
        f"employer's real interview.")
    results, stop = [], False
    for p in prep:
        m, asked = _material(p, g["job"]), []
        say(f"\n### {m['skill']}")
        for k in range(1, questions + 1):
            q = (await asyncio.to_thread(json_chat, model, INTERVIEWER.format(k=k, n=questions),
                                         {**m, "already_asked": asked}, QUESTION_SCHEMA))["question"]
            q = clean(q) or "(question removed by the guard)"
            asked.append(q)
            answer = ask(f"\nQ{k}: {q}\n> ").strip()
            if answer.lower() in QUIT:
                stop = True
                break
            if answer.lower() in SKIP:
                results.append({"skill": m["skill"], "question": q, "verdict": "skipped"})
                break
            if not answer:
                grade = {"verdict": "no answer", "feedback": "No answer given.", "better_answer": ""}
            else:
                grade = await asyncio.to_thread(json_chat, model, GRADER, {**m, "question": q, "answer": answer},
                                                GRADE_SCHEMA)
            feedback, better = clean(grade["feedback"]), clean(grade.get("better_answer", ""))
            say(f"[{grade['verdict']}] {feedback}" + (f"\nBetter answer: {better}" if better else ""))
            results.append({"skill": m["skill"], "question": q, "verdict": grade["verdict"]})
        if stop:
            break
    s = summary(results, prep)
    say("\n" + s)
    return {"results": results, "summary": s, "facts": g["facts"], "steps": g["steps"]}
