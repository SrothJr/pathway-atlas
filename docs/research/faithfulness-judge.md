# Research: faithfulness grading for the agent eval (Phase 6)

Accessed 2026-12-16. Research note only: nothing here has been run on our data yet. Numbers below are the
sources' own claims, not our measurements.

## 1. Terms (for a beginner)

- **Faithfulness (also called groundedness).** An answer is faithful when every claim in it is backed by the
  text the agent actually got from its tools. It is not the same as *correct*: a claim can be true in the
  world and still unfaithful (the model knew it from memory, no tool said it).
- **Claim (statement).** One short fact taken from the answer, e.g. "Django needs SQL first in this graph".
- **Claim decomposition.** Step 1 of most methods: split the answer into claims (an LLM does it, or plain
  sentence splitting).
- **Verification.** Step 2: for each claim, ask "does this source text support it? yes/no".
  Score = supported claims / all claims (RAGAS and DeepEval both use this formula).
- **NLI (natural language inference).** A small classifier that reads (premise, hypothesis) and says whether the
  premise supports the hypothesis. HHEM and MiniCheck are NLI-style checkers trained for this exact job.
- **LLM-as-a-judge.** A language model, given a rubric, grades another model's output.
- **Citation faithfulness.** Stricter variant: the claim must be supported by *the source it cites*, not just by
  any tool result. Our answers cite a URL per bullet, so we can check this.
- **Agreement / Cohen's kappa.** How often the judge and a human give the same label. Kappa corrects for luck:
  if 90% of claims are supported, a judge that always says "supported" gets 90% agreement but kappa 0.

## 2. What our eval does today (from the code)

`src/pathway_atlas/eval/agent.py` scores 8 mechanical checks (`tool`, `cited`, `no_unknown`, `label`, `no_red`,
`mention`, `decline`, `finished`). `no_unknown` and `unsourced_names` already catch invented URLs and invented
source names, but nothing checks whether a sentence's *content* is in the cited source
(docs/eval-report.md section 5 says so).

Gap that matters for any option below: each saved row keeps `answer` and the tool *names*, and `run()` returns
`steps` as `{tool, arguments, is_error, chars, seconds}`. The tool result text (`tool_texts` inside `run()`) is
not returned or saved. A judge needs that text, so step 1 is to return `tool_texts` from `run()` and save it
in the row (the dev cache is gitignored data, so size is not a repo problem).

Reusable pieces: `interview.json_chat()` (Ollama call with a JSON schema, temperature 0, no thinking) and the
`eval-grader` pattern (`eval/grader_gold.yaml`: 10 synthetic clear-cut cases with a human verdict, written
before any run, scored by `eval-grader`).

## 3. Options

