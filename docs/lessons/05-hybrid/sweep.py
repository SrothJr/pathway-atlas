"""Lesson 5 sweep: BM25 title boost x RRF weights, scored on the gold set (bge-m3).

Builds throwaway collections sweep__t<N> (deleted at the end), then prints one row per setting.
Run: uv run python docs/lessons/05-hybrid/sweep.py [eval/gold_v1.yaml]   (needs Qdrant up and cards.jsonl)
"""

import sys
from pathlib import Path

from pathway_atlas.embed import embed
from pathway_atlas.eval.retrieval import judge, load_cards, load_gold, summary
from pathway_atlas.store import build_index, client, search_embedded

MODEL = "bge-m3"
cards = load_cards(Path("data/processed/cards.jsonl"))
gold = load_gold(Path(sys.argv[1] if len(sys.argv) > 1 else "eval/gold_v0.yaml"), cards)
q_vecs = embed([g["q"] for g in gold], MODEL, "query")

print(f"{'setting':34} {'hit@1':>6} {'hit@5':>6} {'rec@10':>7} {'MRR':>6}   posting rec@10")
for title_repeat in (0, 2):
    coll = f"sweep__t{title_repeat}"
    build_index(cards, MODEL, title_repeat=title_repeat, name=coll)
    settings = [("dense", None), ("sparse", None)] + [("hybrid", w) for w in ((1, 1), (1, 0.5), (1, 0.3), (1, 0.2))]
    for mode, w in settings:
        if mode == "dense" and title_repeat:
            continue  # dense ignores the title boost
        rows = [judge(g, [h["id"] for h in search_embedded(g["q"], v, MODEL, mode, 100, weights=w or (1, 1),
                                                            collection=coll)])
                for g, v in zip(gold, q_vecs)]
        s, p = summary(rows), summary([r for r in rows if r["type"] == "posting"])
        label = f"{mode}{' w=' + str(w) if w else ''} title+{title_repeat}"
        print(f"{label:34} {s['hit@1']:6.2f} {s['hit@5']:6.2f} {s['recall@10']:7.2f} {s['MRR']:6.2f}   {p['recall@10']:.2f}")
    client().delete_collection(coll)
