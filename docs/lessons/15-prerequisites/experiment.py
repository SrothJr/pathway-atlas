"""Lesson 15 throwaway experiment: which prerequisite-like edges exist in our open data?

Run from the repo root:  uv run python docs/lessons/15-prerequisites/experiment.py
Reads only gitignored raw data (data/raw/esco, data/raw/onet). Writes nothing.
"""

import csv
import json
import random
from collections import Counter
from pathlib import Path

ESCO = Path("data/raw/esco/skills")
ONET = Path("data/raw/onet/db_31_0_text")


def esco_edges():
    skills = {p.stem: json.loads(p.read_text()) for p in ESCO.glob("*.json")}
    kinds = {"hasEssentialSkill": [], "hasOptionalSkill": [], "broaderSkill": []}
    for s in skills.values():
        name = s["preferredLabel"]["en"]
        for kind, edges in kinds.items():
            for link in s["_links"].get(kind, []):
                target = link["uri"].rsplit("/", 1)[-1]
                edges.append((name, link["title"], target in skills))
    print(f"ESCO slice: {len(skills)} skills")
    for kind, edges in kinds.items():
        inside = sum(1 for e in edges if e[2])
        print(f"  {kind:18} {len(edges):4} edges, {inside:4} with both ends in our slice")
    print("\n  sample 'A needs B' (hasEssentialSkill) edges, judge each: is B learned BEFORE A?")
    for a, b, _ in random.Random(15).sample(kinds["hasEssentialSkill"], 12):
        print(f"    {a}  <-needs-  {b}")
    print("\n  sample broaderSkill edges (is-a / part-of, NOT 'learn first'):")
    for a, b, _ in random.Random(15).sample(kinds["broaderSkill"], 6):
        print(f"    {a}  --is a kind of-->  {b}")
    core = ("python", "sql", "git", "linux", "javascript", "java")
    hits = [e for e in kinds["hasEssentialSkill"] if any(c in (e[0] + e[1]).lower() for c in core)]
    print(f"\n  'needs' edges touching core programming skills {core}: {len(hits)}")


def onet_stepping_stones():
    def rows(name):
        with open(ONET / name, encoding="utf-8") as f:
            return list(csv.DictReader(f, delimiter="\t"))

    title = {r["O*NET-SOC Code"]: r["Title"] for r in rows("Occupation Data.txt")}
    zone = {r["O*NET-SOC Code"]: int(r["Job Zone"]) for r in rows("Job Zones.txt")}
    ict = {c for c in title if c.startswith("15-12")}
    related = [(r["O*NET-SOC Code"], r["Related O*NET-SOC Code"], r["Relatedness Tier"])
               for r in rows("Related Occupations.txt")]
    inside = [e for e in related if e[0] in ict and e[1] in ict]
    up = [e for e in inside if e[0] in zone and e[1] in zone and zone[e[0]] < zone[e[1]]]
    print(f"\nO*NET: {len(ict)} ICT occupations, {len(inside)} 'related' edges among them")
    print("  (zone from, zone to) counts:", dict(Counter((zone.get(a), zone.get(b)) for a, b, _ in inside)))
    print(f"  stepping-stone candidates (related AND lower Job Zone -> higher): {len(up)}")
    for a, b, tier in up[:6]:
        print(f"    {title[a]} (JZ{zone[a]}) -> {title[b]} (JZ{zone[b]})  [{tier}]")


if __name__ == "__main__":
    esco_edges()
    onet_stepping_stones()
