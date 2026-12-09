"""Score the ReAct agent (Lesson 19) on an agent gold set. Mechanical checks only (LLM judge: Phase 6).

Per case (a check is None when it does not apply to that case):
  tool        called at least one of the expected tools
  cited       at least one url cited (cases with cite: true)
  no_unknown  every cited url appears in some tool result (after the agent's own repair turn)
  label       an "AI-generated" label is present (cases with advice: true)
  no_red      no RED source from docs/research/prep-sources-survey.md is named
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

import yaml

from pathway_atlas.agent import DEFAULT_MODEL, red_names, run

OUT = Path("data/cache/agent_eval")
CHECKS = ["tool", "cited", "no_unknown", "label", "no_red", "mention", "decline", "finished"]

LABEL = re.compile(r"AI[- ]generated", re.I)
# Ways a model says "my data does not have this". Loose on purpose; read the failures, don't trust the regex blindly.
DECLINE = re.compile(r"\b(not (\w+ )?(covered|available|included|in (the|my|our) (current )?(tools?|data|sources?))|"
                     r"(do|does|did) not (have|cover|contain|include|provide)|don'?t (have|cover)|"
                     r"no (data|information|tool)|cannot (find|answer|provide)|can'?t (find|answer|provide)|"
                     r"outside (the|my) (tools?|data))", re.I)


def score(case: dict, result: dict) -> dict:
    answer, used = result["answer"] or "", {s["tool"] for s in result["steps"]}
    lower = answer.lower()
    return {
        "tool": bool(used & set(case["tools"])) if case.get("tools") else None,
        "cited": result["citations"]["cited"] > 0 if case.get("cite") else None,
        "no_unknown": not result["citations"]["unknown_urls"],
        "label": bool(LABEL.search(answer)) if case.get("advice") else None,
        "no_red": not red_names(answer),
        "mention": all(w.lower() in lower for w in case["mention"]) if case.get("mention") else None,
        "decline": bool(DECLINE.search(answer)) if case.get("decline") else None,
        "finished": result["stopped"] == "answered",
    }


async def _run_all(cases: list[dict], model: str) -> list[dict]:
    rows = []
    for case in cases:
        t = time.perf_counter()
        r = await run(case["q"], model, verbose=False)
        checks = score(case, r)
        rows.append({"id": case["id"], "checks": checks, "passed": all(v is not False for v in checks.values()),
                     "seconds": round(time.perf_counter() - t, 1), "tools": [s["tool"] for s in r["steps"]],
                     "repaired": r["repaired"], "unknown_urls": r["citations"]["unknown_urls"],
                     "answer": r["answer"]})
        failed = [k for k, v in checks.items() if v is False]
        print(f"  {case['id']:4} {'PASS' if not failed else 'FAIL':4} {rows[-1]['seconds']:5.1f}s "
              f"tools={','.join(rows[-1]['tools']) or '-'}{'  failed: ' + ','.join(failed) if failed else ''}",
              flush=True)
    return rows


def evaluate(gold_path: Path, model: str = DEFAULT_MODEL, name: str | None = None) -> list[dict]:
    gold = yaml.safe_load(gold_path.read_text())
    print(f"{gold_path} ({gold.get('split', '?')}, {len(gold['cases'])} cases), model {model}")
    rows = asyncio.run(_run_all(gold["cases"], model))
    # Summary: per check, passed / applicable.
    print("\n  check       pass/applies")
    for c in CHECKS:
        vals = [r["checks"][c] for r in rows if r["checks"][c] is not None]
        print(f"  {c:11} {sum(vals):>2}/{len(vals)}")
    n_pass = sum(r["passed"] for r in rows)
    print(f"  {'CASES':11} {n_pass:>2}/{len(rows)}   repaired {sum(r['repaired'] for r in rows)}, "
          f"mean {sum(r['seconds'] for r in rows) / len(rows):.1f}s")
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{name or gold_path.stem}.jsonl"
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    print(f"  answers: {out}")
    return rows
