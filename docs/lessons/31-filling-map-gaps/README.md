# Lesson 31: Filling gaps in the skill map (2026-12-11)

Goal: a posting asks for Kotlin and Android Studio, and our map had neither (eval-prep case p05 failed).

---

## 1. Terms

- **Card**: one short entry (job, skill or tool) built from a source. Search returns cards; answers cite them.
- **Filter**: ingest keeps only O*NET tools flagged "Hot Technology" or "In Demand" (216 of 1,358 for computer
  jobs). That keeps out ~1,100 obscure products, but also drops some real posting skills.
- **Allowlist**: a short hand-picked list that lets named items past a filter. The card is still O*NET data,
  so the citation stays honest.
- **Hand-written card**: our own short text for a skill no source has, labeled `hand-written` everywhere and
  `reviewed_by: claude-draft` until the owner approves it (same rule as the hand-written prerequisite edges).

## 2. What we found (tiny experiment)

Kotlin, React Native, React Redux, Xcode: in O*NET, but dropped by the filter -> allowlist
(`data/cards/onet_extra_tools.yaml`). Android Studio, Firebase, Flutter, Laravel: not in O*NET or our ESCO slice
-> hand-written cards (`data/cards/hand_written.yaml`, url = official docs, checked 200).

## 3. Rules that keep it honest

- A hand-written card **describes** a tool; it is never evidence that a job needs it. `get_prep_material`
  gives no importance and no fact for it. Only ESCO/O*NET can say "essential" or "in demand".
- An allowlisted tool says only what O*NET says: "listed (not flagged in demand) for ...".
- A typo in the allowlist stops `build-cards` (otherwise the tool would silently vanish).

## 4. Result

8 cards added, 0 removed, 0 existing texts changed (so cached embeddings were reused). eval-prep 7/8 -> 8/8.
Agent dev/test not re-run yet: wait for the CUDA backend (Lesson 30).

## 4b. Part 2 (same day): edges, more drafts, per-item review

- Owner approved the 4 cards (reviewed_by: owner). Added Dart (Flutter's language) and FastAPI, Flask, Next.js,
  Tailwind CSS as hand-written cards with a **per-card** `reviewed_by: claude-draft`, so drafts sit next to
  approved cards without downgrading them. Same for edges: 12 new draft edges in data/graph/prerequisites.yaml
  (e.g. Kotlin -> Android Studio, Dart -> Flutter, PHP -> Laravel, React -> React Native/Redux/Next.js).
- learning_path now orders an Android posting: programming -> Kotlin -> Android Studio (Firebase has no edge on
  purpose: no real prerequisite). eval-prep still 8/8. 970 cards, 44 hand-written edges.
- ruff added as a dev dependency (`uv run ruff check src`). Its 28 findings are older style issues; the two
  bug-shaped ones (ISC004, B023) were checked and are false alarms. Not mass-fixed (churn, no behaviour change).

## 5. Undo

Revert the commit, then `uv run pathway-atlas build-cards && uv run pathway-atlas index && uv run pathway-atlas build-graph`.

## Check questions

1. Why not drop the O*NET filter and keep all 1,358 tools?
2. Why does `get_prep_material` say nothing about importance for Android Studio?
3. What should happen before `reviewed_by` changes from `claude-draft` to `owner`?
4. Why is there no edge into Firebase?