| option | how it judges | license | fully local with Ollama? | extra deps | cost per answer (local) |
|---|---|---|---|---|---|
| **Own judge, ~60 lines** (RAGAS recipe re-implemented) | LLM extracts claims, then LLM says yes/no per claim with a short reason | ours | yes, via existing `json_chat` | none | 2 LLM calls (extract + verify all claims in one JSON reply) or 1+N; estimate tens of seconds on the 35B model, unmeasured |
| RAGAS `Faithfulness` | same 2 steps, LLM | Apache-2.0 | docs examples use OpenAI; a local model needs an adapter (not confirmed for Ollama on the metric page) | `ragas` + its LLM wrapper stack | same calls as above, plus framework prompts we do not control |
| RAGAS `FaithfulnesswithHHEM` | LLM extracts claims, HHEM model verifies | Apache-2.0 (lib and HHEM) | extraction via LLM; HHEM runs in Python, not Ollama | `ragas`, `transformers`, `torch` | 1 LLM call + about 1.5 s per 2k-token pair on CPU (HHEM card) |
| DeepEval `FaithfulnessMetric` | LLM extracts claims and "truths", verdict per claim; `strict_mode`, `include_reason` | Apache-2.0 | via a custom `DeepEvalBaseLLM` subclass | `deepeval` (large, pulls telemetry/cloud features) | 3+ LLM calls |
| DeepEval G-Eval | your own rubric, CoT, one score | Apache-2.0 | same as above | `deepeval` | 1-2 calls; one score per answer, no per-claim detail |
| TruLens groundedness | LLM checks each sentence against the source, with reasons | MIT | has an Ollama/LiteLLM provider | `trulens` + provider pkg | about 1 call per sentence or one batched call; exact prompt/scale not confirmed in docs |
| Vectara HHEM-2.1-Open alone | NLI-style: (source, sentence) -> 0..1 | Apache-2.0, ~0.1B (flan-t5-base) | no Ollama; CPU, <600 MB RAM | `transformers`, `torch` | ~1.5 s per 2k-token pair on CPU; no GPU needed |
| MiniCheck (Flan-T5-Large 770M etc.) | sentence-level checker | repo Apache-2.0; checkpoint licenses not stated on repo page | no Ollama; Python | `minicheck`, `torch` | small; paper claims GPT-4-level on LLM-AggreFact at 400x lower cost |
| Bespoke-MiniCheck-7B | `Document: ... Claim: ...` -> `Yes`/`No` | **CC BY-NC 4.0** (non-commercial) | **yes**, `ollama pull bespoke-minicheck` (4.7 GB, 32K context) | none beyond Ollama | 1 short call per claim; needs claim splitting first |

Notes on reliability (why we must validate whatever we pick):
- Zheng et al. 2023 (MT-Bench): strong judges reach over 80% agreement with humans, about the human-human level,
  but show **position bias**, **verbosity bias** (prefer longer answers) and **self-enhancement bias** (prefer their
  own outputs). Position bias matters for A-vs-B judging; for us (one answer, yes/no per claim) verbosity and
  self-preference matter more: judging `qwen3.6:35b` answers with `qwen3.6:35b` is the self-preference case.
- Thakur et al. 2024 (Judging the Judges): only the largest judges align reasonably with humans, judges tend to be
  **lenient**, and percent agreement alone hides big disagreements: use a chance-corrected measure.
- RAGAS paper (Es et al. 2023): the claim-split + verify recipe agreed with human annotators 0.95 (pairwise
  accuracy on WikiEval), far above asking for one overall score (0.54-0.72). Lesson: per-claim yes/no beats a
  single 1-10 score.
- G-Eval (Liu et al. 2023): LLM evaluators may favour LLM-written text; Spearman 0.514 with humans on summaries.
- HHEM / MiniCheck: NLI checkers judge one sentence at a time; they are strict about wording and know nothing about
  our domain, so paraphrases like "prerequisite in this graph" may confuse them.

## 4. Recommendation for this repo

**Smallest first step (one session):** our own judge, no new dependency.
1. Return `tool_texts` from `agent.run()` and save it in each eval row (also lets the judge run later on cached
   rows without re-running the agent).
   *Done in Session 26: `run()` returns `tool_texts` (after the cut, one per step) and each eval row saves it.*
2. New module `src/pathway_atlas/eval/faithful.py`: one `json_chat` call with schema
   `{claims: [{text, cited_url, verdict: supported|unsupported|unclear, evidence}]}`. Prompt: split the answer
   into factual claims (skip greetings, the AI-generated label, generic study advice); for each, quote the
   evidence from the tool text of the cited URL (fall back to all tool text if no URL), else `unsupported`.
   Asking for a quoted `evidence` string lets code check the quote really appears in the tool text, which
   catches judge hallucination cheaply.
3. Score per answer = supported / (supported + unsupported); `unclear` counted separately (this is the
   "borderline" bucket the backlog mentions; report it, do not hide it).

**Validate the judge before trusting it (mirror `eval/grader_gold.yaml`):**
- `eval/faithfulness_gold.yaml`, split `dev`, labelled SYNTHETIC: about 30 (claim, source text) pairs written by
  hand before any judge run. Mix: clear supported, clear unsupported (planted: wrong number, wrong prerequisite,
  skill not in the card, real-world-true but not in the source), and a few marked `borderline` that are reported
  but not scored, as with the grader gold set. Take source texts from tool cards in our own synthetic/licensed
  data, never from test-set answers.
