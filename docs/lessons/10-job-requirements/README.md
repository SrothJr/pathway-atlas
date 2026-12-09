# Lesson 10: `analyze_job_requirements` and a negative result (2026-12-09)

Goal: an MCP tool that takes a pasted job posting and maps it onto our career map, without an LLM. Along the way
we tested whether splitting a posting into requirements improves ranking. On our test set it did not.

Run from the repo root. Needs Qdrant (index built) and Ollama with `bge-m3`.

---

## 1. Terms

- **Query decomposition**: split one complex query into simpler sub-queries, search each one, then combine the
  results. Idea: a single embedding of a whole posting is an *average* of its requirements. The strongest one
  wins and the others drop out of the top results.
- **Rule-based splitting**: no model, just patterns. We split on lines, bullets, sentence ends, `, ; :` and
  brackets. Then we strip lead-ins ("must know", "experience with"), *set aside* non-skill lines (degree, years,
  salary) and take the first job-title-like piece as the title. We do not split on "and" or "/", so "hardware
  and software troubleshooting" and "CI/CD" stay whole.
- **Round robin merge**: to turn N result lists into one ranking, take rank 1 of every list, then rank 2 of every
  list, and so on, skipping duplicates.
- **Equal budget**: compare two methods with the *same number of returned cards*. The split method returned 11-22
  cards, so comparing it to whole-posting search at only 10 would be unfair to one side or the other.
- **Negative result**: an idea that measurably didn't work. We write it down so we don't try it again blind.

## 2. Experiments (dev set = gold v0, 6 short postings)

| variant | recall@10 | MRR | equal-budget recall |
|---|---|---|---|
| whole-posting hybrid search (Phase 2 baseline) | 0.70 | 0.92 | 0.75 |
| naive split (also on "and", "/"), no cleaning (`experiment.py`) | 0.67 | - | - |
| clean split + per-requirement search + occupations | 0.70 | 0.92 | - |
| ... occupations searched by title instead of whole posting | 0.67 | 0.83 | 0.69 |
| clean split + occupations + whole-posting top 3 as one more list | **0.77** | 0.92 | 0.77 |

What the misses taught (from `compare.py --show` and per-card ranks):
- Noise pieces ("Freshers may apply", "BSc in CSE") took top-10 slots, so they are now set aside and reported.
- Terms not in the corpus map to near-misses: "CCNA" became C++, and "user support" became "Yardi software".
  Better splitting can't fix that.
- "IT Officer for a bank branch" is a bad occupation query, so title-only occupation search was dropped.

The best dev variant gained +0.07. That is about one question's worth on 6 postings, which is noise per the
evaluation protocol.

## 3. Held-out check (gold v1, 10 postings, measured once)

| | recall@10 | MRR | equal-budget recall |
|---|---|---|---|
| whole-posting search | 0.70 | 0.95 | 0.85 |
| split + round robin | 0.62 | 0.65 | 0.73 |

v1 says the merged ranking is **worse**, and MRR drops most: the round robin puts a weaker card from some list
at rank 1. So splitting is **not** a ranking method for us.

## 4. What the tool does instead

The ranking stays the proven Phase 2 search. The split is extra structure on top.

`analyze_job_requirements(posting, limit=10, per_requirement=3)` returns:
- `title`: the job title if the posting starts with one
- `occupations`: whole-posting search with the occupation kind filter (Lesson 4)
- `matches`: whole-posting search with the skill+tool kind filter. This is the main ranking.
- `requirements`: each requirement line with its own top matches, in posting order. Phase 5's gap analysis
  needs exactly this ("requirement X -> card Y; do you know Y?").
- `set_aside`: lines not searched (degree, years, logistics), shown so nothing disappears silently
- `skipped`: requirements beyond 30, so a huge paste can't trigger hundreds of searches

Long postings (one synthetic example in `try_tool.py`): whole-posting `matches` drifted (Kafka, Spring Boot, project
management) and missed Git, Linux, unit testing and Django. The per-requirement breakdown found all of them. This
supports the idea that splitting helps on *long* postings, but it is one example. To test it properly, gold v2
needs long multi-line postings.

## 5. Commands

```bash
uv run python docs/lessons/10-job-requirements/experiment.py            # naive split (throwaway)
uv run python docs/lessons/10-job-requirements/compare.py [--show]      # dev: whole vs split + round robin
uv run python docs/lessons/10-job-requirements/try_tool.py [file.txt]   # the MCP tool over stdio
```

## 6. Check questions (answer in chat)

1. Why can a ranked list that contains *more* right cards still have a much lower MRR?
2. Dev said +0.07 and v1 said -0.08. Which do we believe, and why didn't we tune the splitter on v1's misses?
3. Why compare at an "equal budget" instead of only recall@10?
4. The splitter puts "BSc in CSE" in `set_aside` instead of silently dropping it. Who benefits from seeing it?
5. "CCNA" matched C++. What should the client's model say to the user in that case?
