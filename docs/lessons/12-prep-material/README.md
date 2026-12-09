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

The license survey (`docs/research/prep-sources-survey.md`, done by a research subagent, 47 sources: 22 GREEN,
13 YELLOW, 12 RED) produced a starter list. Before adding entries to `data/prep_sources.yaml` we re-checked them
ourselves: all GitHub repo licenses via the API (they matched), and every URL opened (HTTP 200; two had moved,
and we stored the final URLs). 23 GREEN entries: the survey's 22 plus the Docker docs (GREEN in the survey's
table, but missing from its list).

| skill | sources |
|---|---|
| SQL | PostgreSQL tutorial, Exercism SQLite, Wikibooks SQL |
| Python | Python tutorial, Exercism Python |
| Git | git-scm reference, Wikibooks Git |
| Linux / shell | 2 sysadmin interview-question repos, Exercism Bash |
| Networking | Wikibooks Communication Networks, Wikiversity Computer Networks |
| Web / JavaScript | MDN Learn, h5bp front-end questions, lydiahallie JS questions, Exercism JS |
| Java | Exercism Java |
| Security | OWASP Cheat Sheets, OWASP Web Security Testing Guide |
| Cloud | Kubernetes docs, Docker docs |
| General | Tech Interview Handbook, Open Trivia DB (computers) |

What was left out, and why:
- YELLOW (link would be fine, but NonCommercial, no license, or "all rights reserved" content): MIT OCW, CS50,
  The Odin Project, OpenStax, Pro Git, freeCodeCamp curriculum, roadmap.sh, devops-exercises, unlicensed repos.
  Kept out for now; the tool only returns GREEN.
- RED: LeetCode, HackerRank, GeeksforGeeks, W3Schools, IndiaBix, Javatpoint, and all Bangladesh sources checked
  (no open license found).
- **Gaps**: no GREEN Bangla practice material, and no open BD exam question bank. Also no sources yet for unit
  testing, Power BI, React and data/ML. bn.wikibooks.org was not checked and could be a first Bangla source.

Matching check (20 skill names): sources were found for SQL, PostgreSQL, MySQL, Python, Git, GitHub, Linux,
routing, HTML, JavaScript, Java, penetration testing, cyber security, Kubernetes, Docker and algorithms. None
for unit testing, Power BI or React (gaps). "bash scripting" linked to "use scripting programming", which is a
linking miss: the Bash card is among the alternatives.
Occupation gap: there is no DevOps occupation in ESCO or O*NET, so "DevOps engineer" links to "ICT network
engineer" / "Software Developers".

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
