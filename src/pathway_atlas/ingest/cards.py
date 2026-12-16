"""Turn raw ESCO and O*NET records into "cards": short, title-first texts for embedding, plus metadata.

Why cards (see docs/lessons/02-chunking/): embedding raw descriptions misses questions phrased with the
title or other names ("cloud platforms" vs "cloud technologies"). Title-first cards with other names and
relationships found the right answer at rank 1 in 8/10 test questions vs 4/10 for raw descriptions.

Rules:
- `text` is what gets embedded and shown to the LLM. Keep it short (well under 300 words).
- Long lists (optional skills, all tools) go in `metadata`, not in `text`.
- Every card carries source_id, url, license and attribution so answers can cite it.
- Sources: ESCO, O*NET (+ allowlist data/cards/onet_extra_tools.yaml), our hand-written cards
  (data/cards/hand_written.yaml, source_id=hand-written, for skills neither source has).
Output: data/processed/cards.jsonl (gitignored: derived from third-party data).
"""

import csv
import json
import re
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from urllib.parse import quote

import yaml

from pathway_atlas.sources.esco import KEEP_ISCO, is_kept

ESCO_LICENSE = "ESCO: reuse permitted for any purpose (Decision 2011/833/EU)"
ESCO_ATTRIBUTION = "This service uses the ESCO classification of the European Commission."
ONET_LICENSE = "CC BY 4.0"
ONET_ATTRIBUTION = ("Includes information from the O*NET 31.0 Database by the U.S. Department of Labor, Employment "
                    "and Training Administration (USDOL/ETA). Used under the CC BY 4.0 license.")
ONET_SLICE = "15-12"  # computer occupations
ONET_EXTRA_TOOLS = Path("data/cards/onet_extra_tools.yaml")  # O*NET tools kept despite no hot/in-demand flag
HAND_WRITTEN_CARDS = Path("data/cards/hand_written.yaml")  # our own cards for skills no source has
HAND_WRITTEN_LICENSE = "MIT (Pathway Atlas own work)"
HAND_WRITTEN_ATTRIBUTION = "Written by the Pathway Atlas project, not taken from an official skills database."


@dataclass
class Card:
    id: str
    kind: str  # occupation | skill | tool
    title: str
    text: str
    source_id: str  # matches an id in data/sources.yaml
    url: str
    license: str
    attribution: str
    metadata: dict = field(default_factory=dict)


def _join(items, n=None) -> str:
    items = list(items)[:n] if n else list(items)
    return ", ".join(items) if items else "-"


def _lines(*pairs) -> str:
    """Build card text from (label, value) pairs, skipping empty values. A None label means 'value only'."""
    out = []
    for label, value in pairs:
        if value and value != "-":
            out.append(value if label is None else f"{label}: {value}")
    return "\n".join(out)


# ---------------------------------------------------------------- ESCO

def _alt(rec) -> list[str]:
    return rec.get("alternativeLabel", {}).get("en") or []


def _sorted_titles(links: list[dict]) -> list[str]:
    """Alphabetical (case-insensitive, then exact as a tie-break) so the order never depends on the API."""
    return sorted((s["title"] for s in links), key=lambda t: (t.casefold(), t))


def _desc(rec) -> str:
    return " ".join(rec.get("description", {}).get("en", {}).get("literal", "").split())


