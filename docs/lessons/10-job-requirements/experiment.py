"""Lesson 10 throwaway: whole-posting search vs naive split + per-requirement search, on gold v0 (dev) postings."""

import re
from pathlib import Path

from pathway_atlas.eval.retrieval import judge, load_cards, load_gold
from pathway_atlas.store import search

gold = [g for g in load_gold(Path("eval/gold_v0.yaml"), load_cards(Path("data/processed/cards.jsonl")))
        if g["type"] == "posting"]


def naive_split(text: str) -> list[str]:
    parts = re.split(r"[.,:;/()]|\band\b", text)
    return [p.strip() for p in parts if len(p.strip()) > 2]


def round_robin(lists: list[list[dict]]) -> list[str]:
    out = []
    for rank in range(max(map(len, lists))):
        for lst in lists:
            if rank < len(lst) and lst[rank]["id"] not in out:
                out.append(lst[rank]["id"])
    return out


tot = {"whole": 0, "split": 0}
for g in gold:
    whole = [h["id"] for h in search(g["q"], limit=10)]
    pieces = naive_split(g["q"])
    occ = search(g["q"], limit=3, kinds=["occupation"])
    per = [search(p, limit=5, kinds=["skill", "tool"]) for p in pieces]
    split = round_robin([occ] + per)[:10]
    a, b = judge(g, whole)["recall10"], judge(g, split)["recall10"]
    tot["whole"] += a; tot["split"] += b
    print(f"{a:.2f} -> {b:.2f}  {g['q'][:60]}\n      pieces: {pieces}")
print({k: round(v / len(gold), 2) for k, v in tot.items()})
