"""Lesson 10: posting recall@10, whole-posting hybrid search vs per-requirement search merged round robin.

This is the experiment that was measured (and rejected as a ranking method); the project code no longer merges.

uv run python docs/lessons/10-job-requirements/compare.py [eval/gold_v0.yaml] [--show]
"""

import sys
from pathlib import Path

from pathway_atlas.eval.retrieval import judge, load_cards, load_gold
from pathway_atlas.embed import embed
from pathway_atlas.jobs import MODEL, split_posting
from pathway_atlas.store import search_embedded
from pathway_atlas.store import search



def analyze_merged(text: str, per_requirement: int = 3, occupations: int = 3) -> dict:
    """The measured variant: occupations + whole-posting top 3 + per-requirement top 3, as separate lists."""
    parts = split_posting(text)
    vecs = embed([text] + parts["requirements"], MODEL, "query")
    lists = [search_embedded(text, vecs[0], MODEL, "hybrid", occupations, ["occupation"]),
             search_embedded(text, vecs[0], MODEL, "hybrid", per_requirement, ["skill", "tool"])]
    lists += [search_embedded(q, v, MODEL, "hybrid", per_requirement, ["skill", "tool"])
              for q, v in zip(parts["requirements"], vecs[1:])]
    return {"lists": lists, **parts}


def flatten(res: dict) -> list[dict]:
    """Round robin: rank-1 of every list, then rank-2 of every list, ...; duplicates dropped."""
    out, seen = [], set()
    for rank in range(max(map(len, res["lists"]))):
        for lst in res["lists"]:
            if rank < len(lst) and lst[rank]["id"] not in seen:
                seen.add(lst[rank]["id"])
                out.append(lst[rank])
    return out


args = [a for a in sys.argv[1:] if not a.startswith("--")]
gold_path = Path(args[0] if args else "eval/gold_v0.yaml")
gold = [g for g in load_gold(gold_path, load_cards(Path("data/processed/cards.jsonl"))) if g["type"] == "posting"]

rows = []
for g in gold:
    res = analyze_merged(g["q"])
    flat = [h["id"] for h in flatten(res)]
    n_out = len(flat)  # equal budget: whole-posting search gets as many cards as the tool returned
    whole_ids = [h["id"] for h in search(g["q"], limit=max(10, n_out))]
    whole, split = judge(g, whole_ids), judge(g, flat)
    rel = g["relevant_ids"]
    rec_w, rec_a = len(rel & set(whole_ids[:n_out])) / len(rel), len(rel & set(flat)) / len(rel)
    rows.append((whole["recall10"], split["recall10"], whole["first_rank"], split["first_rank"], rec_w, rec_a))
    print(f"r@10 {whole['recall10']:.2f} -> {split['recall10']:.2f}   r@{n_out:<2} {rec_w:.2f} -> {rec_a:.2f}"
          f"  {g['q'][:60]}")
    if "--show" in sys.argv:
        print(f"      title={res['title']!r} reqs={res['requirements']}"
              f" set_aside={res['set_aside']}")
n = len(rows)
print(f"\n{gold_path} postings n={n}: recall@10 whole {sum(r[0] for r in rows) / n:.2f} -> "
      f"analyze {sum(r[1] for r in rows) / n:.2f}; MRR whole {sum(1 / r[2] for r in rows) / n:.2f} -> "
      f"analyze {sum(1 / r[3] for r in rows) / n:.2f}\n  equal budget (all cards the tool returns): recall whole "
      f"{sum(r[4] for r in rows) / n:.2f} -> analyze {sum(r[5] for r in rows) / n:.2f}")
