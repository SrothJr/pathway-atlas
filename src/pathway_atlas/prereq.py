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

from pathway_atlas.graph import (
    connect,
    missing_prerequisites,
    order_plan,
    stepping_stones_into,
)
from pathway_atlas.prep import link_occupation, link_skill

CARDS = Path("data/processed/cards.jsonl")
CONFIDENT = ("exact", "contains")


@lru_cache(maxsize=1)
def cards_by_id(path: Path = CARDS) -> dict[str, dict]:
    return {c["id"]: c for c in map(json.loads, path.read_text().splitlines())}


def _ids(link: dict) -> set[str]:
    return {c["id"] for c in [link["card"], *link["twins"]] if c}


def link_known(known_skills: list[str] | None) -> tuple[list[dict], set[str]]:
    """Link each known skill; return the links (shown to the client) and the ids that count as known."""
    known = []
    for s in known_skills or []:
        k = link_skill(s)
        known.append({"input": s, "card": k["card"], "twins": k["twins"], "confidence": k["confidence"]})
    return known, set().union(set(), *(_ids(k) for k in known if k["confidence"] in CONFIDENT))


def check_prerequisites(target: str, known_skills: list[str] | None = None) -> dict:
    cards = cards_by_id()
    t = link_skill(target)
    known, known_ids = link_known(known_skills)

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


def _has_edges_into(db, ids: set[str]) -> bool:
    return any(db.execute("SELECT 1 FROM edges WHERE type = 'prerequisite' AND after_id = ? LIMIT 1",
                          (i,)).fetchone() for i in ids)


def learning_path(target_skills: list[str], known_skills: list[str] | None = None,
                  occupation: str | None = None) -> dict:
    """One ordered plan for several target skills (e.g. the gaps for a job) (Lesson 18).

    All targets are walked backwards together, so a shared prerequisite (HTML for Django and React) appears once.
    Twins collapse into one node: each target is represented by the id its graph edges use (else its own card id),
    so "Python" (ESCO) and Python (O*NET, in Django's edges) are one step.
    """
    cards = cards_by_id()
    known, known_ids = link_known(known_skills)
    targets, alias, skipped = [], {}, []
    with closing(connect()) as db:
        for text in target_skills:
            t = link_skill(text)
            if t["card"] is None or t["confidence"] not in CONFIDENT:
                skipped.append({"input": text, "reason": "not confidently linked", "card": t["card"],
                                "alternatives": t["alternatives"]})
                continue
            ids = _ids(t)
            if ids & known_ids:
                skipped.append({"input": text, "reason": "already known", "card": t["card"], "alternatives": []})
                continue
            in_graph = sorted(i for i in ids if db.execute(
                "SELECT 1 FROM edges WHERE type = 'prerequisite' AND (after_id = ? OR before_id = ?) LIMIT 1",
                (i, i)).fetchone())
            node = in_graph[0] if in_graph else t["card"]["id"]
            if node in alias.values():
                skipped.append({"input": text, "reason": "same skill as an earlier target", "card": t["card"],
                                "alternatives": []})
                continue
            alias.update({i: node for i in ids})
            targets.append({"input": text, "node": node, "confidence": t["confidence"],
                            "has_graph_data": _has_edges_into(db, ids)})

        target_nodes = {t["node"] for t in targets}
        r = missing_prerequisites(db, set(alias), known_ids)
        edges = [{**e, "before_id": alias.get(e["before_id"], e["before_id"]),
                  "after_id": alias.get(e["after_id"], e["after_id"])} for e in r["edges"]]
        nodes = target_nodes | {alias.get(m, m) for m in r["missing"]}
        order = order_plan(nodes, edges, target_nodes)

        stones, occ_card = [], None
        if occupation:
            occ_card = link_occupation(occupation)["onet"]
            if occ_card:
                stones = [{"card": cards[s["before_id"]], "confidence": s["confidence"], "reason": s["reason"]}
                          for s in stepping_stones_into(db, occ_card["id"])]

    by_node = {t["node"]: t for t in targets}
    steps = []
    for n in order:
        card = cards[n]
        steps.append({
            "card": card,
            "requested": n in by_node,
            "input": by_node[n]["input"] if n in by_node else None,
            "has_graph_data": by_node[n]["has_graph_data"] if n in by_node else True,
            "needed_for": [{"needed_for": cards[e["after_id"]], **{k: e[k] for k in (
                "source", "confidence", "reason", "reviewed_by")}} for e in edges
                if e["before_id"] == n and e["after_id"] in nodes],
        })
    covered = [{"card": cards[k], "needed_for": sorted({cards[alias.get(e["after_id"], e["after_id"])]["title"]
                                                        for e in r["edges"] if e["before_id"] == k})}
               for k in r["known"]]
    return {"known_skills": known, "steps": steps, "covered": covered, "skipped": skipped,
            "occupation": occ_card, "job_zone": (occ_card or {}).get("metadata", {}).get("job_zone"),
            "stepping_stones": stones}
