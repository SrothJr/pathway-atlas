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
