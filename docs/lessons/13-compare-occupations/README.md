# Lesson 13: `compare_occupations`: CV skills vs target jobs, and careful entity linking (2026-12-10)

Goal: compare 1-4 target jobs, by what they require, what they share and how much preparation they need. If the
user gives their skills (e.g. from a CV), also show which requirements they already cover. No LLM.

Why this tool and not `compare_pathways`: comparing Bangladesh study routes (diploma vs BSc vs bootcamp: fees,
duration, entry rules) needs program data that has no open source (Phase 1 survey), and making it up would be
fabricated facts. Comparing *jobs* is fully backed by ESCO and O*NET. `compare_pathways` stays open until real
program data exists.

Run from the repo root. Needs Qdrant (index built) and Ollama with `bge-m3`.

---

## 1. Terms

- **Coverage**: which of a job's requirements the user already has. Here it is only claimed on an **exact card
  match**: the user's skill and the requirement link to the same card (or its twin).
- **Precision over recall**: a false "you already know this" is worse than a missed match. A missed match only
  means the client's model double-checks it. A false match hides a real gap. So uncertain links never count.
- **Link confidence**:
  - **exact**: the input is the card's title, base title, alternative label or acronym ("SQL" ~
    "Structured query language SQL").
  - **contains**: every word of the input is in the card's names ("Excel" ~ "Microsoft Excel").
  - **uncertain**: search found something near, which may be a different thing ("Laravel" -> GraphQL; Laravel is
    not in our map).
- **Job Zone** (O*NET): how much preparation a job needs, from 1-2 (little) to 5 (extensive, e.g. graduate
  school), with an education line. It is the closest thing in our data to "how long is the path".
- **Competence vs tool**: ESCO essential skills are broad competences ("design database scheme"), while O*NET
  in-demand items are concrete tools ("PostgreSQL"). CVs name tools, so tools match well and competences almost
  never match exactly.

## 2. Throwaway experiment (`experiment.py`)

A 12-skill synthetic CV against 4 jobs:
- Every requirement title resolved to a card in our map (100%), so every listed requirement is citable.
- O*NET in-demand tools: 5-8 of each job's list were covered. ESCO essential skills: **0** exact matches. They are
  competences, so the tool shows them as a checklist for the client's model to judge against the CV.
- Linking mistakes appeared ("REST APIs" -> REST Assured), so the tool shows how each skill was linked.

## 3. Linking fixes (checked on 25 common CV skill names, before vs after)

| problem | example | fix |
|---|---|---|
| acronym vs spelled-out twin | CSS (ESCO) and "Cascading style sheets CSS" (O*NET) not paired | twin if the short title is an all-caps acronym ending the long one ("Linux" never pairs with "Kali Linux") |
| vendor prefix | Java vs "Oracle Java", SQL Server vs "Microsoft SQL Server", iOS vs "Apple iOS" | strip a leading vendor name when comparing titles |
| rank beats exact match | "SQL" -> "SQL Server" (a product), while the SQL language card was 2nd | exact > contains > uncertain, search rank breaks ties |
| near-miss for unknown skills | "Laravel" -> GraphQL would mark GraphQL as known | `uncertain` links never count as known |

Effect on the try_tool CV for web developer: in-demand tools known went from 7/37 to 10/37 (SQL, CSS, Java were
real skills shown as missing). Search, posting analysis and the long-posting numbers are unchanged, because
linking is only used by get_prep_material and compare_occupations. Phrases ("linux command line") stay
`uncertain`, so the tool asks for short skill names.

## 4. The tool

`compare_occupations(occupations: 1-4 jobs, known_skills: up to 50 short names)` returns:
- `known_skills`: each input with its linked card, twins and confidence
- per occupation: ESCO and O*NET match (+ urls to cite), `job_zone`, `essential_skills` and `in_demand_tools`,
  each with `known: true/false`, and `optional_skill_count`
- `shared_essential_skills`, `shared_in_demand_tools`: what every compared job asks for
- `note`: "known = exact match only; judge competences from the CV; O*NET is the US labour market"

Limits: no DevOps or data engineer occupation in ESCO/O*NET; "data analyst" has no O*NET twin in our slice (it
links to Computer Systems Analysts). A response for 3 jobs is about 23 KB.

## 5. Commands

```bash
uv run python docs/lessons/13-compare-occupations/experiment.py
uv run python docs/lessons/13-compare-occupations/try_tool.py      # MCP tool over stdio
```

## 6. Check questions (answer in chat)

1. Why does a false "known" hurt more than a missed one in a gap analysis?
2. Why do ESCO essential skills almost never match a CV exactly, while O*NET tools often do?
3. "Laravel" linked to GraphQL. What would have gone wrong without the `uncertain` rule?
4. Why does "Linux" not count as a twin of "Kali Linux", while "CSS" is a twin of "Cascading style sheets CSS"?
5. Why did we build `compare_occupations` instead of `compare_pathways` for Bangladesh study routes?
