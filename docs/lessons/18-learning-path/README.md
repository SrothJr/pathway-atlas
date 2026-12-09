# Lesson 18: `plan_learning_path`: one study order for many gap skills (2026-12-10)

Goal: turn a list of gap skills (e.g. from `analyze_job_requirements`) into ONE ordered learning plan, with the
missing prerequisites added, and for a target job: its preparation level and possible stepping-stone jobs.
No LLM. Completes the Phase 4 deliverable (prerequisite graph -> ordered learning path).

Run from the repo root. Needs Qdrant (index built), Ollama with `bge-m3`, and `uv run pathway-atlas build-graph`.

---

## 1. Decision: MCP tool, not only an agent step

Merging paths is deterministic (graph walk + topological sort), needs no LLM, and is useful to any MCP client.
So it is a tool. The Phase 5 agent will call it and add the explanation, timing and cost in words.

## 2. Terms and design choices

- **Merge = one walk from all targets**: instead of one path per skill glued together, walk backwards from all
  targets at once. A shared prerequisite (HTML for Django and React) appears once.
- **Canonical node**: twins ("Python (computer programming)" in ESCO, "Python" in O*NET) must become ONE step.
  Each target is represented by the id its graph edges use. Toy (`toy_merge.py`) without this: Python twice.
- **Tie-breaking**: many orders are valid. We pick: skills that more plan items need first (HTML before CSS),
  requested targets after plain prerequisites, then by id. The output says "one valid order, not the only one".
- **Skipped targets**, each with a reason: not confidently linked (Laravel; alternatives returned), already known,
  same skill as an earlier target ("Python", "python").
- **Stepping stones** (O*NET, CC BY 4.0): jobs related to the target job that need less preparation (lower Job
  Zone). A hint for a first job on the way. US labour market; BD routes may differ.

## 3. Results (`try_tool.py`, over stdio)

Case 1: targets Django, React, Python, Git, Kubernetes; knows JavaScript; job "web developer":
```
 1. HTML                  prereq  -> React, CSS, Django
 2. computer programming  prereq  -> Python
 3. Linux                 prereq  -> Docker
 4. SQL                   prereq  -> Django
 5. Git                   TARGET (no data)
 6. CSS                   prereq  -> React
 7. Docker                prereq  -> Kubernetes
 8. Python                TARGET  -> Django
 9. Django / 10. Kubernetes / 11. React   TARGET
covered: JavaScript (prepares for React). Web Developers: Job Zone 3, no stepping stones (nothing related needs less).
```
Case 2: targets PostgreSQL, MySQL, Docker, Laravel, Python, python; knows Python, Linux; job "database
administrator": plan SQL -> Docker, MySQL, PostgreSQL; Laravel skipped (not confidently linked), both Pythons skipped
(already known); Linux covered. Job Zone 4; stepping stones: Computer User Support Specialists, Network and Computer
Systems Administrators, Web Developers, Computer Systems Engineers/Architects (medium), Telecommunications
Engineering Specialists (low).

Case 3 (Java/DevOps): computer programming -> Java -> JUnit, Spring Boot; Linux -> Docker -> Kubernetes;
JavaScript -> TypeScript.

0.1-0.25 s per call, 6-9 KB replies. Empty / blank / more than 30 targets are rejected with readable errors.
`check_prerequisites` (Lesson 17) re-tested after the shared linking code was refactored: unchanged.

## 4. Known limits

- The plan is only as good as the edges: 32 hand-written + 30 ESCO, still `claude-draft`.
- No durations or costs: no open data for BD courses (Phase 5 agent may estimate, labeled).
- A flat order hides parallelism: Linux and HTML have nothing to do with each other. Later: group into "levels"
  (all steps whose prerequisites are done) if the client needs it.
- Stepping stones are from O*NET relatedness + Job Zone only.

## 5. Check questions

1. Why does a single backward walk from all targets avoid listing HTML twice?
2. What would go wrong without the canonical node for twins?
3. Git is a target with "no data". Should a plan put it early, late, or anywhere? Why?
4. Database Administrators has 5 stepping stones. What do they tell a BD student, and what don't they tell?

## 6. Undo

`git revert` the commit. No new dependencies; the tool reads `graph.sqlite` and the card index only.
