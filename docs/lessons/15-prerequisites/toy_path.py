"""Lesson 15 toy: a prerequisite graph and an ordered learning path (Python stdlib only).

Run: uv run python docs/lessons/15-prerequisites/toy_path.py
Edges below are TOY examples written for this lesson, not project data.
"""

from graphlib import CycleError, TopologicalSorter

# skill -> the skills you should learn BEFORE it (its prerequisites)
PREREQS = {
    "Django": {"Python", "HTTP basics", "SQL"},
    "Python": {"programming basics"},
    "SQL": {"programming basics"},
    "HTTP basics": set(),
    "programming basics": set(),
    "Git": set(),
}


def needed_for(target, graph):
    """All skills reachable backwards from target (target included): what the path must cover."""
    seen, stack = set(), [target]
    while stack:
        skill = stack.pop()
        if skill not in seen:
            seen.add(skill)
            stack.extend(graph.get(skill, ()))
    return seen


def path_for(target, known, graph):
    needed = needed_for(target, graph) - set(known)
    sub = {s: graph.get(s, set()) & needed for s in needed}
    return list(TopologicalSorter(sub).static_order())  # prerequisites always come first


print("Path to Django, knowing nothing:  ", path_for("Django", [], PREREQS))
print("Path to Django, knowing Python:   ", path_for("Django", ["Python", "programming basics"], PREREQS))
print("Git is not needed for Django here:", "Git" not in needed_for("Django", PREREQS))

# A cycle makes an order impossible. Real data has these mistakes, so we must detect them.
broken = dict(PREREQS, **{"programming basics": {"Django"}})
try:
    path_for("Django", [], broken)
except CycleError as e:
    print("Cycle found, no valid order:     ", e.args[1])
