"""Lessons 10-11: whole-posting search vs splitting a posting into requirements.

A = whole-posting hybrid search (Phase 2 baseline)
B = per-requirement search merged round robin (the ranking variant measured in Lesson 10, rejected there)
C = everything the shipped analyze_job_requirements returns (occupations + matches + per-requirement matches)

Metrics (pre-registered in docs/DECISIONS.md): equal-budget recall (B and C vs A at the same number of cards),
plus recall@10 and MRR for B vs A.

uv run python docs/lessons/10-job-requirements/compare.py [GOLD] [--type posting|long_posting] [--show]
"""

import argparse
from pathlib import Path

from pathway_atlas.embed import embed
from pathway_atlas.eval.retrieval import judge, load_cards, load_gold
from pathway_atlas.jobs import MODEL, analyze_posting, split_posting
from pathway_atlas.store import search, search_embedded

ap = argparse.ArgumentParser()
ap.add_argument("gold", nargs="?", default="eval/gold_v0.yaml")
ap.add_argument("--type", default="posting", choices=["posting", "long_posting"])
ap.add_argument("--show", action="store_true", help="print title, requirements and set_aside per posting")
args = ap.parse_args()


def analyze_merged(text: str, per_requirement: int = 3, occupations: int = 3) -> dict:
    """B: occupations + whole-posting top 3 + per-requirement top 3, as separate lists."""
    parts = split_posting(text)
    vecs = embed([text] + parts["requirements"], MODEL, "query")
    lists = [search_embedded(text, vecs[0], MODEL, "hybrid", occupations, ["occupation"]),
             search_embedded(text, vecs[0], MODEL, "hybrid", per_requirement, ["skill", "tool"])]
    lists += [search_embedded(q, v, MODEL, "hybrid", per_requirement, ["skill", "tool"])
              for q, v in zip(parts["requirements"], vecs[1:])]
    return {"lists": lists, **parts}


def flatten(lists: list[list[dict]]) -> list[str]:
    """Round robin: rank-1 of every list, then rank-2 of every list, ...; duplicates dropped."""
    out, seen = [], set()
    for rank in range(max(map(len, lists))):
        for lst in lists:
            if rank < len(lst) and lst[rank]["id"] not in seen:
                seen.add(lst[rank]["id"])
                out.append(lst[rank]["id"])
    return out


def recall(rel: set, ids: list[str]) -> float:
    return len(rel & set(ids)) / len(rel)


gold = [g for g in load_gold(Path(args.gold), load_cards(Path("data/processed/cards.jsonl"))) if g["type"] == args.type]
rows = []
for g in gold:
    rel = g["relevant_ids"]
    res_b = analyze_merged(g["q"])
    b = flatten(res_b["lists"])
    res_c = analyze_posting(g["q"])
    c = flatten([res_c["occupations"], res_c["matches"]] + [r["matches"] for r in res_c["requirements"]])
    whole = [h["id"] for h in search(g["q"], limit=max(10, len(b), len(c)))]
    row = {"r10_a": judge(g, whole)["recall10"], "r10_b": judge(g, b)["recall10"],
           "mrr_a": 1 / judge(g, whole)["first_rank"], "mrr_b": 1 / judge(g, b)["first_rank"],
           "eb_a_b": recall(rel, whole[:len(b)]), "eb_b": recall(rel, b),
           "eb_a_c": recall(rel, whole[:len(c)]), "eb_c": recall(rel, c), "nb": len(b), "nc": len(c)}
    rows.append(row)
    first_line = g["q"].strip().splitlines()[0][:50]
    print(f"r@10 {row['r10_a']:.2f}->{row['r10_b']:.2f}  B@{row['nb']:<2} {row['eb_a_b']:.2f}->{row['eb_b']:.2f}"
          f"  C@{row['nc']:<2} {row['eb_a_c']:.2f}->{row['eb_c']:.2f}  {first_line}")
    if args.show:
        print(f"      title={res_c['title']!r}\n      reqs={res_c['requirements'] and [r['requirement'] for r in res_c['requirements']]}"
              f"\n      set_aside={res_c['set_aside']}")


def avg(k: str) -> float:
    return sum(r[k] for r in rows) / len(rows)


print(f"\n{args.gold} {args.type} n={len(rows)}")
print(f"  B vs A  recall@10 {avg('r10_a'):.2f} -> {avg('r10_b'):.2f}   MRR {avg('mrr_a'):.2f} -> {avg('mrr_b'):.2f}")
print(f"  B vs A  equal-budget recall {avg('eb_a_b'):.2f} -> {avg('eb_b'):.2f}  (avg {avg('nb'):.0f} cards)")
print(f"  C vs A  equal-budget recall {avg('eb_a_c'):.2f} -> {avg('eb_c'):.2f}  (avg {avg('nc'):.0f} cards)")
