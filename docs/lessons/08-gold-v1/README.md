# Lesson 8: A held-out test set (gold set v1) (2026-12-09)

Goal: check whether everything tuned in Lessons 3-7 still works on questions it has never seen.
The working rules are in `docs/knowledge/evaluation-protocol.md`.

---

## 1. Terms

- **Dev set** (development set): questions you look at while building and tuning. Ours: `eval/gold_v0.yaml`.
- **Test set** (held-out set): questions kept aside and only used to *measure*. Ours: `eval/gold_v1.yaml`.
- **Overfitting**: a setting that is great on the questions it was tuned on, but not on new ones.
- **Generalises**: the improvement survives on the test set.
- **Slice**: a subset of the questions scored separately. The scorer now prints `lang:bn` for Bangla.

## 2. What v1 contains (33 synthetic questions)

12 skill lookups (C#/.NET, Figma, Node/TypeScript, Spark/Airflow, Burp/Metasploit, Windows Server/AD, Swift,
WordPress/SEO, PyTorch, Terraform/Ansible, technical English, MongoDB), 6 occupation questions, 9 English
postings (Laravel, Flutter, garments-factory IT executive, ML engineer, bank SOC analyst, fintech BA, Oracle
DBA, frontend, Java), and 6 Bangla questions (one is a mixed Bangla/English posting).
Right answers were picked from card titles before any search ran.

## 3. Results

Retrieval (bge-m3, same settings as before, nothing re-tuned):

| setting | v0 hit@1 | v1 hit@1 | v1 MRR | v1 recall@10 | v1 postings recall@10 |
|---|---|---|---|---|---|
| dense | 0.86 | 0.73 | 0.83 | 0.78 | 0.60 |
| hybrid, untuned (1:1, no title boost) | 0.71 | 0.76 | 0.83 | 0.80 | 0.74 |
| hybrid, chosen (1:0.3, title+2) | 0.86 | 0.79 | 0.86 | 0.81 | 0.70 |
| hybrid + kind filter | 0.89 | **0.94** | **0.96** | **0.86** | - |
| hybrid + kind filter + rerank 10 | 0.93 | 0.94 | 0.96 | 0.86 | - |

Embedding check, Bangla slice (6 questions): bge-m3 hit@1 0.67, nomic-embed-text 0.00.

Cited answers (qwen3.6:35b): v1 0 invalid citations, 1-2% uncited sentences, 94% cite a gold card
(v0: 100%), 0.9 s per answer.

## 4. What we learned

- **Confirmed**: bge-m3 (Bangla), hybrid beats dense, the kind filter is the biggest win (0.94 on unseen
  questions), and the reranker adds nothing once the filter is on (toggle, off by default).
- **Partly overfitted**: the exact RRF weight. On v1, weights 0.3 / 0.5 / 1.0 tie on hit@1, and the less-tuned ones
  find more posting cards. We keep 0.3 (rule: don't tune on the test set). Weight 0.5 is the candidate to re-check
  when the dev set grows.
- **v1 questions are harder** (dense 0.86 -> 0.73). New tools and BD posting styles show up that v0 never
  covered. That's normal, and exactly why a test set exists.
- **Bug found by reading answers**: 2 of 6 Bangla questions were answered in English. Fix: one prompt rule
  ("answer in the language of the question; keep skill/tool/job names as in the sources"). After the fix, all 6
  are answered in Bangla, and v0/v1 citation numbers are unchanged. This is a requirement fix, not score tuning.
- **Honest gaps work**: the Flutter/Dart/Firebase posting got "not covered by the sources" for what the
  corpus lacks, plus cited Android/mobile developer cards for what it has.

## 5. Commands

```bash
uv run pathway-atlas eval-retrieval --gold eval/gold_v1.yaml -m bge-m3 --backend qdrant --mode hybrid [--oracle-kind]
uv run pathway-atlas eval-answers --gold eval/gold_v1.yaml
uv run python docs/lessons/05-hybrid/sweep.py eval/gold_v1.yaml   # temporary sweep__ collections; main index untouched
uv run python docs/lessons/06-rerank/sweep.py eval/gold_v1.yaml --short
```

## 6. Check questions (answer in chat)

1. Why can't we keep tuning settings on v1 and still call it a test set?
2. On v1, weight 0.5 found more posting cards than our chosen 0.3. Why don't we switch right now?
3. Dense hit@1 dropped from 0.86 (v0) to 0.73 (v1). Does that mean dense search got worse? What does it mean?
4. Fixing the Bangla answer language used what we saw in v1 answers. Why is that still acceptable?
