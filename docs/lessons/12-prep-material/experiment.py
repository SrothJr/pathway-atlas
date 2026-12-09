"""Lesson 12 throwaway: link skill names to cards, find cross-source twins, read job-level evidence."""

import re

from pathway_atlas.store import search


def base(title: str) -> str:
    return re.sub(r"\s*\(.*?\)", "", title).strip().lower()


for skill, job in [("postgres", "database administrator"), ("SQL", "data analyst"), ("python", "Software Developers"),
                   ("git", "web developer"), ("unit testing", "software tester"), ("linux command line", "ICT system administrator")]:
    hits = search(skill, limit=5, kinds=["skill", "tool"])
    top = hits[0]
    twins = [h for h in hits[1:] if base(h["title"]) == base(top["title"]) and h["source_id"] != top["source_id"]]
    print(f"\n'{skill}' -> {top['kind']}:{top['title']} [{top['source_id']}] | twins: {[t['title'] for t in twins]}"
          f" | next: {[h['title'] for h in hits[1:4]]}")
    for c in [top] + twins:
        m = c["metadata"]
        if c["source_id"] == "esco":
            rel = "essential" if job in m["essential_for"] else "optional" if job in m["optional_for"] else "-"
            print(f"   esco {c['title']}: type={m['skill_type']} for '{job}': {rel}"
                  f"  (essential_for {len(m['essential_for'])}, optional_for {len(m['optional_for'])})")
        else:
            print(f"   onet {c['title']}: category={m['category']} hot_for {len(m['hot_for'])} in_demand_for "
                  f"{len(m['in_demand_for'])}; '{job}' hot={job in m['hot_for']} in_demand={job in m['in_demand_for']}")
