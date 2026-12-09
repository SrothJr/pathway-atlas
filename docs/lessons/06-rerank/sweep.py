"""Lesson 6 sweep: hybrid vs hybrid + reranker (instruction x depth x kind filter), gold set v0, bge-m3.
Run: uv run python docs/lessons/06-rerank/sweep.py [eval/gold_v1.yaml]   (needs Qdrant up + index built, Ollama with qwen3-reranker-0.6b)
"""

import sys
import time
from pathlib import Path

from pathway_atlas.eval.retrieval import load_cards, load_gold, score

cards = load_cards(Path("data/processed/cards.jsonl"))
gold = load_gold(Path(sys.argv[1] if len(sys.argv) > 1 else "eval/gold_v0.yaml"), cards)
configs = [(0, "-")] + [(n, i) for i in ("generic", "strict") for n in (10, 20, 30)]
if len(sys.argv) > 2 and sys.argv[2] == "--short":  # only the settings that matter for the decision
    configs = [(0, "-"), (10, "strict"), (20, "strict")]
print(f"{'setting':34} {'hit@1':>6} {'hit@5':>6} {'rec@10':>7} {'MRR':>6} {'occ hit@1':>10} {'ms/q':>7}")
for oracle in (False, True):
    for n, instruct in configs:
        t = time.perf_counter()
        r = score(cards, gold, "bge-m3", "qdrant", oracle, "hybrid", n, instruct if n else "generic")
        ms = (time.perf_counter() - t) * 1000 / len(gold)
        s, occ = r["all"], r["by_type"]["occupation"]
        label = f"{'rerank' + str(n) + ' ' + instruct if n else 'hybrid only'}{' +kind' if oracle else ''}"
        print(f"{label:34} {s['hit@1']:6.2f} {s['hit@5']:6.2f} {s['recall@10']:7.2f} {s['MRR']:6.2f} "
              f"{occ['hit@1']:10.2f} {ms:7.0f}", flush=True)
