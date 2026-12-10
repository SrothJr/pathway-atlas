# Lesson 27: Job prep as a workflow, not an agent (2026-12-10)

Goal: job prep mode, part 1: for a pasted posting, a cited learning order plus a practice set per gap skill.
Part 2 (mock interview: question, your answer, feedback) is the next session.

---

## 1. Terms

- **Agent**: the model decides which tools to call, in which order, and when to stop (`pathway-atlas agent`).
- **Workflow**: code fixes the steps; the model is used only where writing or judgement is needed
  (`pathway-atlas prep`). Fewer choices for the model = fewer ways to skip a step.
- **Structured output**: an MCP tool result also comes as JSON (`res.structured_content`), so code can read fields
  instead of parsing text.

## 2. Baseline: what the agent did (same posting, synthetic)

"Junior Backend Developer / Python and Django / PostgreSQL / Docker / Git. I know Python and Git. Help me prepare."

- 1 tool call (analyze_job_requirements), then an answer. The **learning order was invented** (plan_learning_path
  never called) and the practice part named **SQLZoo**, which is in no tool result. Not on the RED list, so no guard
  caught it: an unsourced claim, not a license problem.
- Asked directly for "a practice set with model answers", it did call get_prep_material, but wrote "AI-generated"
  in a sentence instead of a heading, and put tool urls after its own model answers (citation laundering: a skill
  definition url does not support "CREATE INDEX builds a B-tree").

## 3. The workflow (src/pathway_atlas/prep_mode.py)

```
analyze_job_requirements(posting)   -> per requirement line: jobs.pick (rule-based, see 4)
plan_learning_path(targets, known)  -> order + prerequisites; known targets come back as skipped
get_prep_material(skill, job)       -> for each requested gap skill (max 5)
code renders the facts              -> every url copied from a tool result by code, not by the model
ONE model call, no tools            -> "## Practice set (AI-generated)": questions + model answers, no urls
guard in code                       -> drop lines with a url or a RED name (reported)
```

The model never sees a url (only titles, definitions, importance), so it has none to borrow. Time: tools ~0.5 s,
writer ~4-6 s, against ~28 s for the agent's weaker answer.

## 4. Picking the skills of a requirement line (jobs.pick)

Search always returns *something*. The top match alone gave wrong gaps: "(synthetic test posting)" in a title line
became **Nexpose**, "strong SQL" became **SQL Server**, "Python and Django" lost Python. Rule-based fix:

1. a match the line names exactly ("SQL" -> Structured query language SQL): only that one;
2. else every match whose name appears in the line ("Python and Django" -> both; "Excel and Power BI" -> both);
3. else a match whose names contain the whole line; else **nothing**: listed as "Not matched confidently".

**Negative result: first tried on the server.** `pick` was first exposed as a new `named` field in
analyze_job_requirements, so every MCP client would get it. Agent dev case d12 then failed `cited` on every run:
the model leaned on the clean list of names and dropped the card urls it used to quote. Adding a url to each
`named` entry did not help (0/2). A/B on the same day: d12 passes without the field, fails with it. So the MCP
output stays as it was, and `prep` runs `pick` itself on full cards looked up by id (`prereq.cards_by_id`; MCP
cards carry no alternative labels). Trade-off: `prep` is not a pure MCP client; it needs the local data files.
Lesson: any byte added to a tool result can move the agent (same as docstrings, Lesson 25).

Known misses: wording that differs from the map ("REST APIs" vs "RESTful API") is listed, not matched.

## 5. Undo

`git revert` the commit; `prep_mode.py` is new, `jobs.py` gains `pick`; the MCP server is unchanged.

## 6. Check questions

1. Why can the workflow guarantee "every url comes from a tool result" when the agent can only check it afterwards?
2. Why does the model in `prep` never get urls, and what failure from section 2 does that prevent?
3. "Python and Django", known = Python: walk it through `pick` and plan_learning_path. Where does Python go?
4. When is an agent still the better choice than a workflow? (Hint: open questions with no fixed recipe.)