def esco_cards(raw_dir: Path) -> list[Card]:
    root = raw_dir / "esco"
    occs = [json.loads(p.read_text()) for p in sorted((root / "occupations").glob("*.json"))]
    occs = [o for o in occs if is_kept(o)]  # ISCO 352 (broadcasting technicians) is not ICT careers
    skills = {s["uri"]: s for s in (json.loads(p.read_text()) for p in sorted((root / "skills").glob("*.json")))}

    needed_by = defaultdict(lambda: {"essential": [], "optional": []})
    for o in occs:
        for kind, key in (("essential", "hasEssentialSkill"), ("optional", "hasOptionalSkill")):
            for s in o["_links"].get(key, []):
                needed_by[s["uri"]][kind].append(o["title"])

    cards = []
    for o in occs:
        # The ESCO API returns skill links in a different order on every call (Lesson 21), and the card text keeps
        # only the first 15. Sort so the same data always gives the same card.
        ess = _sorted_titles(o["_links"].get("hasEssentialSkill", []))
        opt = _sorted_titles(o["_links"].get("hasOptionalSkill", []))
        text = _lines(("Occupation", o["title"]), ("Also called", _join(_alt(o), 8)),
                      ("ISCO-08 code", o["code"]), (None, _desc(o)), ("Essential skills", _join(ess, 15)))
        cards.append(Card(
            id=f"esco:occupation:{o['uri'].rsplit('/', 1)[1]}", kind="occupation", title=o["title"], text=text,
            source_id="esco", url=o["uri"], license=ESCO_LICENSE, attribution=ESCO_ATTRIBUTION,
            metadata={"isco_code": o["code"], "essential_skills": ess, "optional_skills": opt,
                      "alt_labels": _alt(o)}))

    for uri, s in skills.items():
        stype = (s["_links"].get("hasSkillType") or [{}])[0].get("title", "skill")
        nb = needed_by[uri]
        text = _lines(("Skill", f"{s['title']} ({stype})"), ("Also called", _join(_alt(s), 8)), (None, _desc(s)),
                      ("Essential for", _join(nb["essential"], 8)), ("Optional for", _join(nb["optional"], 8)))
        cards.append(Card(
            id=f"esco:skill:{uri.rsplit('/', 1)[1]}", kind="skill", title=s["title"], text=text,
            source_id="esco", url=uri, license=ESCO_LICENSE, attribution=ESCO_ATTRIBUTION,
            metadata={"skill_type": stype, "essential_for": nb["essential"], "optional_for": nb["optional"],
                      "alt_labels": _alt(s)}))
    return cards


# ---------------------------------------------------------------- O*NET

def _read_tsv(path: Path) -> list[dict]:
    # O*NET files use Windows line endings; newline="" lets csv handle "\r\n" so values don't end in "\r".
    with path.open(newline="", encoding="utf-8") as f:
        return [{k: (v or "").strip() for k, v in row.items()} for row in csv.DictReader(f, delimiter="\t")]


def _slug(text: str) -> str:
    # Spell out symbols first, or "C", "C#" and "C++" all become "c" (caught by the duplicate-id check).
    text = text.lower().replace("+", " plus ").replace("#", " sharp ")
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def onet_cards(raw_dir: Path, extra_path: Path = ONET_EXTRA_TOOLS) -> list[Card]:
    d = raw_dir / "onet" / "db_31_0_text"
    in_slice = lambda row: row["O*NET-SOC Code"].startswith(ONET_SLICE)
    occs = [r for r in _read_tsv(d / "Occupation Data.txt") if in_slice(r)]
    tasks, titles, zones = defaultdict(list), defaultdict(list), {}
    for r in _read_tsv(d / "Task Statements.txt"):
        if in_slice(r) and r["Task Type"] == "Core":
            tasks[r["O*NET-SOC Code"]].append(r["Task"])
    for r in _read_tsv(d / "Sample of Reported Titles.txt"):
        if in_slice(r):
            titles[r["O*NET-SOC Code"]].append(r["Reported Job Title"])
    for r in _read_tsv(d / "Job Zones.txt"):
        if in_slice(r):
            zones[r["O*NET-SOC Code"]] = int(r["Job Zone"])

    tools = defaultdict(list)  # soc -> rows
    for r in _read_tsv(d / "Software Skills.txt"):
        if in_slice(r):
            tools[r["O*NET-SOC Code"]].append(r)
    title_of = {o["O*NET-SOC Code"]: o["Title"] for o in occs}

    cards = []
    for o in occs:
        soc = o["O*NET-SOC Code"]
        hot = sorted({t["Workplace Example"] for t in tools[soc] if t["Hot Technology"] == "Y"})
        demand = sorted({t["Workplace Example"] for t in tools[soc] if t["In Demand"] == "Y"})
        text = _lines(("Occupation", f"{o['Title']} (US, O*NET-SOC {soc})"),
                      ("Also reported as", _join(titles[soc], 8)), (None, o["Description"]),
                      ("Core tasks", " ".join(tasks[soc][:5])),
                      ("In-demand tools", _join(demand, 20)))
        cards.append(Card(
            id=f"onet:occupation:{soc}", kind="occupation", title=o["Title"], text=text, source_id="onet",
            url=f"https://www.onetonline.org/link/summary/{soc}", license=ONET_LICENSE, attribution=ONET_ATTRIBUTION,
            metadata={"soc_code": soc, "job_zone": zones.get(soc), "hot_technology": hot, "in_demand": demand,
                      "reported_titles": titles[soc]}))

    extra = {t["name"] for t in yaml.safe_load(extra_path.read_text())["tools"]} if extra_path.exists() else set()
    all_tools = {r["Workplace Example"] for rows in tools.values() for r in rows}
    if extra - all_tools:  # a typo would silently drop the tool, so stop instead
        raise ValueError(f"{extra_path}: not in O*NET {ONET_SLICE}* Software Skills: {sorted(extra - all_tools)}")
    by_tool = defaultdict(list)
    for soc, rows in tools.items():
        for r in rows:
            if r["Hot Technology"] == "Y" or r["In Demand"] == "Y" or r["Workplace Example"] in extra:
                by_tool[r["Workplace Example"]].append(r)
    for tool, rows in sorted(by_tool.items()):
        category = rows[0]["Element Name"]
        demand = sorted({title_of[r["O*NET-SOC Code"]] for r in rows if r["In Demand"] == "Y"})
        hot = sorted({title_of[r["O*NET-SOC Code"]] for r in rows if r["Hot Technology"] == "Y"})
        listed = sorted({title_of[r["O*NET-SOC Code"]] for r in rows})
        text = _lines(("Tool", f"{tool} ({category})"), ("In demand for (US job postings)", _join(demand, 10)),
                      ("Hot technology for", _join(hot, 10)),
                      # only for allowlisted tools, so the text of every flagged tool card stays unchanged
                      ("Listed (not flagged in demand) for", _join(listed, 10) if not (demand or hot) else None))
        cards.append(Card(
            id=f"onet:tool:{_slug(tool)}", kind="tool", title=tool, text=text, source_id="onet",
            # per-tool O*NET OnLine page (lists the occupations using it; hot tools redirect to the Hot Technologies
            # page). Keyed by the tool name: O*NET gives no tool id. Unknown name -> 404 (checked for all cards).
            url=f"https://www.onetonline.org/search/tech/example?e={quote(tool)}",
            license=ONET_LICENSE, attribution=ONET_ATTRIBUTION,
            metadata={"category": category, "in_demand_for": demand, "hot_for": hot, "listed_for": listed}))
    return cards


