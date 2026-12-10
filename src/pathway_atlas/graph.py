"""Prerequisite graph: build an SQLite edge table from three sources, reject bad edges and cycles.

Edge = "learn `before_id` first, then `after_id`" (both are card ids from cards.jsonl). Types:
- prerequisite: skill/tool -> skill/tool. Sources:
  - hand-written: data/graph/prerequisites.yaml (our own work, committed)
  - esco: ESCO "skill A needs skill B" edges that survived review, data/graph/esco_needs_review.yaml
- stepping_stone: occupation -> occupation. Source onet: O*NET "related occupations" where the second job has a
  higher Job Zone (needs more preparation). A career-ladder hint, not a skill order.
Never stored: ESCO broader/optional relations or plain "related" pairs (wrong edge type, see Lesson 15).

Output: data/processed/graph.sqlite (gitignored: derived from third-party data). Lesson 16 explains the schema.
"""

import csv
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

import yaml

HAND_WRITTEN = Path("data/graph/prerequisites.yaml")
ESCO_REVIEW = Path("data/graph/esco_needs_review.yaml")
GRAPH_DB = Path("data/processed/graph.sqlite")
ONET_RELATED = "onet/db_31_0_text/Related Occupations.txt"
# Relatedness tiers in O*NET: Primary-Short (closest), Primary-Long, Supplemental.
TIER_CONFIDENCE = {"Primary-Short": "medium", "Primary-Long": "medium", "Supplemental": "low"}