- Metrics: agreement, Cohen's kappa, and above all **recall on unsupported** (does it catch the bad claims?).
  Run 3 times like `eval-grader`; report the spread.
- Owner spot checks on real DEV answers: after each judge run, the owner reads every `unsupported` claim and a
  random 10 `supported` claims, and marks judge right/wrong in a small file. That gives a leniency estimate the
  gold set cannot.
- If the 35B judge is lenient or self-preferring, try `bespoke-minicheck` as the verifier for step 2 only (it is
  built for exactly this yes/no; local via Ollama). Note its CC BY-NC license: fine for a non-commercial eval,
  not for a product; we would not redistribute it. HHEM (Apache-2.0) is the license-clean fallback but needs
  torch, so it would go in an optional dependency group.

**How it plugs in (off by default):**
- `eval-agent --judge [MODEL]`: when set, after the mechanical checks, run the judge and add a `faithful` value
  (fraction) and the claim list to each row. Not part of `passed` at first: show it as a separate column until
  the judge is validated. Default off, so CI and normal runs stay LLM-judge-free.
- A separate `eval-judge --gold eval/faithfulness_gold.yaml` command, like `eval-grader`, scores the judge itself.
- Judge lives in `eval/`, never in the MCP tools (CLAUDE.md: MCP tools work without a server-side LLM).
- Only judge DEV answers while developing; run on a held-out set once, after the judge design is frozen.
- Do not run it while the GPU is busy with other measurements; unload between agent and judge if they are
  different models (`eval.agent.unload`).

**Undo:** remove `--judge`, the new module and the gold file; the extra `tool_texts` field in rows is harmless.

## 5. Sources (all accessed 2026-12-16)

- RAGAS faithfulness metric docs: https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/
- Es et al., "Ragas: Automated Evaluation of Retrieval Augmented Generation" (2023): https://arxiv.org/abs/2309.15217
  (Table 1 read from https://arxiv.org/html/2309.15217v2)
- RAGAS repo (Apache-2.0): https://github.com/explodinggradients/ragas
- DeepEval faithfulness metric: https://deepeval.com/docs/metrics-faithfulness
- DeepEval custom LLMs guide: https://deepeval.com/guides/guides-using-custom-llms
- DeepEval repo (Apache-2.0): https://github.com/confident-ai/deepeval
- Liu et al., "G-Eval: NLG Evaluation using GPT-4 with Better Human Alignment" (2023): https://arxiv.org/abs/2303.16634
- TruLens stock feedback functions: https://www.trulens.org/component_guides/evaluation/feedback_implementations/stock/
- TruLens groundedness benchmark: https://trulens.org/trulens_eval/evaluation/feedback_evaluations/groundedness_benchmark/
- TruLens repo (MIT): https://github.com/truera/trulens
- Vectara HHEM-2.1-Open model card: https://huggingface.co/vectara/hallucination_evaluation_model
- Tang, Laban, Durrett, "MiniCheck" (EMNLP 2024): https://arxiv.org/abs/2404.10774
- MiniCheck repo (Apache-2.0): https://github.com/Liyan06/MiniCheck
- Bespoke-MiniCheck-7B card (CC BY-NC 4.0): https://huggingface.co/bespokelabs/Bespoke-MiniCheck-7B
- Ollama bespoke-minicheck: https://ollama.com/library/bespoke-minicheck
- Zheng et al., "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena" (2023): https://arxiv.org/abs/2306.05685
- Thakur et al., "Judging the Judges" (2024): https://arxiv.org/abs/2406.12624

Not verified here (check before relying on it): whether RAGAS and DeepEval have first-class Ollama support in
their current versions; TruLens's exact groundedness prompt and score scale; licenses of the small MiniCheck
checkpoints; any timing on our hardware.
