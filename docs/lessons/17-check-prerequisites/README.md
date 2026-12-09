# Lesson 17: `check_prerequisites`: "am I ready for X?" (2026-12-10)

Goal: an MCP tool that takes a target skill and the user's known skills and returns what is missing, in learning
order, with the reason for every step. Built on the graph from Lesson 16. No LLM.

Run from the repo root. Needs Qdrant (index built), Ollama with `bge-m3`, and `uv run pathway-atlas build-graph`.

---

## 1. Terms and design choices

- **Walking backwards**: start at the target, follow edges to its prerequisites, then theirs, and so on
  (Lesson 15 toy). The project does this in `graph.missing_prerequisites`.
- **Known skills cut the walk**: if you know Python, the walk stops there, and "programming basics" (Python's own
  prerequisite) is assumed known too. Without this, everyone who knows Python would be told to learn programming.
- **Twins as graph nodes**: the graph uses one card per skill (mostly O*NET tools), but "Python" links to the
  ESCO card "Python (computer programming)". The target and every known skill count as *all* their twin ids.
  Test: target `Python` linked to ESCO and still found the O*NET node's edge.
- **Refuse on uncertain targets**: if the target links only `uncertain` (Laravel -> GraphQL; Laravel is not in our
  map), the tool gives no path, only `alternatives`. A confident path for the wrong skill is worse than none.
- **No data is not "no prerequisites"**: Git has no edges into it. That could mean "entry-level" or "we never
  wrote edges for it". The tool says `status: no_graph_data` and the client must not claim either.
- **Every step explains itself**: source (hand-written = the project's own judgement, esco = reviewed ESCO
  edge), confidence, reason, and `reviewed_by` (claude-draft until the owner reviews the edge files).

## 2. Results (`try_tool.py`, over stdio)

| target | known | missing, in learning order | status |
|---|---|---|---|
| Django | - | computer programming, HTML, SQL, Python | ok |
| Django | Python | HTML, SQL (Python covered) | ok |
| Django | Python, HTML, SQL | nothing (3 covered) | ok |
| React | JavaScript | HTML, CSS | ok |
| Kubernetes | - | Linux, Docker | ok |
| Spring Boot | Java | nothing ("Java" linked to O*NET "Oracle Java") | ok |
| Python | - | computer programming | ok (via twin) |
| Git | - | - | no_graph_data |
| Laravel | PHP | - (alternatives shown) | target_uncertain |
| design computer network | - | 2 ESCO-reviewed edges | ok |

Calls take 0.07-0.4 s (1.8 s when the query is new and has to be embedded). Replies are 1.4-4.3 KB.
Errors: empty target and more than 50 known skills are rejected; a server without the graph says
"prerequisite graph not built on this server".

The learning order is a valid order, not the only one: HTML could come before or after programming basics.

## 3. Known limits

- The graph is small (32 core hand-written edges + 30 ESCO). Most targets outside web/back-end/DevOps basics give
  `no_graph_data`. Grow edges from real postings that hit gaps.
- O*NET stepping stones (job -> job) are not used by this tool yet; they belong with the ordered learning path for
  a target job (next step).
- Edge files are still `reviewed_by: claude-draft`.

## 4. Check questions

1. Why does knowing Python remove "computer programming" from the Django path? When could that be wrong?
2. Why is `no_graph_data` a different answer from "this skill has no prerequisites"?
3. What would go wrong if the tool walked the graph for an `uncertain` target?
4. The target "Python" links to an ESCO card, but the edge uses the O*NET card. What makes the tool find it?

## 5. Undo

`git revert` the commit. The tool reads only `data/processed/graph.sqlite` and the card index; nothing installed.