# ---------------------------------------------------------------- hand-written

def hand_written_cards(path: Path = HAND_WRITTEN_CARDS) -> list[Card]:
    """Our own cards (data/cards/hand_written.yaml) for skills no source has. Labeled hand-written everywhere."""
    if not path.exists():
        return []
    doc = yaml.safe_load(path.read_text())
    cards = []
    for c in doc["cards"]:
        if not c["id"].startswith("hand-written:") or c["kind"] not in ("skill", "tool") or not c["url"]:
            raise ValueError(f"{path}: id must start with hand-written:, kind skill|tool, url required: {c['id']}")
        text = _lines((c["kind"].capitalize(), f"{c['title']} (hand-written card)"),
                      ("Also called", _join(c.get("alt_labels", []))), (None, c["text"].strip()))
        cards.append(Card(
            id=c["id"], kind=c["kind"], title=c["title"], text=text, source_id="hand-written", url=c["url"],
            license=HAND_WRITTEN_LICENSE, attribution=HAND_WRITTEN_ATTRIBUTION,
            metadata={"alt_labels": c.get("alt_labels", []), "reviewed_by": c.get("reviewed_by", doc["reviewed_by"]),
                      "accessed": str(doc["accessed"])}))
    return cards


# ---------------------------------------------------------------- build

def build(raw_dir: Path, out_path: Path) -> dict:
    cards = esco_cards(raw_dir) + onet_cards(raw_dir) + hand_written_cards()
    ids = [c.id for c in cards]
    assert len(ids) == len(set(ids)), "duplicate card ids"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        for c in cards:
            f.write(json.dumps(asdict(c), ensure_ascii=False) + "\n")
    counts = defaultdict(int)
    for c in cards:
        counts[f"{c.source_id}:{c.kind}"] += 1
    words = [len(c.text.split()) for c in cards]
    return {"path": str(out_path), "cards": len(cards), **dict(counts), "max_words": max(words),
            "avg_words": round(sum(words) / len(words)), "esco_isco_kept": ",".join(KEEP_ISCO)}
