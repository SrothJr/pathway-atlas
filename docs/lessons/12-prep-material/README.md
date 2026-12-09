# Lesson 12: `get_prep_material`: entity linking, evidence per source, link-only sources (2026-12-10)

Goal: for one skill (and optionally a target job), return everything the client's model needs to write cited
practice material. No LLM inside the tool.

Run from the repo root. Needs Qdrant (index built) and Ollama with `bge-m3`.

---

## 1. Terms

- **Entity linking**: turning free text ("postgres") into one specific record in our data (the PostgreSQL card).
  Search does the linking: the top skill/tool hit is the link, and the next hits are `alternatives` in case the
  link is wrong.
- **Twins**: the same thing in two sources. ESCO skill "PostgreSQL" and O*NET tool "PostgreSQL" are twins. They
  are found by comparing titles without the bracket part ("Python (computer programming)" -> "python").
- **Evidence**: a statement a source makes, with its link. "ESCO lists PostgreSQL as an optional skill for
  database administrator." Our code writes the sentence from structured fields (`optional_for`,
  `in_demand_for`), so no model can make it up.
- **Importance vs proficiency level**: *importance* is how much a job needs a skill (essential/optional,
  in demand/hot). *Proficiency level* is how well you must know it ("write a program that sorts a database").
  Our cards only hold importance. O*NET has real level scales with example tasks (0-7, "Level Scale Anchors"),
  but only for broad skills such as Programming. That would be a separate ingest step.
- **Link-only source**: we store a source's URL, owner and license and point to it. We never copy its content. Even
  so, we only list sources whose license the survey checked (`docs/research/prep-sources-survey.md`).
- **AI-generated label**: the client's model writes the practice questions, so it must label them. The tool
  returns a fixed `note` that says this.

## 2. Throwaway experiment (`experiment.py`)

Linking 6 skill names with a job each:
- Twins were found by title: PostgreSQL <-> PostgreSQL, Python (computer programming) <-> Python.
- **Evidence only exists within one source.** ESCO skills name ESCO jobs, and O*NET tools name O*NET jobs. "Git"
  (O*NET) vs "web developer" (ESCO) found nothing, even though O*NET's "Web Developers" lists Git as in demand.
  Fix: link the job twice, once to the best ESCO occupation and once to the best O*NET occupation.
- **Linking can be ambiguous.** "SQL" linked to ESCO "SQL Server", and O*NET "Structured query language SQL" came
  second. So the tool returns `alternatives` and tells the model to retry with a better title.

## 3. Project code

`src/pathway_atlas/prep.py` + MCP tool `get_prep_material(skill, occupation=None)` returns:

| field | what |
|---|---|
| `skill`, `twins` | the linked card(s), full text and citation fields (the "material") |
| `alternatives` | other candidates (short references) |
| `occupation` | the job linked in each source: `{esco, onet}` |
| `importance` | per source, e.g. `{"esco": "optional", "onet": "in demand + hot technology"}` |
| `evidence` | the statements behind `importance`, each with card id and url |
| `related` | similar skills/tools in the map |
| `practice_sources` | GREEN entries from `data/prep_sources.yaml` whose skill terms match the card titles |
| `note` | "AI-generated, label it; skill practice, not the employer's real test" |

Findings while building it:
- At first the tool merged everything into one word, and PostgreSQL for a DBA came out as "essential / in demand".
  ESCO actually says *optional* and O*NET says *in demand*. Those are different kinds of evidence, so importance
  is now reported **per source**.
- Bangla input links less reliably. "ডেটাবেস ব্যাকআপ" (database backup) linked to Amazon Redshift, and the right
  card ("perform backups") was the first alternative. The tool description says English titles link best.
- `related` searches with the card title (finds *similar* things: PostgreSQL -> SQL, NoSQL). Searching with
  the card text instead finds *co-occurring* things (Kubernetes -> Docker, but Git -> JavaScript, Go). Five
  eyeballed cases don't justify a switch, so we kept the title.
- Source matching uses whole words: "MySQL" does not match an `sql` source. Entries must list `mysql` explicitly.

## 4. Practice sources

(Filled after the license survey; see section 5 of `docs/research/prep-sources-survey.md`.)

## 5. Commands

```bash
uv run python docs/lessons/12-prep-material/experiment.py
uv run python docs/lessons/12-prep-material/try_tool.py [skill] [job]    # MCP tool over stdio
```

## 6. Check questions (answer in chat)

1. Why does the tool link the job to *both* an ESCO and an O*NET occupation?
2. ESCO says "optional", O*NET says "in demand". Why not merge them into one label?
3. What is the difference between importance and proficiency level? Which one does our data have?
4. Why are evidence sentences written by our code from fields, not by a model?
5. We only *link* to practice sources. Why do we still check their licenses?
