"""Score cited answers over the gold set. Mechanical checks only (no LLM judge yet; that is Phase 6).

Per answer:
  has_citation       at least one [n]
  invalid            cites a source number that was not given (made-up citation)
  uncited share      sentences without any [n] (possible unsupported claims), out of all sentences
  sources_have_gold  a gold right card is among the sources given (retrieval ceiling for the next metric)
  cites_gold         at least one CITED card is a gold right card
Full answers are written to data/cache/answers/<model>.jsonl (gitignored: they quote third-party card text).
"""

import json
from pathlib import Path

from pathway_atlas.answer import answer
from pathway_atlas.eval.retrieval import load_cards, load_gold

OUT = Path("data/cache/answers")


def run(llms: list[str], cards_path: Path, gold_path: Path, rerank_n: int = 0) -> None:
    gold = load_gold(gold_path, load_cards(cards_path))
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"{'model':16} {'cited':>6} {'invalid':>8} {'uncited':>8} {'src gold':>9} {'cites gold':>11} {'gen s':>6}")
    for llm in llms:
        answer(gold[0]["q"], llm)  # warm-up: load the model so load time doesn't count
        rows = []
        with (OUT / f"{llm.replace(':', '_')}.jsonl").open("w") as f:
            for g in gold:
                res = answer(g["q"], llm, rerank_n)
                c = res["check"]
                rows.append({"has": bool(c["cited"]), "invalid": bool(c["invalid"]),
                             "uncited": len(c["uncited_sentences"]) / max(c["sentences"], 1),
                             "src_gold": any(s["id"] in g["relevant_ids"] for s in res["sources"]),
                             "cites_gold": any(u["id"] in g["relevant_ids"] for u in res["used"]),
                             "gen_s": res["generate_s"]})
                f.write(json.dumps({"q": g["q"], "answer": res["answer"], "used": [u["title"] for u in res["used"]],
                                    "check": c, "generate_s": res["generate_s"]}) + "\n")
        n = len(rows)
        avg = lambda k, rows=rows, n=n: sum(r[k] for r in rows) / n
        print(f"{llm:16} {avg('has'):6.2f} {avg('invalid'):8.2f} {avg('uncited'):8.2f} {avg('src_gold'):9.2f} "
              f"{avg('cites_gold'):11.2f} {avg('gen_s'):6.1f}", flush=True)
