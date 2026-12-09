# Lesson 16: Storing the prerequisite graph in SQLite, with checks (2026-12-10)

Goal: turn the edge sources chosen in Lesson 15 (DECISIONS.md) into one table that tools can query, and make sure
bad edges can't get in. `check_prerequisites` comes next, on top of this.

Run from the repo root. Needs `data/raw/` and `data/processed/cards.jsonl` (from `fetch` + `build-cards`).
No Ollama or Qdrant needed.

---

## 1. Terms

- **SQLite**: a full SQL database stored in one file, built into Python (`import sqlite3`). No server to run.
  Fits a small, read-mostly graph (125 edges now) much better than Postgres would.
- **Table / row / column**: a table is like a spreadsheet; each edge is one row; `before_id`, `after_id`, ... are
  columns.
- **Constraint**: a rule the database itself enforces on every insert:
  - `PRIMARY KEY (before_id, after_id, type)`: the same edge can't be stored twice.
  - `CHECK (...)`: e.g. `type` must be `prerequisite` or `stepping_stone`; no edge from a node to itself.
  - `NOT NULL`: the value must be there (every edge has a reason).
- **Index**: a lookup structure that makes "find all edges into X" fast. We index `after_id`, because the main
  question is "what do I need before X?".
- **Recursive query** (`WITH RECURSIVE`): SQL that keeps following edges, e.g. "everything Django needs at any
  depth". Shown in the toy; the project does the walking in Python, where cycle checks live anyway.
- **Atomic build**: write the new database to `graph.tmp`, then rename it to `graph.sqlite` in one step. A failed
  build leaves the old graph untouched and no half-built file.
- **Derived vs committed data**: our own edge files (`data/graph/*.yaml`) are committed. The SQLite file mixes in
  ESCO/O*NET data, so it is built locally and gitignored, like `cards.jsonl`.

## 2. Toy (`toy_sqlite.py`)

An in-memory table with the same constraints. A duplicate, a self-loop and a wrong type are each rejected by
SQLite itself. A recursive query finds that Django needs Python, SQL and programming basics.
Key limit: **constraints see one row at a time, so they can't see a cycle** (A->B and B->A are two valid rows).
Cycles are checked in Python with `graphlib`, before anything is written.

## 3. What was built

| file | what | committed? |
|---|---|---|
| `data/graph/prerequisites.yaml` | 32 hand-written core edges (programming basics -> Python, Python -> Django, Docker -> Kubernetes, ...), each with confidence high/medium and a reason | yes (our own work) |
| `data/graph/esco_needs_review.yaml` | all 49 ESCO "needs" edges inside our slice, as card ids + our review: keep/drop, kind, note. 30 kept, 19 dropped | yes (ids + our notes only, no ESCO text) |
| `src/pathway_atlas/graph.py` | `build` (load, check, write), `connect` (read-only), `show` | yes |
| `data/processed/graph.sqlite` | the built graph | no (derived) |

O*NET stepping stones are computed by a fixed rule (O*NET calls the jobs related AND the second has a higher Job
Zone), so they need no review file: 63 edges, `reviewed_by = rule`. Supplemental-tier pairs get confidence `low`.

Commands:
```bash
uv run pathway-atlas build-graph                          # build + check; prints counts per type/source
uv run pathway-atlas graph-show --source hand-written     # readable edges with titles, for review
uv run pathway-atlas graph-show --contains Django          # any edge mentioning Django
```

Review state: both YAML files say `reviewed_by: claude-draft`. When the owner has read them (and changed what
they disagree with), set it to `owner`. Every edge carries this value, so tools can show it.

## 4. Checks (`try_bad_edges.py`)

The builder rejects, with a readable error, and writes no file:

| broken input | caught by |
|---|---|
| cycle (Django -> Python added) | Python `graphlib` before writing |
| ESCO #20 + #42 both kept (they point at each other: a real 2-cycle in ESCO) | same |
| unknown card id (`onet:tool:laravel`) | id check against cards.jsonl |
| duplicate edge, from any source | SQLite PRIMARY KEY |
| self-loop | cycle check (also SQLite CHECK) |
| missing reason | YAML field check |
| occupation used as a skill prerequisite | kind check |

Note: the same pair from two sources (hand-written and ESCO) is rejected as a duplicate. That is on purpose for
now: if it ever happens we decide which source the edge belongs to.

## 5. Known limits

- **Twins**: hand-written edges use O*NET tool cards (`onet:tool:python`), but a user's "Python" may link to the
  ESCO card "Python (computer programming)". `check_prerequisites` must resolve twins (prep.py already does).
- ESCO edges are mostly about design, networks and management, not programming; the core path is all hand-written.
- Coverage is small on purpose (32 core edges). Grow it when a real posting needs a skill that has no edges.
- AI-proposed edges are deferred (DECISIONS.md): when added, they need `source = ai-proposed` (schema change) and
  owner approval per edge.

## 6. Check questions

1. Why is `graph.sqlite` gitignored but `prerequisites.yaml` committed?
2. Which check catches a cycle, and why can't a SQL constraint do it?
3. ESCO #20 and #42 point at each other. What does that tell you about what ESCO's "needs" relation means?
4. Why is the index on `after_id` and not `before_id`?
5. Pick two hand-written edges you disagree with (or would mark `medium`), and say why.

## 7. Undo

`rm data/processed/graph.sqlite` removes the built graph. The code and YAML files are plain git changes
(`git revert` the commit). Nothing was installed.