SCHEMA = """
CREATE TABLE edges (
    before_id   TEXT NOT NULL,   -- learn / do this first ...
    after_id    TEXT NOT NULL,   -- ... then this
    type        TEXT NOT NULL CHECK (type IN ('prerequisite', 'stepping_stone')),
    source      TEXT NOT NULL CHECK (source IN ('hand-written', 'esco', 'onet')),
    confidence  TEXT NOT NULL CHECK (confidence IN ('high', 'medium', 'low')),
    reason      TEXT NOT NULL,
    reviewed_by TEXT NOT NULL,   -- claude-draft | owner | rule (computed by a fixed rule, see reason)
    PRIMARY KEY (before_id, after_id, type),
    CHECK (before_id <> after_id)
);
CREATE INDEX edges_after ON edges (after_id);
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


class GraphError(ValueError):
    """The edge files contain something that must not be loaded (unknown id, cycle, wrong field)."""


def _hand_written(path: Path) -> list[tuple]:
    doc = yaml.safe_load(path.read_text())
    out = []
    for e in doc["edges"]:
        if e.get("confidence") not in ("high", "medium"):
            raise GraphError(f"{path}: confidence must be high or medium: {e}")
        if not e.get("reason"):
            raise GraphError(f"{path}: every edge needs a reason: {e}")
        out.append((e["before"], e["after"], "prerequisite", "hand-written", e["confidence"], e["reason"],
                    e.get("reviewed_by", doc["reviewed_by"])))  # an edge may override the file value
    return out


def _esco_reviewed(path: Path) -> list[tuple]:
    doc = yaml.safe_load(path.read_text())
    out = []
    for e in doc["edges"]:
        if e["decision"] not in ("keep", "drop"):
            raise GraphError(f"{path}: decision must be keep or drop: {e}")
        if e["decision"] == "keep":
            if e["kind"] != "learn_first":
                raise GraphError(f"{path}: only learn_first edges can be kept: {e}")
            out.append((e["before"], e["after"], "prerequisite", "esco", "medium",
                        f"ESCO lists it as essential for the skill; review: {e['note']}", doc["reviewed_by"]))
    return out


def _onet_stepping_stones(raw_dir: Path, cards: dict) -> list[tuple]:
    zone = {c["metadata"]["soc_code"]: c["metadata"].get("job_zone")
            for c in cards.values() if c["id"].startswith("onet:occupation:")}
    out = []
    with open(raw_dir / ONET_RELATED, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            a, b, tier = r["O*NET-SOC Code"], r["Related O*NET-SOC Code"], r["Relatedness Tier"]
            if a in zone and b in zone and zone[a] and zone[b] and zone[a] < zone[b]:
                out.append((f"onet:occupation:{a}", f"onet:occupation:{b}", "stepping_stone", "onet",
                            TIER_CONFIDENCE[tier],
                            f"O*NET lists the jobs as related ({tier}); Job Zone {zone[a]} -> {zone[b]}", "rule"))
    return out


def find_cycle(edges: list[tuple]) -> list[str] | None:
    """Return one cycle (list of ids) among the edges, or None. Each edge is (before_id, after_id, ...)."""
    deps: dict[str, set[str]] = {}
    for before, after, *_ in edges:
        deps.setdefault(after, set()).add(before)
    try:
        TopologicalSorter(deps).prepare()
    except CycleError as e:
        return e.args[1]
    return None


def build(cards_path: Path, raw_dir: Path, out: Path = GRAPH_DB,
          hand_written: Path = HAND_WRITTEN, esco_review: Path = ESCO_REVIEW) -> dict:
    cards = {c["id"]: c for c in map(json.loads, cards_path.read_text().splitlines())}
    prereq = _hand_written(hand_written) + _esco_reviewed(esco_review)
    stones = _onet_stepping_stones(raw_dir, cards)

    for e in prereq + stones:
        for card_id in e[:2]:
            if card_id not in cards:
                raise GraphError(f"unknown card id {card_id!r} in a {e[3]} edge (rebuild cards or fix the file)")
    for e in prereq:
        if cards[e[0]]["kind"] == "occupation" or cards[e[1]]["kind"] == "occupation":
            raise GraphError(f"prerequisite edges join skills/tools, not occupations: {e[:2]}")
    if cycle := find_cycle(prereq):
        raise GraphError("cycle in prerequisite edges: " + " -> ".join(cards[i]["title"] for i in cycle))

    tmp = out.with_suffix(".tmp")
    tmp.unlink(missing_ok=True)
    db = sqlite3.connect(tmp)
    try:
        db.executescript(SCHEMA)
        try:
            db.executemany("INSERT INTO edges VALUES (?, ?, ?, ?, ?, ?, ?)", prereq + stones)
        except sqlite3.IntegrityError as e:
            raise GraphError(f"bad or duplicate edge: {e}") from e
        db.executemany("INSERT INTO meta VALUES (?, ?)", [
            ("built_at", datetime.now(timezone.utc).isoformat(timespec="seconds")),
            ("cards", str(cards_path))])
        db.commit()
    except BaseException:
        db.close()
        tmp.unlink(missing_ok=True)  # never leave a half-built file behind
        raise
    db.close()
    tmp.replace(out)  # atomic: a half-built graph is never visible
    counts = {}
    for e in prereq + stones:
        key = f"{e[2]} / {e[3]}"
        counts[key] = counts.get(key, 0) + 1
    return {"path": str(out), **counts}


def connect(path: Path = GRAPH_DB) -> sqlite3.Connection:
    """Open the graph read-only. Build it first with `uv run pathway-atlas build-graph`."""
    if not path.exists():
        raise FileNotFoundError(f"{path} not found; run `uv run pathway-atlas build-graph`")
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    return db


def show(cards_path: Path, source: str | None = None, contains: str | None = None) -> list[str]:
    """Readable lines for review: `before  ->  after  [type/source/confidence] reason`."""
    titles = {c["id"]: c["title"] for c in map(json.loads, cards_path.read_text().splitlines())}
    sql, params = "SELECT * FROM edges", []
    if source:
        sql += " WHERE source = ?"
        params.append(source)
    lines = []
    with closing(connect()) as db:
        for r in db.execute(sql + " ORDER BY type, source, after_id, before_id", params):
            line = (f"{titles[r['before_id']]}  ->  {titles[r['after_id']]}   "
                    f"[{r['type']}/{r['source']}/{r['confidence']}, {r['reviewed_by']}] {r['reason']}")
            if not contains or contains.lower() in line.lower():
                lines.append(line)
    return lines


def missing_prerequisites(db: sqlite3.Connection, target_ids: set[str], known_ids: set[str]) -> dict:
    """Walk prerequisite edges backwards from the target (all its twin ids).

    A known node is not expanded: if you know Python, its own prerequisites (programming basics) are assumed known.
    Returns {"missing": [ids in learning order, prerequisites first], "known": [known prerequisite ids],
    "edges": [rows used, as dicts]}. The target itself is not in "missing".
    """
    seen, stack = set(target_ids), list(target_ids)
    edges, known_hit = [], set()
    while stack:
        node = stack.pop()
        rows = db.execute("SELECT * FROM edges WHERE after_id = ? AND type = 'prerequisite' ORDER BY before_id",
                          (node,)).fetchall()
        for r in rows:
            edges.append(dict(r))
            before = r["before_id"]
            if before in known_ids:
                known_hit.add(before)
            elif before not in seen:
                seen.add(before)
                stack.append(before)
    missing = seen - target_ids
    deps = {m: set() for m in sorted(missing)}
    for e in edges:
        if e["after_id"] in deps and e["before_id"] in missing:
            deps[e["after_id"]].add(e["before_id"])
    return {"missing": list(TopologicalSorter(deps).static_order()), "known": sorted(known_hit), "edges": edges}


def order_plan(nodes: set[str], edges: list[dict], targets: set[str]) -> list[str]:
    """One learning order for `nodes` (topological: prerequisites first). Edges must already use node ids.
    Ties: skills that more plan items need come first, requested targets after plain prerequisites, then by id."""
    deps = {n: set() for n in nodes}
    for e in edges:
        if e["after_id"] in nodes and e["before_id"] in nodes:
            deps[e["after_id"]].add(e["before_id"])
    used_by = {n: sum(n in d for d in deps.values()) for n in nodes}
    ts, order = TopologicalSorter(deps), []
    ts.prepare()
    while ts.is_active():
        ready = sorted(ts.get_ready(), key=lambda n: (n in targets, -used_by[n], n))
        order += ready
        ts.done(*ready)
    return order


def stepping_stones_into(db: sqlite3.Connection, occupation_id: str) -> list[dict]:
    """Jobs O*NET lists as related to this one that need less preparation (lower Job Zone)."""
    rows = db.execute("SELECT * FROM edges WHERE type = 'stepping_stone' AND after_id = ? "
                      "ORDER BY CASE confidence WHEN 'high' THEN 0 WHEN 'medium' THEN 1 ELSE 2 END, before_id", (occupation_id,))
    return [dict(r) for r in rows]
