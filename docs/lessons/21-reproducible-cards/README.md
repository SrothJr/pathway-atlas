# Lesson 21: Reproducible cards (2026-12-10)

Goal: the same source data must always give the same cards. Found in Session 9: a fresh clone built 71 of 957
cards differently from this repo (same skills, different order).

```bash
uv run python docs/lessons/21-reproducible-cards/try_shuffle.py   # exit 0 = cards do not depend on API order
```

---

## 1. Terms

- **Reproducible build**: same inputs -> byte-identical outputs, on any machine, any day. Without it you can't
  tell whether a score changed because of your code or because the data quietly changed under you.
- **Unordered data**: a list whose order means nothing (here: an occupation's skill links). If code keeps that
  order, the order becomes a hidden input.
- **Truncation amplifies order**: card text keeps only the first 15 essential skills (and 8 alternative names,
  8 "essential for" jobs). So for long lists, order decides *which* skills get embedded and searched, not just
  how the text looks.
- **Canonical order**: a fixed rule (here: alphabetical, case-insensitive) applied before using unordered data.
- **Non-determinism**: same inputs, different outputs. Seen here in the agent (section 4), not in the cards.

## 2. Experiment (throwaway, not committed)

Asked the ESCO API 3 times for "ICT security administrator" and compared with our stored copy:
essential and optional skill links: same items, other order, every call. Alternative labels: same order.
So the skill links are the unstable part. "Essential for" lists on skill cards follow our sorted file order, so
they were already stable.

## 3. Fix

`ingest/cards.py`: `_sorted_titles()` sorts essential and optional skill titles (case-insensitive, exact text as
tie-break). `try_shuffle.py` copies `data/raw/esco` to a temp dir, shuffles every `_links` list (what the API does),
builds cards twice and compares: old code 71 cards differ, new code 0.

Effect on this repo's cards: 71 occupation cards changed; in 55 of them the *set* of skills shown in the text
changed (they have more than 15 essential skills). Same 957 ids, graph unchanged (32/30/63 edges).

## 4. Did it change the scores?

| eval | before | after |
|---|---|---|
| retrieval dev (gold_v0, hybrid) hit@1 / hit@5 / recall@10 / MRR | 0.81 / 0.94 / 0.69 / 0.88 | 0.81 / 0.97 / 0.69 / 0.88 |
| retrieval test (gold_v1, hybrid) | 0.79 / 0.94 / 0.81 / 0.86 | identical |
| agent dev (cases passed) | 9/10 (Session 8) | 8/10, repeat run 8/10 |
| agent test | 8/10 (Session 8) | 7/10, repeat run 7/10 |

Retrieval: unchanged within noise (one long posting moved into the top 5). Agent: down 1 case on each split,
but **two runs on identical cards gave different failures** (d02 failed `cited` in one run, `no_red` in the other;
t03 gained a `mention` failure). Ollama at temperature 0 is not fully repeatable, so 1 case is noise and this
change can't be blamed or cleared with one run each. New baselines: dev 8/10, test 7/10.

Read, not tuned (test): t08 cited `.../esco/skill/106f79e4...`, which is the *occupation* "software tester" with
the wrong path, and named W3Schools; both survived the repair turn. Same failure kinds as Lesson 19/20.

## 5. Check questions

1. Why did only some changed cards change their *searchable content*, and others only their order?
2. Why sort alphabetically instead of keeping "the order ESCO gave us"?
3. The agent scored 9 then 8 with almost the same data. What would you need to say the fix caused the drop?
4. What does `try_shuffle.py` protect against that a one-off comparison with a fresh clone does not?

## 6. Undo

`git revert` the commit, then `uv run pathway-atlas build-cards && uv run pathway-atlas index`.
