# Lesson 28: The model's state is part of the experiment (2026-12-10)

Goal: find out why agent dev fell from 15 to 12-13 with code that did not touch the failing case.

---

## 1. Terms

- **Model load**: Ollama reads the model into GPU memory on first use and keeps it for a few minutes
  (`keep_alive`), then unloads it. `keep_alive: 0` unloads now.
- **Warm model**: a model that has already served other requests. It keeps state between requests (e.g. the
  prompt cache: the processed start of the last prompt is reused if the next prompt starts the same way).
- **Confounder**: something that changed together with what you meant to test, so you can't tell which one
  caused the result.

## 2. The investigation (each guess was tested, two were wrong)

1. "Our change broke it": no. d04 calls only compare_occupations, which the change did not touch, and d04 failed
   with the change stashed too.
2. "Ollama auto-updated (0.40.13 -> 0.40.21 at 20:45)": not the cause. The full dev set on 0.40.21 gave
   15,15,15, the same as before the update.
3. "The case before d04 matters": not reproducible (d04 passed after d03, d12, d16 and alone).
4. **Model state**: every d04 failure was during the load that started 20:51; every pass came after the reload
   at 21:10 (Ollama's server.log has the load times, the eval files have the run times). Same code, digest,
   settings, all layers on GPU, same context size.

## 3. Fix in the eval (src/pathway_atlas/eval/agent.py)

- `unload(model)` before every `--repeat` run: each run starts on a fresh load. Result: 5 identical runs on dev
  (15) and test (8). The instrument is now reproducible.
- `runtime(model)`: Ollama version + model digest in the header and in every jsonl row.
- The `named` A/B from Lesson 27 was done inside one load, so it is still a fair comparison.
- Earlier results measured on warm loads (docstring sensitivity, L25/L26 rejections) may contain load noise.
  Not re-run; re-measure if one of those decisions comes up again.

## 4. Also this lesson: `eval-prep`

`eval/prep_gold.yaml` (8 synthetic postings, written before any run) scores `prep`'s skill picking without a chat
model: 7/8, target recall 25/27, 0 forbidden picks, 2/2 uncovered lines reported. p05 fails because Kotlin and
Android Studio are not in the map at all (data gap, kept as a failing case on purpose).

## 5. Undo

`git revert` the commit. Without `unload`, `--repeat` goes back to measuring one warm load N times.

## 6. Check questions

1. Why did three repeats inside one load always agree, and why is that not evidence the agent is stable?
2. Which two pieces of evidence ruled out the Ollama update as the cause?
3. Why is the d12 `named` A/B from Lesson 27 still valid, but the Lesson 25 docstring result is now uncertain?
