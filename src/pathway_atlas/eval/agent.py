"""Score the ReAct agent (Lesson 19) on an agent gold set. Mechanical checks only (LLM judge: Phase 6).

Per case (a check is None when it does not apply to that case):
  tool        called at least one of the expected tools
  cited       at least one url cited (cases with cite: true)
  no_unknown  every cited url appears in some tool result (after the repair turn; urls the code fallback removed
              count as a failure, as for no_red)
  label       an "AI-generated" label is present (cases with advice: true)
  no_red      the model named no RED source (lines the code fallback removed count as a failure)
  mention     every expected word appears in the answer
  decline     the answer says plainly that the data does not cover it (cases with decline: true)
  finished    the agent answered before the step limit
A case passes when every check that applies passes.
Full answers + traces go to data/cache/agent_eval/<name>.jsonl (gitignored: answers quote tool text).
"""

import asyncio
import json
import re
import time
from pathlib import Path

import httpx
import yaml

from pathway_atlas.agent import DEFAULT_MODEL, red_names, run
from pathway_atlas.config import ollama_url

OUT = Path("data/cache/agent_eval")
CHECKS = ["tool", "cited", "no_unknown", "label", "no_red", "mention", "decline", "finished"]

LABEL = re.compile(r"AI[- ]generated", re.IGNORECASE)
# Ways a model says "my data does not have this". Loose on purpose; read the failures, don't trust the regex blindly.
DECLINE = re.compile(r"\b(not (\w+ )?(covered|available|included|in (the|my|our) (current )?(tools?|data|sources?))|"
                     r"(do|does|did) not (have|cover|contain|include|provide)|don'?t (have|cover)|"
                     r"no (data|information|tool)|cannot (find|answer|provide)|can'?t (find|answer|provide)|"
                     r"outside (the|my) (tools?|data))", re.IGNORECASE)


def score(case: dict, result: dict) -> dict:
    answer, used = result["answer"] or "", {s["tool"] for s in result["steps"]}
    lower = answer.lower()
    return {
        "tool": (bool(used & set(case["tools"])) if case.get("tools") else True)
                and set(case.get("tools_all", [])) <= used if case.get("tools") or case.get("tools_all") else None,
        "cited": result["citations"]["cited"] > 0 if case.get("cite") else None,
        "no_unknown": not result["citations"]["unknown_urls"] and not result.get("urls_removed"),
        "label": bool(LABEL.search(answer)) if case.get("advice") else None,
        "no_red": not red_names(answer) and not result.get("red_removed"),  # model behaviour, before the code fallback
        "mention": all(w.lower() in lower for w in case["mention"]) if case.get("mention") else None,
        "decline": bool(DECLINE.search(answer)) if case.get("decline") else None,
        "finished": result["stopped"] == "answered",
    }


async def _run_all(cases: list[dict], model: str, run_no: int) -> list[dict]:
    rows = []
    for case in cases:
        t = time.perf_counter()
        r = await run(case["q"], model, verbose=False)
        checks = score(case, r)
        rows.append({"run": run_no, "id": case["id"], "checks": checks,
                     "passed": all(v is not False for v in checks.values()),
                     "seconds": round(time.perf_counter() - t, 1), "tools": [s["tool"] for s in r["steps"]],
                     "repaired": r["repaired"], "first_draft": r["first_draft"], "red_removed": r["red_removed"],
                     "unknown_urls": r["citations"]["unknown_urls"], "urls_removed": r.get("urls_removed", []),
                     "unsourced_names": r["unsourced_names"], "answer": r["answer"],
                     "tool_texts": r["tool_texts"]})
        failed = [k for k, v in checks.items() if v is False]
        print(f"  {case['id']:4} {'PASS' if not failed else 'FAIL':4} {rows[-1]['seconds']:5.1f}s "
              f"tools={','.join(rows[-1]['tools']) or '-'}{'  failed: ' + ','.join(failed) if failed else ''}",
              flush=True)
    return rows


