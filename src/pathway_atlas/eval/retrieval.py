"""Score retrieval against a gold set.

For every question: embed it, rank all cards by cosine similarity (brute force, no vector DB yet),
then check where the gold "relevant" cards landed.

Metrics (averaged over questions):
  hit@1      was the top result relevant?
  hit@5      was any relevant card in the top 5?
  recall@10  what fraction of the relevant cards appear in the top 10? (matters for multi-skill postings)
  MRR        mean reciprocal rank: 1/rank of the FIRST relevant card (1.0 = always first, 0.5 = usually 2nd)
"""

import json
import math
import time
from pathlib import Path

import yaml

from pathway_atlas.embed import embed
from pathway_atlas.store import index_text


def load_cards(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def load_gold(path: Path, cards: list[dict]) -> list[dict]:
    """Resolve each "source:kind:title" reference to a card id; fail loudly on anything unknown."""
    by_ref = {f"{c['source_id']}:{c['kind']}:{c['title']}": c["id"] for c in cards}
    gold = yaml.safe_load(path.read_text())
    missing = [r for case in gold["cases"] for r in case["relevant"] if r not in by_ref]
    if missing:
        raise SystemExit(f"gold set refers to cards that do not exist: {missing}")
    return [{**case, "relevant_ids": {by_ref[r] for r in case["relevant"]}} for case in gold["cases"]]


def _normalize(v: list[float]) -> list[float]:
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v]


def rank_cards(q_vec: list[float], doc_vecs: list[list[float]]) -> list[int]:
    """Indices of documents, best first. Vectors must already be unit length, so dot product = cosine."""
    scores = [sum(a * b for a, b in zip(q_vec, d)) for d in doc_vecs]
    return sorted(range(len(scores)), key=scores.__getitem__, reverse=True)


# Kind filter per gold question type, used only with --oracle-kind (an upper bound: it assumes we already know
# what kind of answer the question wants). Postings mix skills and jobs, so they get no filter.
ORACLE_KINDS = {"occupation": ["occupation"], "skill": ["skill", "tool"], "posting": None, "long_posting": None}
QDRANT_LIMIT = 100  # Qdrant returns only the top N; a right card below that counts as "not found"


def summary(rows: list[dict]) -> dict:
    n = len(rows)
    return {"n": n,
            "hit@1": sum(r["first_rank"] == 1 for r in rows) / n,
            "hit@5": sum(r["first_rank"] <= 5 for r in rows) / n,
            "recall@10": sum(r["recall10"] for r in rows) / n,
            "MRR": sum(1 / r["first_rank"] for r in rows) / n}


def judge(g: dict, order: list[str]) -> dict:
    """Where did this question's right cards land in a ranked list of card ids?"""
    first = next((r for r, cid in enumerate(order, 1) if cid in g["relevant_ids"]), math.inf)
    return {"q": g["q"], "type": g["type"], "lang": g.get("lang", "en"), "first_rank": first,
            "recall10": len(g["relevant_ids"] & set(order[:10])) / len(g["relevant_ids"])}


def score(cards: list[dict], gold: list[dict], model: str, backend: str = "brute", oracle_kind: bool = False,
          mode: str = "dense", rerank_n: int = 0, instruct: str = "strict") -> dict:
    t0 = time.perf_counter()
    doc_vecs = [_normalize(v) for v in embed([index_text(c) for c in cards], model, "document")]
    t1 = time.perf_counter()
    q_vecs = [_normalize(v) for v in embed([g["q"] for g in gold], model, "query")]
    by_id = {c["id"]: c for c in cards}

    per_q, search_ms = [], []
    for g, qv in zip(gold, q_vecs):
        kinds = ORACLE_KINDS[g["type"]] if oracle_kind else None
        t = time.perf_counter()
        if backend == "qdrant":
            from pathway_atlas.store import search_embedded

            hits = search_embedded(g["q"], qv, model, mode, QDRANT_LIMIT, kinds)
            if rerank_n:
                from pathway_atlas.rerank import rerank

                hits = rerank(g["q"], hits, rerank_n, instruct)
            order = [h["id"] for h in hits]
        else:
            order = [cards[i]["id"] for i in rank_cards(qv, doc_vecs) if not kinds or cards[i]["kind"] in kinds]
        search_ms.append((time.perf_counter() - t) * 1000)
        top3 = [f"{by_id[cid]['kind']}:{by_id[cid]['title']}" for cid in order[:3]]
        per_q.append({**judge(g, order), "top3": top3})

    by_type = {t: summary([r for r in per_q if r["type"] == t]) for t in sorted({r["type"] for r in per_q})}
    for lang in sorted({r["lang"] for r in per_q} - {"en"}):  # extra slice per non-English language, e.g. "lang:bn"
        by_type[f"lang:{lang}"] = summary([r for r in per_q if r["lang"] == lang])
    where = f"qdrant {mode}" if backend == "qdrant" else "brute dense"
    rr = f"+rerank{rerank_n}:{instruct}" if rerank_n else ""
    label = f"{model} [{where}{rr}{'+oracle' if oracle_kind else ''}]"
    return {"model": label, "search_ms": round(sum(search_ms) / len(search_ms), 1), "all": summary(per_q),
            "by_type": by_type, "per_question": per_q, "doc_embed_seconds": round(t1 - t0, 1), "dims": len(doc_vecs[0])}


def run(models: list[str], cards_path: Path, gold_path: Path, verbose: bool, backend: str = "brute",
        oracle_kind: bool = False, modes: tuple[str, ...] = ("dense",), rerank_n: int = 0,
        instruct: str = "strict") -> None:
    cards = load_cards(cards_path)
    gold = load_gold(gold_path, cards)
    print(f"{len(cards)} cards, {len(gold)} gold questions ({gold_path})\n")
    if backend == "brute" and (modes != ("dense",) or rerank_n):
        raise SystemExit("brute force does dense only; use --backend qdrant for sparse/hybrid/rerank")
    results = [score(cards, gold, m, backend, oracle_kind, mode, rerank_n, instruct) for m in models for mode in modes]

    cols = ["hit@1", "hit@5", "recall@10", "MRR"]
    print(f"\n{'model':52} {'slice':11} {'n':>3} " + " ".join(f"{c:>9}" for c in cols))
    for res in results:
        for name, s in [("all", res["all"]), *res["by_type"].items()]:
            vals = " ".join(f"{s[c]:9.2f}" for c in cols)
            print(f"{res['model']:52} {name:11} {s['n']:3} {vals}")
        print(f"{'':52} dims {res['dims']}, doc embedding {res['doc_embed_seconds']}s (0 if cached), "
              f"search {res['search_ms']} ms/question\n")

    if verbose:
        for res in results:
            print(f"--- {res['model']}: first relevant rank per question")
            for r in res["per_question"]:
                print(f"  {r['first_rank']:>4}  r@10 {r['recall10']:.2f}  [{r['type']}] {r['q'][:70]}")
                if r["first_rank"] > 1:
                    print(f"        top3: {', '.join(r['top3'])}")
