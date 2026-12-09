# Lesson 11: Long postings, gold v2, and a pre-registered test (2026-12-09)

Goal: settle the question Lesson 10 left open. Does splitting a job posting into requirements help when the
posting is long, the way real ads are? This time the decision rule was written down before any measurement.

Run from the repo root. Needs Qdrant (index built) and Ollama with `bge-m3`.

---

## 1. Terms

- **Pre-registration**: write down *before* measuring what you will compare, which metric decides, and what
  result leads to what decision. Afterwards you can't move the goalposts. Ours is in `docs/DECISIONS.md`
  ("PRE-REGISTERED", 2026-12-09). Lesson 10 skipped this step. This lesson fixes that.
- **Code freeze**: after tuning on dev, commit the code *before* the test run (commit `ea967da`). The git history
  then proves the test result couldn't have shaped the code.
- **Primary vs secondary metric**: the primary metric makes the decision. Secondary metrics are reported and can
  block a stronger claim, but they can't rescue a failed primary.
- **Coverage (equal-budget recall)**: of all the cards a posting really needs, how many appear anywhere in the
  output, compared with whole-posting search given the same number of cards. This is the measure that matters for
  a gap analysis, which walks through all requirements rather than only the top 1.
- **Sticky set-aside**: inside one line, once a piece is set aside (degree, years, salary), the rest of that line
  is set aside too. So "Graduate in CSE, Statistics or a related subject" goes entirely, while "CCNA preferred,
  routing and switching, 2 years experience" keeps its skills.

## 2. The data

- **Dev**: 8 long postings added to `eval/gold_v0.yaml` as `type: long_posting` (.NET, sysadmin, data engineer,
  SQA automation, UI/UX, iOS, a paragraph-only hardware/network ad, a mixed Bangla-English MIS ad).
- **Test**: `eval/gold_v2.yaml`, 10 new long postings (MERN, DevOps, bank security, DBA, Go, AI/LLM, BI, a
  paragraph-only WordPress ad, IT project manager, a Bangla computer-operator ad). Measured once.
- All are synthetic, 10-20 lines, BD-style sections (Educational/Experience/Additional Requirements, salary,
  benefits, deadline). Right answers were judged from card titles before any search, 9-20 per posting.
- Order: decision rule, then dev cases, then test cases, all written before the first long-posting search.
- Known limit: the same person (Claude) wrote the test set and the splitter rules, so they *know* the test
  text. Mitigation: rules were added only for patterns seen in dev misses (e.g. "office time" and "about us"
  appear only in v2 and were deliberately not added).

## 3. Dev: what the misses taught (bug fixes allowed by the pre-registration)

`compare.py --type long_posting --show` printed the requirements the splitter produced. Bugs found:

| bug | example | fix |
|---|---|---|
| section headers searched | "Job Responsibilities", "দায়িত্বসমূহ" | `HEADER` pattern |
| commas inside numbers split | "Tk 60,000" became "Tk 60", "000" | no split on `,` before a digit |
| "office" set aside skills | "set up Windows and Microsoft Office" | removed "office" |
| half-set-aside lines | "Statistics or a related subject" searched | two split levels + sticky set-aside |
| Bangla logistics searched | "২-৩ বছরের অভিজ্ঞতা" (2-3 years experience) | Bangla words (graduate, year, experience, salary, ...) |
| ".NET Developer" became "NET Developer" | | keep a leading "." |

The splitter output went from 51 to 38 cards per posting on average, with less noise.

## 4. Results

A = whole-posting search. B = split + round-robin ranking. C = everything `analyze_job_requirements` returns.

| | dev (8) | **test v2 (10)** |
|---|---|---|
| C vs A equal-budget recall (**primary**) | 0.57 -> 0.78 | **0.60 -> 0.73** |
| B vs A equal-budget recall | 0.54 -> 0.74 | 0.56 -> 0.70 |
| B vs A recall@10 | 0.27 -> 0.35 | 0.28 -> 0.33 |
| B vs A MRR | 0.77 -> 0.77 | 0.74 -> 0.63 |

Short postings (v0, 6) are unchanged by the fixes: C 0.85 -> 0.82, B recall@10 0.70 -> 0.77.

Decision by the pre-registered rule:
- C beats A by 0.13 (>= 0.10) on v2, and dev agrees. **Phase 5 gap analysis uses the per-requirement breakdown as
  its main input.**
- B's MRR drops by 0.11 (> 0.05). **`matches` stays the whole-posting ranking.** No round-robin ranking.

So the two lessons together say: splitting finds *more* of what a long posting asks for, but it doesn't
*rank* better. Use each output for what it's good at.

Lesson 10's v1 result (split ranking worse on short postings) still holds. Short postings gain nothing from
splitting.

## 5. Not fixed (seen in v2, so not tuned on)

- The Bangla v2 posting is the only one where C lost (0.58 -> 0.42). The Bangla set-aside words came from a single
  dev posting. Candidate for the next dev set: more Bangla/mixed long postings.
- Intro sentences ("We need a creative UI/UX Designer for ...") are still searched as requirements. They're
  harmless but noisy.

## 6. Commands

```bash
uv run python docs/lessons/10-job-requirements/compare.py --type long_posting [--show]            # dev
uv run python docs/lessons/10-job-requirements/compare.py eval/gold_v2.yaml --type long_posting   # test (once!)
```

## 7. Check questions (answer in chat)

1. Why did we commit the code *before* running v2, and what would be lost if we hadn't?
2. B finds more right cards than A but has a lower MRR. Explain how both can be true.
3. Why is "coverage" the right metric for a gap analysis, but MRR the right one for a "top answer"?
4. The Bangla v2 posting got worse. Why don't we add Bangla words for "age" and "notice" right now?
5. Who wrote the test set, and why is that a weakness? What would make the test fairer?
