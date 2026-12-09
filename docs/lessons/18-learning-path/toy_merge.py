"""Lesson 18 toy: merge several per-skill paths into ONE learning order (stdlib only, toy edges).

Run: uv run python docs/lessons/18-learning-path/toy_merge.py
"""

from graphlib import TopologicalSorter

# after -> {before}. "py-esco" and "py-onet" are the SAME skill in two sources (twins).
EDGES = {"Django": {"py-onet", "SQL", "HTML"}, "py-onet": {"basics"}, "React": {"JS", "HTML"}, "JS": {"basics"}}
TWINS = {"py-esco": "py-onet"}  # alias -> one canonical node id


def plan(targets, known, alias=None):
    alias = alias or {}
    targets = [alias.get(t, t) for t in targets]
    seen, stack = set(targets), list(targets)
    while stack:  # one backward walk from all targets at once; known skills stop it
        for b in EDGES.get(stack.pop(), ()):
            b = alias.get(b, b)
            if b not in known and b not in seen:
                seen.add(b)
                stack.append(b)
    deps = {n: {alias.get(b, b) for b in EDGES.get(n, ())} & seen for n in seen}
    ts, order = TopologicalSorter(deps), []
    ts.prepare()
    used_by = {n: sum(n in d for d in deps.values()) for n in seen}
    while ts.is_active():  # tie-break: skills more others need come first, then targets last, then by name
        ready = sorted(ts.get_ready(), key=lambda n: (n in targets, -used_by[n], n))
        order += ready
        ts.done(*ready)
    return order


print("targets Django+React:            ", plan(["Django", "React"], set()))
print("targets Python(ESCO)+Django, no twin map:", plan(["py-esco", "Django"], set()))
print("same, with twin map:             ", plan(["py-esco", "Django"], set(), TWINS))
print("Django+React, knowing JS+basics: ", plan(["Django", "React"], {"JS", "basics"}))
