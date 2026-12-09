"""Prep material for one skill (Lesson 12): cited cards, importance for a job, related skills, practice sources.

No LLM. The client's model turns this into practice questions (labeled AI-generated, Phase 5).

Entity linking: free text ("postgres") -> best skill/tool card, plus its *twins* (the same thing in the other
source: ESCO skill "PostgreSQL" <-> O*NET tool "PostgreSQL"). Twins matter because each source holds different
evidence: ESCO says which ESCO occupations list a skill as essential/optional; O*NET says for which O*NET
occupations a tool is a "hot technology" or "in demand". So the job is linked twice too: best ESCO and best O*NET
occupation. Importance is NOT proficiency level; levels need O*NET level data (later).

Practice sources come from data/prep_sources.yaml (curated, link-only, from docs/research/prep-sources-survey.md).
"""

import re
from pathlib import Path

import yaml

from pathway_atlas.store import search

PREP_SOURCES = Path("data/prep_sources.yaml")
ALLOWED_VERDICTS = {"GREEN"}  # only sources the license survey cleared


def base_title(title: str) -> str:
    """'Python (computer programming)' -> 'python': used to find the same skill in the other source."""
    return re.sub(r"\s*\(.*?\)", "", title).strip().lower()


def link_skill(text: str, candidates: int = 6) -> dict:
    hits = search(text, limit=candidates, kinds=["skill", "tool"])
    if not hits:
        return {"card": None, "twins": [], "alternatives": []}
    top = hits[0]
    twins = [h for h in hits[1:] if base_title(h["title"]) == base_title(top["title"])
             and h["source_id"] != top["source_id"]]
    twin_ids = {t["id"] for t in twins}
    return {"card": top, "twins": twins, "alternatives": [h for h in hits[1:] if h["id"] not in twin_ids]}


def link_occupation(text: str) -> dict:
    """Best occupation per source: {"esco": card | None, "onet": card | None}."""
    best = {"esco": None, "onet": None}
    for h in search(text, limit=10, kinds=["occupation"]):
        if best.get(h["source_id"], 0) is None:
            best[h["source_id"]] = h
    return best


def evidence(cards: list[dict], occ: dict | None) -> tuple[dict, list[dict]]:
    """Per-source importance for the job ({"esco": ..., "onet": ...}) and the statements behind it, with citations.
    Sources are kept apart on purpose: ESCO "optional" and O*NET "in demand" are different kinds of evidence."""
    importance, facts = {}, []
    for c in cards:
        m, src = c["metadata"], c["source_id"]
        cite = {"card_id": c["id"], "source_id": src, "url": c["url"]}
        job = occ and occ.get(src) and occ[src]["title"]
        if src == "esco":
            level = ("essential" if job in m["essential_for"] else "optional" if job in m["optional_for"] else None) \
                if job else None
            if level:
                facts.append({**cite, "statement": f"ESCO lists '{c['title']}' as an {level} skill for {job}."})
            elif m["essential_for"] or m["optional_for"]:
                facts.append({**cite, "statement": f"ESCO lists '{c['title']}' as essential for "
                              f"{len(m['essential_for'])} and optional for {len(m['optional_for'])} occupations in our map."})
        else:
            flags = [f for f, lst in (("in demand", m["in_demand_for"]), ("hot technology", m["hot_for"]))
                     if job and job in lst]
            level = " + ".join(flags) or None
            if level:
                facts.append({**cite, "statement": f"O*NET lists '{c['title']}' as {level} for {job} "
                              "(based on US job postings)."})
            elif m["hot_for"] or m["in_demand_for"]:
                facts.append({**cite, "statement": f"O*NET lists '{c['title']}' as a hot technology for "
                              f"{len(m['hot_for'])} and in demand for {len(m['in_demand_for'])} occupations in our map."})
        if occ is not None:
            importance[src] = level or (f"not listed for {job}" if job else "no matching occupation in this source")
    return importance, facts


def load_prep_sources(path: Path = PREP_SOURCES) -> list[dict]:
    if not path.exists():
        return []
    return [s for s in (yaml.safe_load(path.read_text()) or {}).get("sources", [])
            if s.get("verdict") in ALLOWED_VERDICTS]


def match_sources(cards: list[dict], sources: list[dict]) -> list[dict]:
    """A source applies if one of its skill terms appears as a whole word in a card title or alternative label."""
    names = " | ".join(c["title"] for c in cards) + " | " + " | ".join(
        a for c in cards for a in c["metadata"].get("alt_labels", []))
    return [s for s in sources
            if any(re.search(rf"(?<!\w){re.escape(t)}(?!\w)", names, re.I) for t in s.get("skills", []))]


def prep_material(skill: str, occupation: str | None = None, related: int = 5) -> dict:
    linked = link_skill(skill)
    card = linked["card"]
    if card is None:
        return {"skill": None, "twins": [], "alternatives": [], "occupation": None, "importance": {},
                "evidence": [], "related": [], "practice_sources": []}
    cards = [card] + linked["twins"]
    occ = link_occupation(occupation) if occupation else None
    importance, facts = evidence(cards, occ)
    skip = {c["id"] for c in cards}
    near = [h for h in search(card["title"], limit=related + len(skip), kinds=["skill", "tool"]) if h["id"] not in skip]
    return {"skill": card, "twins": linked["twins"], "alternatives": linked["alternatives"], "occupation": occ,
            "importance": importance, "evidence": facts, "related": near[:related],
            "practice_sources": match_sources(cards, load_prep_sources())}
