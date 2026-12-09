"""check_prerequisites (Lesson 17): what to learn before a target skill, given what the user already knows. No LLM.

1. Link the target and each known skill to cards (prep.link_skill), with twins (same skill in the other source),
   because graph edges use one card id per skill (mostly O*NET tools) while a user's "Python" may link to ESCO.
2. If the target link is `uncertain`, stop: a path for the wrong skill is worse than no path.
3. Walk the graph backwards (graph.missing_prerequisites); known skills stop the walk.
4. Return missing skills in learning order, each with the edges that explain it (source, confidence, reason,
   reviewed_by), plus the prerequisites the user already covers.
"No edges into the target" means the graph has no data for it, NOT that it has no prerequisites.
"""

import json
from contextlib import closing
from functools import lru_cache
from pathlib import Path

from pathway_atlas.graph import connect, missing_prerequisites
from pathway_atlas.prep import link_skill

CARDS = Path("data/processed/cards.jsonl")
CONFIDENT = ("exact", "contains")


@lru_cache(maxsize=1)
def cards_by_id(path: Path = CARDS) -> dict[str, dict]:
    return {c["id"]: c for c in map(json.loads, path.read_text().splitlines())}


def _ids(link: dict) -> set[str]:
    return {c["id"] for c in [link["card"], *link["twins"]] if c}


def check_prerequisites(target: str, known_skills: list[str] | None = None) -> dict:
    cards = cards_by_id()
    t = link_skill(target)
    known = []
    for s in known_skills or []:
        k = link_skill(s)
        known.append({"input": s, "card": k["card"], "twins": k["twins"], "confidence": k["confidence"]})
    known_ids = set().union(*(_ids(k) for k in known if k["confidence"] in CONFIDENT)) if known else set()

    out = {"target": t["card"], "target_twins": t["twins"], "target_confidence": t["confidence"],
           "alternatives": t["alternatives"], "known_skills": known, "already_known_target": False,
           "missing": [], "covered": [], "has_graph_data": False}
    if t["card"] is None or t["confidence"] not in CONFIDENT:
        out["status"] = "target_uncertain"
        return out
    target_ids = _ids(t)
    if target_ids & known_ids:
        out["already_known_target"] = True

    with closing(connect()) as db:
        out["has_graph_data"] = any(db.execute(
            "SELECT 1 FROM edges WHERE type = 'prerequisite' AND after_id = ? LIMIT 1", (i,)).fetchone()
            for i in target_ids)
        r = missing_prerequisites(db, target_ids, known_ids)

    def why(node: str) -> list[dict]:
        return [{"needed_for": cards[e["after_id"]], **{k: e[k] for k in ("source", "confidence", "reason",
                                                                          "reviewed_by")}}
                for e in r["edges"] if e["before_id"] == node]

    out["missing"] = [{"card": cards[m], "why": why(m)} for m in r["missing"]]
    out["covered"] = [{"card": cards[k], "why": why(k)} for k in r["known"]]
    out["status"] = "ok" if out["has_graph_data"] else "no_graph_data"
    return out
