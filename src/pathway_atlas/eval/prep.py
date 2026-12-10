"""Score `prep` skill picking (Lesson 27) on eval/prep_gold.yaml. No chat model: only embeddings + rules.

Per case: target recall (expected skills that were picked), forbidden picks (known wrong neighbours), and
unmatched lines (requirements the map does not cover must be reported, not guessed). Deterministic, so one run.
"""

from pathlib import Path

import yaml

from pathway_atlas.jobs import analyze_posting
from pathway_atlas.prep_mode import target_skills
from pathway_atlas.prereq import cards_by_id


def _hit(expected: str, picked: list[str]) -> bool:
    e = expected.lower()
    return any(e == p.lower() or e in p.lower() for p in picked)


def score(case: dict, picked: list[str], unmatched: list[dict]) -> dict:
    lines = [u["requirement"].lower() for u in unmatched]
    return {
        "missed": [t for t in case.get("targets", []) if not _hit(t, picked)],
        "forbidden": [f for f in case.get("forbidden", []) if any(f.lower() == p.lower() for p in picked)],
        "not_reported": [u for u in case.get("unmatched", []) if not any(u.lower() in ln for ln in lines)],
    }


def evaluate(gold_path: Path) -> list[dict]:
    gold = yaml.safe_load(gold_path.read_text())
    cards = cards_by_id()
    rows, totals = [], {"targets": 0, "missed": 0, "forbidden": 0, "unmatched": 0, "not_reported": 0}
    print(f"{gold_path} ({gold.get('split', '?')}, {len(gold['cases'])} cases)")
    for case in gold["cases"]:
        picked, unmatched = target_skills(analyze_posting(case["posting"]), cards)
        s = score(case, picked, unmatched)
        ok = not any(s.values())
        totals["targets"] += len(case.get("targets", []))
        totals["unmatched"] += len(case.get("unmatched", []))
        for k in ("missed", "forbidden", "not_reported"):
            totals[k] += len(s[k])
        problems = "; ".join(f"{k}: {', '.join(v)}" for k, v in s.items() if v)
        print(f"  {case['id']}  {'PASS' if ok else 'FAIL'}  picked={', '.join(picked)}"
              + (f"  unmatched={len(unmatched)}" if unmatched else "") + (f"  [{problems}]" if problems else ""))
        rows.append({"id": case["id"], "passed": ok, "picked": picked, "unmatched": unmatched, **s})
    t = totals
    print(f"\n  target recall {t['targets'] - t['missed']}/{t['targets']}, forbidden picks {t['forbidden']}, "
          f"unmatched reported {t['unmatched'] - t['not_reported']}/{t['unmatched']}, "
          f"CASES {sum(r['passed'] for r in rows)}/{len(rows)}")
    return rows


def evaluate_grader(gold_path: Path, model: str, repeat: int = 1) -> list[dict]:
    """Score the mock-interview grader: does its verdict match the gold verdict? Each run on a fresh model load."""
    from pathway_atlas.eval.agent import runtime, unload
    from pathway_atlas.interview import GRADE_SCHEMA, GRADER, json_chat

    gold = yaml.safe_load(gold_path.read_text())
    rt = runtime(model)
    print(f"{gold_path} ({len(gold['cases'])} cases), model {model} ({rt['digest']}), Ollama {rt['ollama']}, "
          f"{repeat} run(s)")
    rows = []
    for k in range(1, repeat + 1):
        unload(model)
        for c in gold["cases"]:
            user = {"skill": c["skill"], "definition": c["definition"], "question": c["question"], "answer": c["answer"]}
            got = json_chat(model, GRADER, user, GRADE_SCHEMA)["verdict"]
            rows.append({"run": k, "id": c["id"], "want": c["verdict"], "got": got, "passed": got == c["verdict"]})
    for c in gold["cases"]:
        mine = [r for r in rows if r["id"] == c["id"]]
        ok = sum(r["passed"] for r in mine)
        print(f"  {c['id']}  {ok}/{repeat}  want {c['verdict']:9} got {', '.join(r['got'] for r in mine)}")
    totals = [sum(r["passed"] for r in rows if r["run"] == k) for k in range(1, repeat + 1)]
    print(f"\n  CASES runs {totals} of {len(gold['cases'])}")
    return rows
