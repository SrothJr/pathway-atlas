# Lesson 15: Prerequisite graphs, and where the edges can come from (2026-12-10)

Goal of Phase 4: a prerequisite graph, so we can (a) answer `check_prerequisites` ("am I ready for Django?") and
(b) put a learning path in order (Phase 5). This lesson covers the concepts, a toy demo, and a survey of which
edges our open data already has. No project code yet.

Run from the repo root. Both scripts read only local files; no Ollama or Qdrant needed.

---

## 1. Terms

- **Graph**: a set of **nodes** (here: skills, tools, occupations) joined by **edges** (relations between them).
- **Directed edge**: an edge with a direction, written `A -> B`. A **prerequisite edge** `B -> A` means "learn B
  before A". Direction matters: "SQL before Django" is not "Django before SQL".
- **Edge type**: what the edge means. Different types must never be mixed up:
  - **prerequisite** (learn first): programming basics -> Python.
  - **is-a / part-of** (hierarchy): TypeScript *is a kind of* computer programming. Says nothing about order.
  - **related** (similar): two jobs share many tasks. No direction, no order.
- **DAG** (directed acyclic graph): a directed graph with no **cycle** (no way to follow edges and get back to the
  start). A prerequisite graph must be a DAG: if A needs B and B needs A, no one can ever start.
- **Topological sort**: an order of the nodes where every edge points forward, so each skill comes after its
  prerequisites. This is exactly "the order of a learning path". Python ships it: `graphlib.TopologicalSorter`.
- **Provenance per edge**: for each edge we store where it came from (source id, license, or "hand-written") and a
  confidence. Same rule as for cards: every claim cited, synthetic always labeled.

## 2. Toy demo (`toy_path.py`)

Six toy skills, hand-written for the lesson. The script:
1. walks backwards from the target to collect everything it needs,
2. removes what the user already knows,
3. topologically sorts the rest.

```
Path to Django, knowing nothing:   ['HTTP basics', 'programming basics', 'Python', 'SQL', 'Django']
Path to Django, knowing Python:    ['SQL', 'HTTP basics', 'Django']
Git is not needed for Django here: True
Cycle found, no valid order:       ['Django', 'programming basics', 'Python', 'Django']
```

Notes: several orders can be valid (HTTP basics could come first or third). A single bad edge creates a cycle and
breaks the whole path, so cycle checks are part of loading the graph, not an afterthought.

## 3. Survey: what edges does our open data already have? (`experiment.py`)

| source | relation | edges in our slice | is it "learn first"? |
|---|---|---|---|
| ESCO `hasEssentialSkill` (skill A needs skill B) | needs | 58 (49 with both ends in our 642 skills) | sometimes; about half of a 12-edge sample read as "learn B first" |
| ESCO `hasOptionalSkill` | optional extra | 349 (249 inside) | no, "nice to have" |
| ESCO `broaderSkill` / `narrowerSkill` | is-a / part-of | 418 (212 inside) | no |
| O*NET Related Occupations + Job Zone | related jobs, prep level | 351 related pairs among 28 ICT jobs; 63 go from a lower to a higher Job Zone | job-level "stepping stones", not skill order |

What the sample showed (judge them yourself in the script output):
- Good "learn first" edges exist: integration testing <- levels of software testing; backups <- backup best
  practice; design information system <- ICT infrastructure.
- Many are not order: "data quality assessment <- define data quality criteria" is a *step of* the task;
  "monitor technology trends <- emergent technologies" is a *topic*; "ICT project management methodologies <- ICT
  project management" points the wrong way, if anything.
- **Almost nothing for the core of our product**: only 2 "needs" edges touch Python/SQL/Git/Linux/Java(Script).
  ESCO only tells us JavaScript *is a kind of* computer programming.
- O*NET stepping stones look useful at job level: Computer User Support Specialists (Job Zone 3) ->
  Software Developers / Database Administrators (Job Zone 4). That is a career ladder hint, not a skill path.

## 4. What this means

Open data alone cannot give an ordered skill path for software jobs. Options for the edges:

1. **ESCO "needs" edges, filtered**: use only after a review, marked with source ESCO and CC BY 4.0. Small.
2. **O*NET stepping stones**: job -> job edges for "what job could come before this one". Cited, CC BY 4.0.
3. **Hand-written edges** for the core ICT skills (programming basics -> Python -> Django, etc.): our own work,
   labeled `hand-written`, each with a one-line reason, reviewed by the owner. Small (maybe 50-150 edges) but it
   is the part the product needs most.
4. **LLM-proposed edges** (generated offline, never inside an MCP tool), reviewed by a human and labeled
   AI-generated. Faster to grow, but it needs a review step and a clear label. Not decided.
5. **Never**: hierarchy (`broaderSkill`) or "related" turned into prerequisites. Wrong edge type.

Proposed design for the next session (to decide): one edge table (SQLite, as the PLAN stack says) with columns
`from, to, type (prerequisite | stepping_stone), source (esco | onet | hand-written | ai-proposed), confidence,
reason`. Load it, reject cycles, then build `check_prerequisites` on top.

## 5. Check questions

1. Why can't `broaderSkill` ("Sass is a kind of style sheet language") be used as a prerequisite edge?
2. In `toy_path.py`, why is Git missing from the Django path? Is that right for a real job?
3. What happens to a learning path if the graph has one cycle, and where should we catch it?
4. Pick three ESCO "needs" edges from the script output and say whether each is "learn first", "step of", or
   "topic". Would you keep any?
5. Which edge source would you trust most for "Python before Django", and why?

## 6. Undo

Nothing was installed or changed outside this folder. Delete `docs/lessons/15-prerequisites/` to undo.
