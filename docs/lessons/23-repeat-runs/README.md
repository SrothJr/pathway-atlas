# Lesson 23: Measuring a noisy agent (`eval-agent --repeat`) (2026-12-10)

Goal: Lesson 21 showed that two agent runs on identical data can fail different checks. One number per run can't
tell a real improvement from luck. Run each case several times and look at rates and spread.

```bash
uv run pathway-atlas eval-agent --repeat 3                                   # dev, ~2.5 min
uv run pathway-atlas eval-agent --gold eval/agent_gold_test.yaml --repeat 3  # test (measure only)
```

---

## 1. Terms

- **Non-determinism**: same input, different output. Temperature 0 picks the most likely token, but GPU math in
  batches is not bit-exact, so a near-tie can flip, and one different word early on changes the whole answer.
- **Pass rate**: how often a case passed out of N runs (2/3).
- **Flaky case**: passes sometimes, fails sometimes. **Always pass / always fail**: stable either way.
  A stable failure is a real problem to fix. A flaky one is a problem the model only *sometimes* avoids.
- **Spread**: the lowest and highest run totals. If two versions' spreads overlap, a single run of each can
  "show" either one winning.
- **Decision rule**: written down *before* comparing, so the result can't bend the rule (evaluation-protocol.md).

## 2. What `--repeat N` prints

Per check: passes summed over runs. CASES: mean, every run's total, min and max. Then cases grouped as always
pass / flaky / always fail, with how often each check failed. All runs go to the jsonl, with a `run` field.
`--repeat 1` (the default) prints the same summary as before.

## 3. First measurements (current agent, prompt v3 + RED guard, sorted cards)

| split | runs | always pass | flaky | always fail |
|---|---|---|---|---|
| dev | 8, 8, 8 | 8 | 0 | d02 (no_red 3x), d08 (tool 3x) |
| test | 6, 8, 8 | 6 | t02 2/3, t03 1/3, t08 1/3 | t09 (no_unknown 3x) |

Lessons:
- **Test varied 6-8 inside one session.** Sessions 8-10 reported single test runs of 8, 7 and 7. All of them fit
  inside this spread, so none of those differences meant anything on their own.
- **Dev was stable this time (8, 8, 8)**, while earlier sessions saw d02 pass and fail. Noise also comes from
  *between* sessions (model reloads, other load on the GPU). Compare versions in the same session.
- **d02 always fails no_red although the repair turn runs**: the rewrite keeps "W3Schools SQL Tutorial". The guard
  *detects* reliably but one polite request doesn't *fix* reliably. Candidate (dev): remove the RED line in code,
  or a stricter repair message, then compare with `--repeat 3` and the decision rule.
- **Stable failures are the cheapest wins**: d08 (titled posting -> wrong tool) and d02 fail every time, so a fix
  shows up clearly. Flaky cases need more runs to judge.

## 4. Check questions

1. Version A scored 8 once, version B 7 once. What would you run before choosing?
2. Why group cases into always pass / flaky / always fail instead of only showing the mean?
3. Why should both versions be measured in the same session?
4. With 3 runs, the decision rule calls most changes a tie. Is that a bug or a feature?

## 5. Undo

`git revert` the commit. No new dependencies.
