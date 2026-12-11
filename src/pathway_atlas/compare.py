"""Compare target occupations, optionally against the user's known skills (Lesson 13). No LLM.

Per occupation (linked in each source, like get_prep_material):
- ESCO essential skills: broad competences ("design database scheme"). A CV rarely names them, so they are a
  checklist for the client's model to judge, plus an exact "known" flag when a CV skill links to the same card.
- O*NET in-demand tools (from US job postings): concrete tools ("PostgreSQL"), which CV skills match well.
- O*NET Job Zone: how much preparation the job needs (education/experience), 1-5.

"Known" = exact match only: a known skill is linked to a card (plus its twin), and a requirement counts as known
if it has the same title in the same source. Uncertain links never count. No similarity threshold: that would
need its own evaluation.
"""

from pathway_atlas.prep import link_occupation, link_skill

# O*NET Job Zone Reference (O*NET 31.0, CC BY 4.0): name and education line per zone.
JOB_ZONES = {
    2: ("Job Zone 1-2: Very Little to Some Preparation Needed",
        "Usually requires a high school diploma or GED, though some occupations may not."),
    3: ("Job Zone Three: Medium Preparation Needed",
        ("Most occupations in this zone require training in vocational schools, related on-the-job experience, "
         "or an associate's degree.")),
    4: ("Job Zone Four: Considerable Preparation Needed",
        "Most of these occupations require a four-year bachelor's degree, but some do not."),
    5: ("Job Zone Five: Extensive Preparation Needed",
        ("Most of these occupations require graduate school. For example, they may require a master's degree, "
         "and some require a Ph.D., M.D., or J.D. (law degree).")),
}
JOB_ZONES[1] = JOB_ZONES[2]  # O*NET 31.0 describes zones 1 and 2 together


def link_known(skills: list[str]) -> list[dict]:
    """Each known skill -> the card it links to and its twins (shown back, so linking mistakes are visible)."""
    out = []
    for s in skills:
        l = link_skill(s)
        out.append({"input": s, "card": l["card"], "twins": l["twins"], "confidence": l["confidence"]})
    return out


def _known_titles(known: list[dict]) -> set[tuple[str, str]]:
    """Only confident links count: an uncertain link ("Laravel" -> GraphQL) must never mark a requirement known."""
    return {(c["source_id"], c["title"].lower()) for k in known if k["confidence"] in ("exact", "contains")
            for c in [k["card"], *k["twins"]] if c}


def describe(occ_text: str, known_titles: set | None) -> dict:
    occ = link_occupation(occ_text)
    e, o = occ["esco"], occ["onet"]

    def flag(source: str, titles: list[str]) -> list[dict]:
        return [{"title": t, "known": known_titles is not None and (source, t.lower()) in known_titles}
                for t in titles]

    zone = o and o["metadata"].get("job_zone")
    return {
        "input": occ_text,
        "esco": e,
        "onet": o,
        "job_zone": {"zone": zone, "name": JOB_ZONES[zone][0], "education": JOB_ZONES[zone][1]} if zone else None,
        "essential_skills": flag("esco", e["metadata"]["essential_skills"]) if e else [],
        "optional_skill_count": len(e["metadata"]["optional_skills"]) if e else 0,
        "in_demand_tools": flag("onet", o["metadata"]["in_demand"]) if o else [],
    }


def compare_occupations(occupations: list[str], known_skills: list[str] | None = None) -> dict:
    known = link_known(known_skills) if known_skills else None
    titles = _known_titles(known) if known is not None else None
    occs = [describe(t, titles) for t in occupations]

    def shared(key: str, source: str) -> list[str]:
        sets = [[r["title"] for r in d[key]] for d in occs if d[source]]
        if len(sets) < 2:
            return []
        common = set.intersection(*map(set, sets))
        return [t for t in sets[0] if t in common]  # keep the first occupation's order

    return {"known_skills": known, "occupations": occs,
            "shared_essential_skills": shared("essential_skills", "esco"),
            "shared_in_demand_tools": shared("in_demand_tools", "onet")}
