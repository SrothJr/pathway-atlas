# Lesson 29: Mock interview, a workflow with a conversation loop (2026-12-10)

Goal: job prep mode part 2: the agent asks a question per gap skill, the user answers, the agent gives feedback.

---

## 1. Terms

- **Conversation loop**: code keeps the state (skill, question number, answers) and calls the model once per
  step. The model never decides what happens next; `skip` / `quit` are handled by code.
- **Role prompt**: the same model with different instructions. Here two roles: *interviewer* (writes one question)
  and *grader* (judges one answer). Separate calls keep each job small and testable.
- **Structured output**: Ollama's `format` takes a JSON schema; the reply always matches it, e.g.
  `{"verdict": "good"|"partial"|"wrong"|"no answer", "feedback", "better_answer"}`. No free-text parsing.

## 2. Experiment first

One Docker question, three answers (good / vague / "containers have their own kernel"): the grader gave
good / partial / wrong with specific feedback, and named the kernel mistake.

## 3. The code (src/pathway_atlas/interview.py)

```
prep_mode.gather(posting, known)   -> gap skills in learning order + cited facts (MCP tools, no chat model)
per skill (max --skills 3), per question (max --questions 2):
  interviewer(skill, definition, job, already_asked)  -> {"question"}      (basic first, then harder)
  ask the user                                         -> answer | skip | quit | empty (= no answer, no model call)
  grader(skill, definition, question, answer)          -> {"verdict", "feedback", "better_answer"}
  guard: lines with urls / RED names dropped
summary (code-written): verdicts per skill; cited practice links for skills not answered "good"
```

`interview(posting, known, ask, say)`: I/O is passed in, so the loop runs the same in a terminal or with scripted
answers. `prep` now uses the same `gather()` step.

## 4. Measured

- `eval-grader` (eval/grader_gold.yaml, 10 synthetic clear-cut cases, written before any run): 10/10 on 3
  fresh-load runs. Limit: clear-cut only; borderline good-vs-partial is not measured (LLM judge / human labels,
  Phase 6).
- Scripted end-to-end run: off-target answer -> partial (credited, said what the question wanted), "I don't
  know" -> no answer, wrong kernel claim -> wrong, skip and quit work, summary lists cited links.

## 5. Undo

`git revert` the commit; `interview.py` is new, `prep_mode.py` gained `gather()` (prep output unchanged).

## 6. Check questions

1. Why are interviewer and grader separate calls instead of one chat that does both?
2. What does structured output remove from the code, and what can it not guarantee?
3. Why is 10/10 on this grader gold set weak evidence that the grader is good?
