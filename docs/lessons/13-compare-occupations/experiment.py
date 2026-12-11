"""Lesson 13 throwaway: how much of a job's requirement list can a CV skill list cover by exact card match?"""

from pathlib import Path

from pathway_atlas.eval.retrieval import load_cards
from pathway_atlas.prep import link_occupation, link_skill
from pathway_atlas.store import search

cards = load_cards(Path("data/processed/cards.jsonl"))
esco_skill_by_title = {c["title"]: c["id"] for c in cards if c["source_id"] == "esco" and c["kind"] == "skill"}
onet_tool_by_title = {c["title"]: c["id"] for c in cards if c["kind"] == "tool"}

cv = ["Python", "Django", "PostgreSQL", "MySQL", "Git", "Linux", "Docker", "REST APIs", "HTML", "CSS", "JavaScript",
      "unit testing"]
known = {}
for s in cv:
    l = link_skill(s)
    for c in [l["card"]] + l["twins"]:
        known[c["id"]] = s
print("CV links to", len(known), "cards:", sorted({search(s, limit=1, kinds=['skill', 'tool'])[0]['title'] for s in cv}))

for job in ["database administrator", "web developer", "software developer", "data analyst"]:
    occ = link_occupation(job)
    e, o = occ["esco"], occ["onet"]
    ess = [t for t in e["metadata"]["essential_skills"]]
    ess_ids = {esco_skill_by_title.get(t) for t in ess} - {None}
    dem = o["metadata"]["in_demand"]
    dem_ids = {onet_tool_by_title.get(t) for t in dem} - {None}
    print(f"\n{job}: ESCO '{e['title']}' essential {len(ess)} (resolved {len(ess_ids)}), "
          f"O*NET '{o['title']}' zone {o['metadata']['job_zone']} in-demand {len(dem)} (resolved {len(dem_ids)})")
    print("  essential covered:", sorted(known[i] for i in ess_ids & known.keys()))
    print("  in-demand covered:", sorted(known[i] for i in dem_ids & known.keys()))
    print("  essential sample not covered:", [t for t in ess if esco_skill_by_title.get(t) not in known][:8])