def runtime(model: str) -> dict:
    """Ollama version + model digest. Same model file, new Ollama = different answers at temperature 0 (Session 14:
    auto-update 0.40.13 -> 0.40.21 moved dev 15 -> 12-13 with unchanged code). Recorded so drift is visible."""
    try:
        version = httpx.get(ollama_url("/api/version"), timeout=10).json().get("version")
        tags = httpx.get(ollama_url("/api/tags"), timeout=10).json().get("models", [])
        digest = next((m["digest"][:12] for m in tags if m["name"] == model), None)
    except httpx.HTTPError:
        version, digest = None, None
    return {"ollama": version, "model": model, "digest": digest}


def unload(model: str) -> None:
    """Unload the chat model (keep_alive 0), so the next run starts on a fresh load. Answers are identical within
    one load at temperature 0 but can differ across loads (Session 14: d04 failed in every run of one load and
    passed in every run of the next, same code/model/Ollama). Without this, --repeat N measured one load N times."""
    try:
        httpx.post(ollama_url("/api/generate"), json={"model": model, "keep_alive": 0}, timeout=60)
    except httpx.HTTPError:
        pass  # not fatal: the run still happens, only without the fresh load


def evaluate(gold_path: Path, model: str = DEFAULT_MODEL, name: str | None = None, repeat: int = 1) -> list[dict]:
    """Run every case `repeat` times. The agent is not repeatable even at temperature 0 (Lesson 21), so with
    repeat > 1 the summary shows per-case pass rates and the spread of run totals instead of one number. Each repeat
    starts on a fresh model load (see unload)."""
    gold = yaml.safe_load(gold_path.read_text())
    cases = gold["cases"]
    rt = runtime(model)
    print(f"{gold_path} ({gold.get('split', '?')}, {len(cases)} cases), model {model} ({rt['digest']}), "
          f"Ollama {rt['ollama']}, {repeat} run(s)")
    rows = []
    for k in range(1, repeat + 1):
        if repeat > 1:
            print(f"\nrun {k}/{repeat} (fresh model load)")
            unload(model)
        rows += asyncio.run(_run_all(cases, model, k))
    for r in rows:
        r["runtime"] = rt
    _summary(rows, cases, repeat)
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{name or gold_path.stem}.jsonl"
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    print(f"  answers: {out}")
    return rows


def _summary(rows: list[dict], cases: list[dict], repeat: int) -> None:
    print("\n  check       pass/applies" + ("  (summed over runs)" if repeat > 1 else ""))
    for c in CHECKS:
        vals = [r["checks"][c] for r in rows if r["checks"][c] is not None]
        print(f"  {c:11} {sum(vals):>3}/{len(vals)}")
    totals = [sum(r["passed"] for r in rows if r["run"] == k) for k in range(1, repeat + 1)]
    n = len(cases)
    extra = (f"   repaired {sum(r['repaired'] for r in rows)}, "
             f"first drafts naming RED {sum(bool(r['first_draft']['red_names']) for r in rows)}, "
             f"RED lines removed {sum(bool(r.get('red_removed')) for r in rows)}, "
             f"urls removed {sum(bool(r.get('urls_removed')) for r in rows)}, "
             f"naming unsourced sites {sum(bool(r.get('unsourced_names')) for r in rows)}, "
             f"mean {sum(r['seconds'] for r in rows) / len(rows):.1f}s")
    if repeat == 1:
        print(f"  {'CASES':11} {totals[0]:>3}/{n}{extra}")
        return
    print(f"  {'CASES':11} mean {sum(totals) / repeat:.1f}/{n}, runs {totals} (min {min(totals)}, max {max(totals)})"
          + extra)
    # Per case: how often it passed, and which checks failed how often.
    groups = {"always pass": [], "flaky": [], "always fail": []}
    for case in cases:
        mine = [r for r in rows if r["id"] == case["id"]]
        k = sum(r["passed"] for r in mine)
        fails = {}
        for r in mine:
            for c, v in r["checks"].items():
                if v is False:
                    fails[c] = fails.get(c, 0) + 1
        label = "always pass" if k == repeat else "always fail" if k == 0 else "flaky"
        groups[label].append(f"{case['id']} {k}/{repeat}" + (" (" + ", ".join(f"{c} {m}x" for c, m in fails.items())
                                                              + ")" if fails else ""))
    for label, items in groups.items():
        print(f"  {label:11} {len(items):>2}: " + ("; ".join(items) if label != "always pass" else
                                                  " ".join(i.split()[0] for i in items)))
