# Lesson 32: Catching resources named from memory (2026-12-11)

Goal: the agent passes every eval check, yet some answers recommend sites (Kaggle, Scrimba) that no tool
returned. The model named them from memory. Can code catch that, like it catches invented urls?

---

## 1. Terms

- **Faithfulness**: an answer says only what its sources (here: tool results) support. Citations are one part;
  naming a resource the tools never returned breaks it even without a url.
- **Precision / recall**: of the things a check flags, how many are real problems (precision); of the real
  problems, how many it flags (recall). A noisy check (low precision) gets ignored.
- **Open vocabulary**: urls are exact strings we can look up; names are free text, so "is this a site?" has no
  simple mechanical answer.

## 2. Throwaway experiment (scratch only, not committed)

Ran the agent on d01, d08, d11, d12, d15 and saved answer + tool texts.
1. "Every capitalized name not in any tool result": 11-42 hits per answer, almost all noise (headings like
   "Next Steps", sentence starts, topic words like JOIN, Widgets).
2. Same, only on lines with resource words (course, tutorial, docs, practise...), sentence starts skipped: quieter,
   still flagged JOIN/HAVING/"Weather app", and missed "Kaggle" (no cue word on that line).
3. A fixed list of well-known learning sites, flagged if named but in no tool result: exactly the real cases
   (Kaggle in d11, YouTube in d15), no false alarms. High precision, limited recall (only listed sites).

## 3. What we built

- `agent.KNOWN_SITES` (our own list) + `unsourced_names(answer, tool_texts)`: rule-based, no LLM. Word-boundary,
  case-insensitive. Plain English words (Medium) and RED names (own check) are not on the list.
- `run()` returns `unsourced_names`; `eval-agent` records it per row and prints "naming unsourced sites N".
- MEASURED ONLY: not a pass/fail check and nothing is removed (these sites are not RED). That keeps the dev 16 /
  test 10 baseline comparable. Tests: tests/test_unsourced_names.py (synthetic).

## 4. First numbers (fresh loads, --repeat 3)

dev 16,16,16; test 10,10,10 (unchanged). Unsourced sites: dev 6 of 48 answers, always d08 (Scrimba,
freeCodeCamp, MDN) and d11 (Kaggle, YouTube); test 0.

## 5. Then: repair (same session)

The first draft's unsourced names join the existing single repair turn ("remove them; name only resources from a
tool result"). Code never deletes them (they are not RED). Fresh loads, --repeat 3: dev 16,16,16, test 10,10,10;
answers naming unsourced sites dev 6 -> 3 of 48, test 0. The 3 left are all d15 saying "the tools do not cover
... YouTube channels": a mention, not a recommendation (a known false alarm of a name list).

## 6. Undo

`git revert` the commit. No new dependencies, no data changes.

## Check questions

1. Why is a url check easy to make mechanical, and a "named resource" check hard?
2. Why did we count the names instead of failing the case?
3. What does the list miss, and how would you notice?
