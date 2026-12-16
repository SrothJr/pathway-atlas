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
ALLOWED_VERDICTS = {"GREEN", "YELLOW"}  # cleared by the license surveys; RED never leaves this module
USE = {"GREEN": "open license: link, short quotes allowed with attribution",
       "YELLOW": "link only: do not quote or reproduce its content"}


GENERIC_SUFFIX = re.compile(r"\s+(?:software|CI)$", re.IGNORECASE)
VENDORS = re.compile(r"^(?:microsoft|oracle|google|apple|ibm|amazon|adobe|atlassian|apache) ", re.IGNORECASE)


def base_title(title: str) -> str:
    """'Python (computer programming)' -> 'python', 'Oracle Java' -> 'java': to find the same skill in the
    other source (O*NET often prefixes the vendor: Oracle Java, Microsoft SQL Server, Apple iOS). A trailing
    "software" or "CI" goes too ("Ansible software", "Jenkins CI"): over all 970 cards that adds exactly these two
    twin pairs (Session 22)."""
    return GENERIC_SUFFIX.sub("", VENDORS.sub("", re.sub(r"\s*\(.*?\)", "", title).strip())).lower()


def is_twin(a: dict, b: dict) -> bool:
    """Same thing in two sources: equal base titles, or an acronym and its spelled-out O*NET form
    ("CSS" ~ "Cascading style sheets CSS"). The acronym must be all caps, so "Linux" never pairs with "Kali Linux"."""
    if a["source_id"] == b["source_id"]:
        return False
    ta, tb = base_title(a["title"]), base_title(b["title"])
    if ta == tb:
        return True
    short, long_ = sorted((a["title"].strip(), b["title"].strip()), key=len)
    return short.isupper() and len(short) <= 6 and len(long_.split()) >= 3 and long_.endswith(" " + short)


def _words(text: str) -> set[str]:
    return set(re.findall(r"[\w#+.]+", text.lower()))


def _names(card: dict) -> list[str]:
    return [card["title"], base_title(card["title"]), *card["metadata"].get("alt_labels", [])]


def link_confidence(text: str, card: dict) -> str:
    """exact: the text is the card's title, base title, alternative label or acronym ("SQL" ~ "Structured query
    language SQL"). contains: every word of the text is in the card's names ("Excel" ~ "Microsoft Excel").
    uncertain: neither; search found something near, which may be a different skill ("Laravel" -> GraphQL)."""
    t = text.strip().lower()
    if any(t == n.lower() for n in _names(card)) or (
            len(t) <= 6 and t.isalnum() and card["title"].endswith(" " + t.upper())):
        return "exact"
    if _words(text) <= set().union(*(_words(n) for n in _names(card))):
        return "contains"
    return "uncertain"


def link_skill(text: str, candidates: int = 6) -> dict:
    """Best card for a skill name: confidence first (exact > contains > uncertain), search rank breaks ties."""
    hits = search(text, limit=candidates, kinds=["skill", "tool"])
    if not hits:
        return {"card": None, "twins": [], "alternatives": [], "confidence": None}
    conf = [link_confidence(text, h) for h in hits]
    i = next(conf.index(c) for c in ("exact", "contains", "uncertain") if c in conf)  # best confidence, then rank
    top = hits[i]
    twins = [h for h in hits if h is not top and is_twin(top, h)]
    twin_ids = {t["id"] for t in twins}
    return {"card": top, "twins": twins, "confidence": conf[i],
            "alternatives": [h for h in hits if h is not top and h["id"] not in twin_ids]}


def _occupations(n: int) -> str:
    return f"{n} occupation{'s' if n != 1 else ''}"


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
        if src == "hand-written":  # our own description, not evidence of importance: no fact, no importance
            continue
        if src == "esco":
            level = ("essential" if job in m["essential_for"] else "optional" if job in m["optional_for"] else None) \
                if job else None
            if level:
                facts.append({**cite, "statement": f"ESCO lists '{c['title']}' as an {level} skill for {job}."})
            elif m["essential_for"] or m["optional_for"]:
                counts = " and ".join(f"{kind} for {n} occupation{'s' if n > 1 else ''}"  # zero counts left out
                                      for kind, n in (("essential", len(m["essential_for"])),
                                                      ("optional", len(m["optional_for"]))) if n)
                facts.append({**cite, "statement": f"ESCO lists '{c['title']}' as {counts} in our map."})
        else:
            flags = [f for f, lst in (("in demand", m["in_demand_for"]), ("hot technology", m["hot_for"]))
                     if job and job in lst]
            level = " + ".join(flags) or ("listed (not flagged in demand)" if job and job in m.get("listed_for", [])
                                          else None)
            if level:
                facts.append({**cite, "statement": f"O*NET lists '{c['title']}' as {level} for {job} "
                              "(based on US job postings)."})
            elif m["hot_for"] or m["in_demand_for"]:
                parts = [f"{what} for {_occupations(len(m[key]))}" for what, key in
                         (("a hot technology", "hot_for"), ("in demand", "in_demand_for")) if m[key]]
                facts.append({**cite, "statement": f"O*NET lists '{c['title']}' as " + " and ".join(parts)
                              + " in our map."})
            elif m.get("listed_for"):
                facts.append({**cite, "statement": f"O*NET lists '{c['title']}' for {_occupations(len(m['listed_for']))} "
                              "in our map, without an in-demand or hot-technology flag."})
        if occ is not None:
            importance[src] = level or (f"not listed for {job}" if job else "no matching occupation in this source")
    return importance, facts


def load_prep_sources(path: Path = PREP_SOURCES) -> list[dict]:
    if not path.exists():
        return []
    return [{**s, "use": USE[s["verdict"]]} for s in (yaml.safe_load(path.read_text()) or {}).get("sources", [])
            if s.get("verdict") in ALLOWED_VERDICTS]


def match_sources(cards: list[dict], sources: list[dict]) -> list[dict]:
    """A source applies if it lists one of the cards in `card_ids` (exact; official docs for one tool), or if one
    of its skill terms appears as a whole word in a card title or alternative label. card_ids exists because a
    term like "c" also matches "C#" and "C++" ('#' and '+' are not word characters)."""
    ids = {c["id"] for c in cards}
    names = " | ".join(c["title"] for c in cards) + " | " + " | ".join(
        a for c in cards for a in c["metadata"].get("alt_labels", []))
    return [s for s in sources
            if ids & set(s.get("card_ids", []))
            or any(re.search(rf"(?<!\w){re.escape(t)}(?!\w)", names, re.IGNORECASE) for t in s.get("skills", []))]


def prep_material(skill: str, occupation: str | None = None, related: int = 5) -> dict:
    linked = link_skill(skill)
    card = linked["card"]
    if card is None:
        return {"skill": None, "twins": [], "alternatives": [], "link_confidence": None, "occupation": None,
                "importance": {},
                "evidence": [], "related": [], "practice_sources": []}
    cards = [card] + linked["twins"]
    occ = link_occupation(occupation) if occupation else None
    importance, facts = evidence(cards, occ)
    skip = {c["id"] for c in cards}
    near = [h for h in search(card["title"], limit=related + len(skip), kinds=["skill", "tool"]) if h["id"] not in skip]
    return {"skill": card, "twins": linked["twins"], "alternatives": linked["alternatives"],
            "link_confidence": linked["confidence"], "occupation": occ,
            "importance": importance, "evidence": facts, "related": near[:related],
            "practice_sources": match_sources(cards, load_prep_sources())}
