# Status log (newest first)

## Session 26 (2026-12-17): step limit fixed; tracing + tool_texts by subagents (worktrees, merged)
Done:
- Subagents in git worktrees (no GPU), reviewed + merged: (A) run() returns tool_texts, eval rows save them
  (faithfulness step 1); (B) optional OTel tracing: src/pathway_atlas/tracing.py, `tracing` extra, spans
  invoke_agent / chat / execute_tool / repair, off unless ATLAS_TRACING=1, docs/knowledge/tracing.md, Phoenix
  commented out in compose.yaml (tag version-23.0.0 checked on Docker Hub). 50 tests.
- Dev v0.7 baseline 25/28 (d02; d24 step limit like w09; d26 no citation like w03); merged code (tracing off)
  gave 25/28 again. MAX_STEPS 8 -> 12: dev 26/28, v3 8 -> 9 (w03 left), old test 9 (t03).
Undo: revert 15f1db8 (MAX_STEPS); tracing/tool_texts: revert merge 0245d04 and 7d61c42.
Next (backlog, in order; one per session):
1. Readiness answers with no citation (dev d26; v3 w03, old t03): look at d26's answers/trace, fix on dev, then
   measure v3 + old test once.
2. Faithfulness judge step 2: synthetic eval/faithfulness_gold.yaml + judge, validated before any real use
   (docs/research/faithfulness-judge.md section 4).
3. First real trace: owner uncomments Phoenix, `uv sync --extra tracing`, ATLAS_TRACING=1; measure latency per
   span on a dev run (needs the GPU; Phoenix RAM not documented, check it).
4. Later: LangGraph version on the same gold set; hosted read-only MCP; fetch-on-demand; Bangla layer;
   14 official-doc urls that block automated checks (list in Session 22); d02 (handled by the url safety net).
Housekeeping: CI Node 20 deprecation warnings. Agent worktrees merged and removed.
How to start next session: `curl -s localhost:11434/api/version` (0.40.22 = same baseline: dev 26/28, v3 9/10,
  old test 9/10). Parallel work pattern that worked: eval runs only in the main session, one at a time (one GPU;
  model state matters); subagents do GPU-free code in git worktrees (no Ollama, no evals), and the main session
  reviews, merges, then re-runs dev to confirm nothing changed.
Open decisions: none.

## Session 25 (2026-12-17): citation ids tried and reverted; research + dev cases by subagents
Done:
- Subagents (parallel; no GPU, no commits): docs/research/faithfulness-judge.md (claim-level judge with checked
  quotes, validated on a synthetic gold set first; blocker: run() does not return tool_texts, so eval rows cannot
  be judged yet), docs/research/tracing-options.md (OTel API spans in agent.py, off by default via ATLAS_TRACING=1;
  Phoenix as the viewer; Langfuse self-host too heavy, 7 containers / 16 GiB), dev v0.7 d23-d28 drafted
  (reviewed by Claude, committed before any run).
- Citation ids (backlog 1, d02): dev 19/22, then 20/22 (d02 fixed; d15, d16 fail: the model no longer knows what a
  source is and writes official-doc urls from memory), then 19/22 with the domain shown. Baseline 21/22, so
  owner chose: revert and record (eval-report, evaluation-protocol, DECISIONS). Held-out not run.
Next (backlog, in order; one per session):
1. Step limit on long postings (v3 w09): run dev v0.7 (28 cases) to see whether d23-d25 reproduce it, then fix on
   dev (ideas: one get_prep_material call with several skills, or a higher step limit) and measure v3 + old test.
   New baseline first: dev v0.7 has never been run.
2. Readiness answers with no citation (v3 w03, old t03): d26-d28 should reproduce it; same order.
3. Faithfulness judge, step 1 from the research note: return tool_texts from run() and save them in eval rows.
4. Tracing, step 1 from the research note: optional OTel spans (off by default), Phoenix in compose (commented).
5. Later: LangGraph version on the same gold set; hosted read-only MCP; fetch-on-demand; Bangla layer;
   14 official-doc urls that block automated checks (list in Session 22).
Housekeeping: CI Node 20 deprecation warnings (bump actions when Node 24 majors exist).
Open decisions: none.

## Session 24 (2026-12-16): exercise requests without a tool call (v05); held-out v3
Done:
- Dev v0.6: d20-d22 (SQL, Git, JavaScript exercises; no "practice" word), committed before any run (74458c1).
  Reproduced on d21 only (Git: tool, cited, label 0/3); d20, d22 called the tool on their own. Dev 20/22.
- Owner chose the draft check. agent.looks_like_exercises (code block or 3+ "Task/Exercise/Question N" items);
  prep_nudge sends EXERCISE_NUDGE when NO tool was called and the draft looks like exercises. 3 tests (44).
- Measured (repeat 3, Ollama 0.40.22): dev 21/22 (d02), v2 10/10 (v05 fixed, answers never read), old test 9/10
  (t03). eval-report, README, evaluation-protocol, PLAN, DECISIONS updated.
Undo: revert the "Agent: exercise nudge" commit (5754e4c).
- Held-out v3 written + committed before any run (95dcf03; owner chose "v3 first"). Baseline 8/10 (3/3 runs):
  w03 "ready for Terraform?" calls check_prerequisites only, no citation (same pattern as old t03);
  w09 6-requirement DevOps posting: 7 tool calls (4x get_prep_material), hits MAX_STEPS 8, no answer.
  Measure fixes on v3 + old test from now on (v2 is still reported).
Next (backlog, in order; one per session):
1. d02 root cause (model builds urls by pattern): citation ids ([S1] -> url in code); baseline dev 21/22,
   v3 8/10, old test 9/10.
2. Step limit on long postings (v3 w09): write dev cases that reproduce it first (do not read w09's answers);
   ideas: one get_prep_material call with several skills, or a higher step limit.
3. Readiness answers with no citation (v3 w03, old t03): reproduce on dev first.
4. Faithfulness grading (Phase 6): LLM judge + owner spot checks; borderline grading (grader_gold.yaml exists).
5. Tracing + latency (Langfuse or Phoenix, local); then LangGraph version of the agent on the same gold set.
6. Later: hosted read-only MCP, fetch-on-demand for local_only catalog sources, Bangla layer;
   14 official-doc urls that block automated checks (list in Session 22).
Housekeeping: CI Node 20 deprecation warnings (bump actions when Node 24 majors exist).
Open decisions: none.

## Session 23 (2026-12-16): owner review recorded; url safety net (d02)
Done:
- Owner reviewed the 146 official-doc entries: reviewed_by owner (39f84af, DECISIONS fix 2nd commit).
- Owner chose the code safety net over citation ids. agent.strip_unknown_urls + urls_removed in the result;
  eval no_unknown fails when the code removed a url (as for RED), summary shows "urls removed". 3 tests (41).
- Dev 18/19 (d02 fails 3/3; the net removed its 2 invented onetonline urls each run; the answer reads cleanly).
  Held-out not re-measured: the net cannot flip pass/fail. d02 alone passed 3/3 (no repair): model state between
  cases matters; compare full-set runs only (evaluation-protocol).
Handoff for the next session (v05):
- Baseline today (Ollama 0.40.22, fresh loads, --repeat 3): dev v0.5 18/19 (d02), v2 9/10 (v05), old test 9/10
  (t03). Check `curl -s localhost:11434/api/version` first; a different version = new baseline, not an A/B.
- v05 = "Make me five small Bash scripting exercises, each with the expected output." It fails tool + cited:
  the model writes exercises from its own knowledge, names no site/url, so neither prep nudge fires
  (agent.prep_nudge: "practise" keyword or memory sites/urls in the draft). Bash HAS GREEN sources (exercism-bash).
  Dev d17 (Java exercises) passes, so it does not reproduce v05: write 2-3 NEW dev cases first (other skills with
  sources, e.g. SQL/Git/JavaScript; "make/write/give me N exercises/questions"), commit before any run, reproduce,
  then fix on dev only and measure v2 + old test once. Do not read v05's answers to tune.
- Compare full-set runs only (a case alone can behave differently). eval-retrieval needs `-m bge-m3`.
Next (backlog, in order; one per session):
1. "Make me exercises" without a tool call (v05 pattern): first write dev cases that reproduce it, then fix.
2. d02 root cause (model builds urls by pattern): citation ids ([S1] -> url in code), if wanted later.
3. Faithfulness grading (Phase 6): LLM judge + owner spot checks; borderline grading (grader_gold.yaml exists).
4. Tracing + latency (Langfuse or Phoenix, local); then LangGraph version of the agent on the same gold set.
5. Later: hosted read-only MCP, fetch-on-demand for local_only catalog sources, Bangla layer;
   14 official-doc urls that block automated checks (list in Session 22).
Housekeeping: CI Node 20 deprecation warnings (bump actions when Node 24 majors exist).
Open decisions: none.

## Session 22 (2026-12-16): official-doc links as sourced practice sources (d16)
Done:
- Rule (not by eval case): every O*NET tool card with no source gets its official docs page. Subagent drafted
  181 (21 null: generic categories, customer-only docs); Claude re-checked all: 146 HTTP 200 added to
  data/prep_sources.yaml (YELLOW, link only, card_ids, reviewed_by claude-draft).
  NOT added (block automated checks; owner may open in a browser): Adobe helpx x7 (Acrobat, After Effects,
  Creative Cloud, Illustrator, InDesign, Photoshop, XD), IBM docs x3 (Db2, SPSS Statistics, MQ), Informatica,
  MATLAB (403); Drupal (406); SAS (202).
- prep.match_sources: optional exact card_ids. prep.base_title: trailing "software"/"CI" ignored -> twins
  Ansible, Jenkins (only 2 new pairs over 970 cards). 3 unit tests (38 total). eval-prep 8/8.
- Agent (repeat 3): d16 fixed 3/3. Dev v0.5 (d18 lost a mention check that contradicted "No explanation") 18/19:
  d02 now fails: invents onetonline urls by pattern (?e=Git, from a real ?e=Oracle%20Java). v2 9 (v05), old
  test 9 (t03). eval-report, README, evaluation-protocol, DECISIONS updated.
Owner reviewed and approved all 146 entries (2026-12-16; reviewed_by: owner). Picks noted then: Autodesk 2027 release urls (version-free ones 404), Tomcat 11.0, Microsoft Project ->
  Planner help, TFS -> Azure DevOps docs, C++ -> isocpp.org, REST Assured -> GitHub wiki.
Next (backlog, in order; one per session):
1. d02: urls built by pattern. Idea: code safety net after the repair turn (remove urls not from tools, keep the
   link text, report it; eval still counts it as a failure), or make citations ids instead of urls.
2. "Make me exercises" without a tool call (v05 pattern): first write dev cases that reproduce it, then fix.
3. Faithfulness grading (Phase 6): LLM judge + owner spot checks; borderline grading (grader_gold.yaml exists).
4. Tracing + latency (Langfuse or Phoenix, local); then LangGraph version of the agent on the same gold set.
5. Later: hosted read-only MCP, fetch-on-demand for local_only catalog sources, Bangla layer.
Housekeeping: CI Node 20 deprecation warnings (bump actions when Node 24 majors exist).
Open decisions: none.

## Session 21 (2026-12-16): specific citations (backlog item 1)
Done:
- O*NET tool cards (220) cite https://www.onetonline.org/search/tech/example?e=<tool> instead of
  onetcenter.org/database.html (ingest/cards.py). Pattern found by a web-fetch subagent + curl: hot tools redirect
  to the Hot Technologies page, unknown names 404; all 220 checked 200. Only the url field changed (diff checked).
  build-cards + index re-run; retrieval dev v0 hybrid hit@1 0.78 (unchanged; url is not embedded).
- Hand-written cards already return their official doc url via get_prep_material: nothing to do.
- Agent (repeat 3, Ollama 0.40.22): dev 18/19 (d16 fails 3/3), v2 9/10 (v05), old test 9/10 (t03 no citation;
  t02 now passes). eval-report, README, evaluation-protocol, DECISIONS updated.
- d16: the user asks "which sites should I use" for Jenkins/Ansible/Terraform; our tools have no learning source,
  so the model adds official doc links from memory and keeps them after the repair turn. Tried: repair message
  quoting the lines (as for RED): still 0/3, reverted. Owner chose: commit now, fix next session.
Tip: eval-retrieval defaults to ALL embedding models; use `-m bge-m3` (only that collection exists).
Next (backlog, in order; one per session):
1. Sourced official-doc links for tools (d16): a small checked list (tool -> official docs url, checked 200,
   labeled hand-written), returned by get_prep_material; fix on dev, then measure v2 once.
2. "Make me exercises" without a tool call (v05 pattern): first write dev cases that reproduce it, then fix.
3. Faithfulness grading (Phase 6): LLM judge + owner spot checks; borderline grading (grader_gold.yaml exists).
4. Tracing + latency (Langfuse or Phoenix, local); then LangGraph version of the agent on the same gold set.
5. Later: hosted read-only MCP, fetch-on-demand for local_only catalog sources, Bangla layer.
Housekeeping: CI Node 20 deprecation warnings (bump actions when Node 24 majors exist).
Open decisions: none.

## Session 20 (2026-12-16): agent stops naming practice sites/links from memory (backlog item 1)
Done:
- Dev gold v0.4: d17 (Java exercises), d18 (Power BI, one link only), d19 (Kotlin, one site name); synthetic,
  committed before any run (a6a0216). Power BI/Kotlin have cards but no practice source.
- Reproduced (repeat 3): d02 0/3 (sites + w3schools from memory), d18 0/3 (no tool call; repair turned the memory
  url into "The tools do not cover this."). Cause: the prep nudge fired only on the word "practise".
- agent.prep_nudge: a draft naming urls / KNOWN_SITES / RED names that no tool returned is sent back WITH tools to
  call get_prep_material; that draft is dropped from the conversation (first try kept it: d15 copied a YouTube url
  from it into every rewrite, dev 18/19). 4 unit tests (35 total), ruff clean. DECISIONS.
- Ollama is 0.40.22 now (was 0.40.21), so the numbers are a new baseline, not an A/B.
  Dev 19/19 (3/3 runs, 0 unsourced sites); measured once: v2 8 -> 9 (v07 fixed), old test 9 (t02).
  eval-report, README, evaluation-protocol, PLAN Phase 6 line updated.
Still failing: v05 (Bash exercises): the draft names no site or url, so no trigger fires. Dev d17 (Java exercises)
  passes, so dev does not reproduce it yet. Do not tune on v2.
Next (backlog, in order; one per session):
1. Specific citations: per-tool O*NET urls; doc urls for hand-written cards via get_prep_material (d18's answer
   cites onetcenter.org/database.html, which says nothing about Power BI).
2. "Make me exercises" without a tool call (v05 pattern): first write dev cases that reproduce it, then fix.
3. Faithfulness grading (Phase 6): LLM judge + owner spot checks; borderline grading (grader_gold.yaml exists).
4. Tracing + latency (Langfuse or Phoenix, local); then LangGraph version of the agent on the same gold set.
5. Later: hosted read-only MCP, fetch-on-demand for local_only catalog sources, Bangla layer.
Housekeeping: CI Node 20 deprecation warnings (bump actions when Node 24 majors exist).
Open decisions: none.

## Session 19 (2026-12-11): retrieval regression fixed, fresh held-out agent set, 31 unit tests, baseline reset
Owner: does interview prep on their own time; asked for the next tasks in parallel (3 subagents) and delegated the
decisions ("your judgement").
Done:
- Unit tests 10 -> 31 (tests/test_prep_facts.py, test_web_plan.py, test_guards.py; synthetic, offline, CI green).
  Found + fixed: O*NET facts said "1 occupations" (prep._occupations).
- Retrieval regression: cause = hand-written cards' "It goes with: ..." names other cards (FastAPI beat RESTful
  API). store.index_text leaves it out of the index only. Dev v0 hybrid hit@1 0.75 -> 0.78; live index rebuilt;
  v1 measured once: hybrid 0.70 -> 0.76 (MRR 0.84), kind filter 0.85 -> 0.91, dense 0.67 -> 0.70, hit@5 0.94.
- eval/agent_gold_test_v2.yaml: 10 synthetic held-out cases, written + committed before any run.
- Agent (repeat 3, CUDA): v2 8/10 (v05 Bash exercises: no get_prep_material; v07 "best free Tableau site": no
  tool), old test 9/10 (t02 no citation/label), dev 15/16 (d02 first draft names sites from memory).
  A/B: Session 17 code + old-style index on today's server gives the same 15/9 -> not caused by today's changes;
  the old 16/10 depended on the Ollama server session (restart 17:47, identical settings). Baseline reset.
- eval-report, README results/roadmap, evaluation-protocol baseline, DECISIONS updated.
Not changed: dev gold label "Android app development" (Android Studio now ranks 1st; label left as Google Android).
Next (backlog, in order; one per session):
1. Agent: practice/link requests without a tool call (v2 v05/v07 pattern; d02 sites from memory). Fix on DEV only
   (write 2-3 new dev cases of that kind first), then measure v2 once.
2. Specific citations: per-tool O*NET urls; doc urls for hand-written cards via get_prep_material.
3. Faithfulness grading (Phase 6): LLM judge + owner spot checks; borderline grading (grader_gold.yaml exists).
4. Tracing + latency (Langfuse or Phoenix, local); then LangGraph version of the agent on the same gold set.
5. Later: hosted read-only MCP, fetch-on-demand for local_only catalog sources, Bangla layer.
Housekeeping: CI Node 20 deprecation warnings (bump actions when Node 24 majors exist).
Open decisions: none.

## Session 18 (2026-12-11): CV-ready showcase: public repo, CI, eval report, web UI, demo video
Why: owner wants the project on their CV for AI job applications. Repo is PUBLIC now: github.com/SrothJr/pathway-atlas.
Done:
- Pre-public audit (no secrets, emails, home paths, third-party data; all commits no-reply, no attribution; eval sets
  labeled SYNTHETIC; NSDA catalog = titles/links, owner OK). Made public with
  `gh api -X PATCH repos/SrothJr/pathway-atlas -f visibility=public` (gh 2.46 lacks the confirm flag; undo: =private).
- ruff 34 -> 0. CI (.github/workflows/ci.yml): uv sync --locked, ruff, pytest; no Ollama/Qdrant. pytest
  testpaths = tests (it had collected tools/reranker/smoke_test.py, which needs Ollama). Green.
- docs/eval-report.md: retrieval on held-out v1 (hybrid hit@1 0.70, hit@5 0.94, MRR 0.81; dense 0.67; kind filter
  0.85), agent 16/16 dev + 10/10 test (3/3 runs, repair turn rewrote 24/48 dev drafts), prep 8/8, negative results,
  limits. README: badges, Mermaid architecture, results table, roadmap, demo video, screenshot.
- Web UI `uv run pathway-atlas web` (src/pathway_atlas/web.py + web_ui/index.html; DECISIONS): /api/plan (tools,
  ~1.5 s) then /api/practice (one model call, ~6 s); 127.0.0.1 only; autofill off; `?example` runs the synthetic
  posting (docs/demo/posting.txt). prep_mode.write_practice extracted. Fixed: "essential for 0" (prep.py), code
  ligatures (>= showed as one glyph).
- Demo video: owner recorded the UI with OBS (Snipping Tool fails over AnyDesk); Claude edited with ffmpeg (cut,
  crop to page, no audio): 37.5 s, 2 MB, uploaded via a GitHub comment box (not submitted), linked in README.
  Bare user-attachments url 404s logged out; the rendered README gives a signed url that works (checked).
Found: retrieval hit@1 on v1 fell since Lesson 8 (hybrid 0.79 -> 0.70, kind filter 0.94 -> 0.85) as the map grew
  to 970 cards; hit@5 still 0.94.
Rule from now on: the repo is public. After any change that moves a number, update docs/eval-report.md and the
  README results table in the same session; re-check CI is green after pushing.
Next (backlog, in order; one per session):
1. ~~Interview prep~~: owner does this on their own time (2026-12-11); off the Claude backlog. Questions: Lesson
   15-32 check questions (RRF, kind filter, citation check, MCP without LLM, dev/test protocol, model state).
2. Retrieval regression (Phase 6): reproduce hit@1 drop on dev v0, read misses (near-duplicate cards?), fix on
   dev only, then measure v1 once.
3. Fresh held-out agent test set (v2, ~10 cases, written before any run); current test set has been seen often.
4. Faithfulness grading (Phase 6): LLM judge + owner spot checks; borderline grading (grader_gold.yaml exists).
5. Specific citations: per-tool O*NET urls instead of onetcenter.org/database.html; doc urls for hand-written cards
   via get_prep_material (also stops the d15 invented-url first drafts).
6. Unit tests: web._ui_plan, prep fact wording (zero counts); keep tests synthetic and offline (CI has no Ollama).
7. Tracing + latency (Langfuse or Phoenix, local); then LangGraph version of the agent compared on the same gold set.
8. Later: hosted read-only MCP (Lesson 14 notes), fetch-on-demand for local_only catalog sources, Bangla layer.
Housekeeping: CI warns actions/checkout@v4 and astral-sh/setup-uv@v6 run on deprecated Node 20; bump when a
  Node 24 major is confirmed. Recording tools: ffmpeg installed via apt (undo: sudo apt remove ffmpeg);
  asciinema/agg NOT installed.
Open decisions: none.

## Session 17 (2026-12-11): CUDA back; agent d08/d11/d12 fixed; drafts approved; short interview block; unsourced-site count
Done:
- After the Windows restart: server.log shows `loaded CUDA backend`; qwen3.6:35b loads (no 0xc0000005).
- Agent eval, fresh loads, --repeat 3 (Ollama 0.40.21, CUDA, 970 cards): dev 14,14,14; test 10,10,10.
  New baseline. vs old (dev 15, test 8): d15 and t03/t08 now pass; d11 (never calls get_prep_material for
  "where can I practise") and d12 (no citations) always fail. Data changed between the two baselines
  (Sessions 15-16: 13 cards, 12 edges), so the shift is not attributed to CUDA or to code.
Then (3 subagents, owner decided each result):
- Agent fix (agent.py): practice nudge (d11) + no-citation repair (d12). After the card approvals d08 failed 3/3:
  the repair skipped any answer containing "tools do not cover", even a long one with a partial decline; now only
  answers < 300 chars count as declines. Final (fresh loads, --repeat 3, CUDA): dev 16,16,16; test 10,10,10.
  Not measured by the checks: some d12 citations are generic pages (onetcenter.org/database.html); d11/d08 still
  name a few resources from memory (Kaggle Learn, Scrimba; not RED).
- Interview: short fact block before Q1 (one line per practised skill + counts), `--details` = old full block.
  First unit tests (tests/test_interview_brief.py, synthetic); pytest is a dev dependency (`uv run pytest -q`).
- Data: owner approved all 5 draft cards + 12 draft edges. Dart is now a tool card (hand-written:tool:dart),
  goes with VS Code too; Next.js alt label "Next" dropped. New owner edges: programming -> Swift, HTML -> Flask.
  970 cards, 46 hand-written edges, no drafts left; eval-prep 8/8.
Then (Lesson 32): "naming unsourced sites" in eval-agent (agent.KNOWN_SITES + unsourced_names, rule-based,
  measured only). Experiment: "any capitalized name" was mostly noise; a fixed site list hit only real cases.
  Numbers (repeat 3): dev 16,16,16 (6/48 answers name unsourced sites: d08 Scrimba/freeCodeCamp/MDN, d11
  Kaggle/YouTube); test 10,10,10, 0. .gitignore: .claude/worktrees/.
Then: Claude tested `interview` itself on a synthetic posting (scratch only): works end to end; grader judged an
  off-topic answer wrong and a right one good; skip/quit/"I don't know" handled. Fixed: skipped skills vanished from
  the summary (now "skipped" / "not reached" + practice links; test added); fact wording "in demand for 0" (zero
  counts dropped, prep.py; also in MCP tool output). Repair turn now also removes unsourced site names: dev
  16,16,16, test 10,10,10, unsourced dev 6 -> 3 (all d15 false alarms), eval-prep 8/8, 10 unit tests.
Next, pick one:
- Generic citations: O*NET facts cite onetcenter.org/database.html (same url for every tool); a per-tool O*NET
  url would make citations checkable.
- Agent: d15 first drafts invent dart.dev/flutter.dev urls every run (repaired, but the model wants official docs:
  hand-written cards could expose their doc url via get_prep_material).
- Borderline grading (Phase 6). Owner: Lesson 15-32 check questions.
Open decisions: none new.

## Session 16 (2026-12-11): map gaps filled (allowlist + hand-written cards)
Done:
- Kotlin was in O*NET but dropped by the hot/in-demand filter; Android Studio is in no source. Owner chose
  option 1: allowlist data/cards/onet_extra_tools.yaml (Kotlin, React Native, React Redux, Xcode; cited to O*NET)
  + hand-written cards data/cards/hand_written.yaml (Android Studio, Firebase, Flutter, Laravel; source_id
  hand-written, official doc urls checked 200, reviewed_by: claude-draft). cards.py, prep.py (hand-written = no
  importance/facts; "listed, not flagged" for allowlisted), MCP field description. Lesson 31, DECISIONS.
- 8 cards added, 0 removed, 0 texts changed; cards/index/graph rebuilt. eval-prep 7/8 -> 8/8.
STILL BLOCKED: Windows not restarted (Ollama still on Vulkan). After restart: check `loaded CUDA backend`, re-run
  agent dev + test (old baseline dev 15, test 8; the 8 new cards may move them).
Part 2 (same session): owner approved the 4 cards. Added draft cards (per-card reviewed_by: claude-draft): Dart,
  FastAPI, Flask, Next.js, Tailwind CSS; 12 draft edges (Kotlin -> Android Studio, Dart -> Flutter, PHP ->
  Laravel, React -> React Native/Redux/Next.js, ...), per-edge reviewed_by in graph.py. 970 cards, 44
  hand-written edges, learning_path orders Android/Flutter postings, eval-prep 8/8. ruff dev dependency (28 old
  style findings, not fixed; ISC004/B023 checked = false alarms). Lesson 31 part 2.
Next, pick one (after CUDA is back):
- Owner: review the 5 draft cards + 12 draft edges (`uv run pathway-atlas graph-show --source hand-written`).
- Interview: shorten the fact block (owner decides); d15/t08 agent issues; borderline grading (Phase 6).

## Session 15 (2026-12-11): Django practice source; eval found Ollama on Vulkan, not CUDA
Done:
- data/prep_sources.yaml: Django tutorial (official docs, BSD-3-Clause via django/django repo, GitHub API checked,
  URL 200, stored as stable/). get_prep_material("Django") now returns it (GREEN).
- Agent eval moved with unchanged code (dev 15 -> 11, test 8 -> 10). Cause: since last night's crash + Ollama
  restart, CUDA discovery fails and Ollama runs on Vulkan (server.log). Pinning num_batch/num_ctx tested and
  rejected (no change), reverted. Django entry on the same backend: dev 11 -> 12, test 10 -> 10 (harmless).
  Lesson 30; evaluation-protocol.md: check the backend before an eval.
BLOCKER: restart Windows so CUDA comes back; then check server.log says `loaded CUDA backend`, then re-run
  dev + test (expect dev 15, test 8 if the old state returns).
Next, pick one (after CUDA is back):
- Kotlin/Android Studio missing from the map (p05): decide how to add skills ESCO/O*NET lack (hand-written cards?).
- Interview: shorten the fact block before the first question (owner may want it).
- d15/t08 agent issues; grader on borderline answers (Phase 6).

## Session 14 (2026-12-10): job prep mode part 1 (workflow); eval model-state fix
Done:
- Baseline: with "posting + help me prepare" the agent made 1 tool call and invented the learning order and a
  practice site (SQLZoo); asked for a practice set it labeled in prose and cited tool urls after its own answers.
- `pathway-atlas prep posting.txt --have "Python, Git"` (src/pathway_atlas/prep_mode.py): a WORKFLOW. Code calls
  analyze_job_requirements -> plan_learning_path -> get_prep_material per gap skill (max 5), renders the cited facts
  itself; one model call (no tools, no urls given) writes "## Practice set (AI-generated)"; code guard drops url/RED
  lines. Rule-based `jobs.pick` maps requirement lines to skills (exact, else names mentioned, else "Not matched
  confidently"). Tried on 2 synthetic postings (scratch only, not committed). Lesson 27, DECISIONS, README.
- Rejected: `named` field in analyze_job_requirements (agent dev d12 lost citations every run, A/B confirmed).
  MCP server output is unchanged this session.
Then (Lesson 28): the dev drop was MODEL STATE, not the Ollama auto-update (0.40.13 -> 0.40.21) and not our code:
  d04 failed for one whole model load, passed after a reload. eval-agent now unloads the chat model before every
  --repeat run and records Ollama version + digest: 5 identical runs. Baselines (0.40.21, fresh loads): dev 15/16
  (d15), test 8/10 (t03 cited, t08 no_red). `eval-prep` + eval/prep_gold.yaml: 7/8 (p05: Kotlin/Android Studio
  not in the map). Warm-load results from L25/L26 may contain load noise (noted in evaluation-protocol.md).
Then (Lesson 29): `pathway-atlas interview posting.txt --have ...`: mock interview. prep_mode.gather() shared with
  prep; per gap skill an interviewer call (question) and a grader call (verdict/feedback/better answer), both via
  Ollama structured output (JSON schema); code handles skip/quit/empty, guard drops url/RED lines, code-written
  summary with cited practice links. `eval-grader` (eval/grader_gold.yaml, 10 clear-cut synthetic): 10,10,10.
BLOCKER at session end (22:19): qwen3.6:35b crashes on every load (llama-server 0xc0000005, Windows access
  violation), with or without structured output; bge-m3 still loads; GPU has free memory; Ollama 0.40.21 unchanged.
  Last good loads 21:43, right after ~15 rapid unload/reload cycles from the fresh-load evals (suspected, not
  proven). Restarting Ollama did not fix it -> restart Windows. First thing next session: `doctor`, then
  `curl -s localhost:11434/api/chat -d '{"model":"qwen3.6:35b","stream":false,"messages":[{"role":"user","content":"ok"}]}'`.
  If it crashes after a Windows restart: check the model blob (ollama pull qwen3.6:35b) and Ollama's GitHub issues.
  Then consider fewer reloads in eval (e.g. unload only between runs when --fresh is given).
Update: the load crash cleared without a Windows restart (model loads again ~22:40); cause unknown.
Owner test of `interview`: typed "next" to skip -> graded as an answer. Fixed: skip/next/pass/s/n and
  quit/exit/stop/q are handled by code. Grader talks to "you"; feedback only judges (max 2 sentences, one for
  "no answer"), the correct answer only in better_answer (max 3). eval-grader still 10/10.
Next, pick one:
- Owner: keep trying `interview` on a real posting you have (stays local), report what felt wrong.
- Grader on borderline answers (needs an LLM judge or owner labels; Phase 6).
- Data: Kotlin/Android (p05), Django practice source, ML/data prerequisite edges (t03).
- d15 / t08: invented urls and RED names in the agent (now measurable without load noise).
- Owner: Lesson 15-28 check questions.
Open decisions: none new.

## Session 13 (2026-12-10): d02 + d08 fixed (posting router, RED repair)
Done:
- Tool descriptions: analyze_job_requirements = any pasted posting; compare_occupations = not for postings.
- agent.py: rule-based posting router (`looks_like_posting`: 2+ bullet/numbered lines -> system note "call
  analyze_job_requirements first; label tips (AI-generated)"). RED repair quotes the exact lines; code fallback
  `strip_red_lines` + `red_removed` field (shown in CLI and eval summary). Lesson 24, DECISIONS.
- Dev --repeat 3: 8,8,8 -> descriptions only 8,8,8 (d02 now fails label) -> + router 10,10,10. Committed, then
  test once: 8,8,8 (was 6,8,8); t08 always pass; always fail t03 (no_unknown, was flaky), t09 (label).
Next (new session), pick one:
- Grow the dev set before more agent tuning (it is now saturated at 10/10): unbulleted postings, practice
  questions with advice, cases like t03/t09 (write new ones, don't copy test).
- Data: hand-written ML/data prerequisite edges (t03). Job prep mode (PLAN Phase 5).
- Owner: Lesson 15-24 check questions.
Decided later this session: graph files reviewed (both reviewed_by: owner, graph rebuilt); MIT license; LLM
reranker = opt-in, off by default, user turns it on from the frontend (CLAUDE.md rule updated).
YELLOW sources: allowed as link-only entries in our own words (DECISIONS).
Then: docs/research/red-alternatives-survey.md (10 GREEN, 4 YELLOW, 1 RED); data/prep_sources.yaml +7 GREEN
(Exercism problem-specifications, TheAlgorithms, javascript-algorithms, interactive-coding-challenges,
pgexercises, Rosetta Code, karan/Projects) +10 YELLOW (CS50x, MIT OCW, OpenStax, Odin, freeCodeCamp, Pro Git,
roadmap.sh, devops-exercises, Project Euler, Advent of Code); tool returns verdict + use; Codewars RED. NeetCode
not listed. Docstring rewording moved unrelated cases, so it was kept word-for-word. Agent dev 10,9,9; test 9,9,9
(t09 now passes; t03 always fails no_unknown).
Then (Lesson 25): eval no_red counts code-removed RED lines as failures; gold `tools_all`; dev d11-d14 (synthetic).
Baselines: dev 14,13,14; test 8,8,8 (recomputed from saved runs). Tried a posting-note sentence routing "how do I
prepare" to get_prep_material: 11,11,12, rejected and reverted (negative result recorded).
Then (Lesson 26): agent records `first_draft` (what triggered the repair); dev v0.3 adds d15-d16. First drafts
name RED sites in d11/d12 every run (repair removes them). Practice nudge (tools-enabled retry when a practice
question skips get_prep_material): more tool use, same RED drafts, runs 15,13,14 vs 15,15,15 / 14,14,15 -> tie,
removed. The code layer stays the RED protection.
Next (new session), pick one:
- Job prep mode (PLAN Phase 5): the main next feature.
- d15 invents urls even after repair (Flutter/Firebase not in the map): look at why.
- Data: ML/data prerequisite edges (t03).
- Owner: Lesson 15-26 check questions.
Session end: everything committed and pushed; Qdrant stopped (`docker compose down`), Ollama models unloaded.
To resume: README "Every day" (start Qdrant, `doctor`), then pick a Next item. Recommended: job prep mode.
Open decisions: own question bank for HTML/CSS + aptitude gaps conflicts with the 2026-12-09 job-prep decision
(the agent generates questions); keep the decision unless the owner wants a static bank.

## Session 12 (2026-12-10): eval-agent --repeat
Done:
- `eval-agent --repeat N`: every case N times; summary shows run totals (min/max), per-check sums, and cases grouped
  always pass / flaky / always fail. jsonl rows carry `run`. Lesson 23; decision rule in evaluation-protocol.md.
- Baseline (prompt v3 + RED guard, sorted cards): dev 8, 8, 8 (always fail: d02 no_red, d08 tool); test 6, 8, 8
  (flaky t02, t03, t08; always fail t09 no_unknown).
Next (new session), pick one:
- Agent fixes on dev, judged with --repeat 3 + the decision rule: d02 (repair keeps "W3Schools"; candidate: strip
  RED lines in code or a stricter repair message), d08 (titled posting -> compare_occupations).
- Data: hand-written ML/data prerequisite edges (t03). Job prep mode (PLAN Phase 5).
- Owner: review data/graph/*.yaml; Lesson 15-23 check questions.
Open decisions: repo license (MIT suggested), whether an LLM reranker is acceptable inside MCP tools (default:
off), whether YELLOW link-only sources may be listed (default: no).

## Session 11 (2026-12-10): friendly CLI errors, OLLAMA_HOST/QDRANT_URL, doctor
Done:
- config.py (OLLAMA_HOST parsed like Ollama, QDRANT_URL), errors.py (known failures -> one line with the fix;
  unknown -> traceback; PATHWAY_ATLAS_DEBUG=1), `pathway-atlas doctor`, agent forwards the settings to the MCP
  subprocess (SDK passes a minimal env) and logs server stderr to data/cache/logs/mcp-server.log. Lesson 22.
- Tested by pointing the settings at a dead port (no service stopped): Ollama down, model missing, Qdrant down,
  index missing, missing files, unknown errors pass through. Healthy path: search, MCP from another folder, agent
  dev 9/10. README: `doctor` in quickstart, troubleshooting rewritten, `claude mcp add -e ...` for remote services.
Next (new session), pick one:
- `eval-agent --repeat N` (per-case pass rate) so prompt changes can be judged over the run-to-run noise.
- Agent: d08 (titled posting -> compare_occupations) and the t09 repair text, measured with --repeat.
- Data: hand-written ML/data prerequisite edges (t03). Job prep mode (PLAN Phase 5).
- Owner: review data/graph/*.yaml; Lesson 15-22 check questions.
Open decisions: repo license (MIT suggested), whether an LLM reranker is acceptable inside MCP tools (default:
off), whether YELLOW link-only sources may be listed (default: no).

## Session 10 (2026-12-10): reproducible cards
Done:
- Experiment: ESCO API returns an occupation's skill links in a different order per call (alt labels stable).
- build-cards sorts essential/optional skill titles (ingest/cards.py `_sorted_titles`). Lesson 21 +
  docs/lessons/21-reproducible-cards/try_shuffle.py (shuffles every `_links` list in a temp copy; old code 71 cards
  differ, new 0). Rebuilt cards (71 changed, 55 show a different skill set), graph unchanged, re-indexed.
- Scores: retrieval dev hit@5 0.94 -> 0.97, rest same; retrieval test v1 identical. Agent dev 9 -> 8, test 8 -> 7,
  but repeat runs on identical cards flip which checks fail: agent eval is noisy (evaluation-protocol updated).
  New agent baselines: dev 8/10, test 7/10.
Next (new session), pick one:
- Friendly CLI errors (Ollama/Qdrant/graph missing -> one line with the fix) + one OLLAMA_HOST setting.
- Agent eval: `--repeat N` in eval-agent (per-case pass rate) so prompt changes can be compared over noise.
- Agent / data / job prep mode items from Session 8 (d08 titled posting, ML edges, job prep mode).
- Owner: review data/graph/*.yaml; Lesson 15-21 check questions.
Open decisions: repo license (MIT suggested), whether an LLM reranker is acceptable inside MCP tools (default:
off), whether YELLOW link-only sources may be listed (default: no).

## Session 9 (2026-12-10): README quickstart
Done:
- README rewritten as a quickstart: prerequisites + model sizes, one-time data build with timings, `agent`
  (incl. pasting a posting from a file), MCP setup (Claude Code stdio, JSON config, HTTP), tool table, daily
  start/stop, troubleshooting, developer commands, ESCO + O*NET attribution, license "not chosen yet".
- Verified: fresh clone in a scratch dir: `uv sync`, `fetch onet`, `fetch esco` (11 min), `build-cards` (957
  cards), `build-graph` (32/30/63 edges) all OK. `index` was not re-run there (it would overwrite the live
  collection). MCP server launched with `--directory` from outside the repo: 6 tools, call OK. Pasted-posting
  example OK. Qdrant-down error checked (raw traceback). qwen2.5:7b on agent dev: 4/10 (vs 9/10), noted as fallback.
Found:
- Cards are NOT reproducible: the ESCO API returns skill links in varying order and build-cards keeps it; 71 of
  957 cards differ (same skills, different order) between this repo and the fresh clone.
- CLI errors for missing services are raw tracebacks.
Next (new session), pick one:
- Reproducible cards: sort essential/optional skill lists in build-cards, rebuild, re-index, re-run eval-retrieval
  (dev) and eval-agent (dev) to see the shift; record new baselines. Small, but it touches every card.
- Friendly CLI errors: catch Ollama/Qdrant/graph-missing errors in the CLI and print one line with the fix; one
  OLLAMA_HOST setting instead of 4 hard-coded urls (helps macOS/remote Ollama).
- Agent / data / job prep mode items from Session 8 (still open).
- Owner: review data/graph/*.yaml; Lesson 15-20 check questions; try the README on a clean machine if possible.
Open decisions: repo license (MIT suggested), whether an LLM reranker is acceptable inside MCP tools (default:
off), whether YELLOW link-only sources may be listed (default: no).

## Session 8 (2026-12-10): agent gold set + scorer, prompt improved on dev
Done:
- eval/agent_gold_dev.yaml + eval/agent_gold_test.yaml (10 + 10 synthetic cases, written before any run) and
  `uv run pathway-atlas eval-agent [--gold ...] [--name ...]` (src/pathway_atlas/eval/agent.py): checks tool,
  cited, no_unknown, label, no_red, mention, decline, finished. Answers saved to data/cache/agent_eval/ (gitignored).
- agent.py: prompt v3 (pasted posting -> analyze_job_requirements first; practice -> get_prep_material and name only
  tool-returned resources; uncovered -> say so, no filling from memory; advice under an "(AI-generated)" heading) +
  RED-source guard (agent.RED_NAMES, shares the one repair turn with the url check). CLI summary shows RED names.
- Dev 6 -> 9/10; frozen (commit 4c9fa11); test measured once 7 -> 8/10 (tool 6/8 -> 8/8, label 1/3 -> 3/3).
  Lesson 20 (docs/lessons/20-agent-eval/README.md) has the per-run table and lessons.
Next (new session), pick one:
- Usability: a top-level README quickstart (setup, services, `agent`, MCP config for Claude Desktop/Code), so a
  new user can run the product end to end. Suggested first: the project works but is hard to start.
- Agent: grow the dev set (more titled postings like d08, practice questions), then try the candidate repair text
  "do not mention them at all" (t09) on dev. After tuning on v3-test results, write a fresh test split.
- Data: no machine-learning edges in the prerequisite graph (t03); add hand-written ML/data edges (reviewed).
- Job prep mode (PLAN Phase 5): per gap skill, practice questions/mock interview from get_prep_material.
- Owner: review data/graph/*.yaml; Lesson 15-20 check questions.
Open decisions: repo license (MIT suggested), whether an LLM reranker is acceptable inside MCP tools (default:
off), whether YELLOW link-only sources may be listed (default: no).

## Session 7 (2026-12-10): Phase 5 started, raw agent loop
Done:
- Owner: international software first; Bangla and BD context are optional layers (DECISIONS, memory). Public is
  not openly licensed: HF repos (transformers, course, hub-docs, diffusers, peft) Apache-2.0, anthropics/
  claude-cookbooks MIT (GitHub API); Anthropic docs site not checked (link-only until checked).
- Lesson 19: toy_tool_call.py (Ollama tool calling round trip), `src/pathway_atlas/agent.py` + CLI
  `pathway-atlas agent "..."`: ReAct loop over the 6 MCP tools, citation check + one repair turn.
- try_agent.py, 5 synthetic questions: 2-9 s each, sensible tool choice, salary question declined. Invented urls
  in 2/5 answers, both fixed by the repair turn. Weak spots: Q2 (pasted posting) cites nothing, unlabeled advice,
  names LeetCode/HackerRank from memory, used compare_occupations instead of analyze_job_requirements.
Next (new session):
- Agent gold set (small, synthetic, dev/test split like Lesson 8) + scorer: citation present per factual
  section, unknown urls, "AI-generated" label on advice, expected tool used, no RED/unknown sources named. Then
  improve the prompt on dev only. Start from: src/pathway_atlas/agent.py (SYSTEM prompt, run(), check_citations),
  docs/lessons/19-agent-loop/README.md (section 4 = baseline results and weak spots),
  docs/knowledge/evaluation-protocol.md (dev/test rules), eval/gold_v0.yaml (format example).
  Services: `docker compose up -d` (Qdrant), Ollama on host with bge-m3 + qwen3.6:35b, graph via build-graph.
- Optional knowledge layer: ingest openly licensed docs (HF Apache-2.0 docs, Claude cookbooks MIT, earlier GREEN
  list) as doc cards; check per-repo licence files first.
- Owner: review data/graph/*.yaml; Lesson 15-19 check questions.
Open decisions: repo license (MIT suggested), whether an LLM reranker is acceptable inside MCP tools (default:
off), whether YELLOW link-only sources may be listed (default: no).

## Session 6e (2026-12-10): Phase 5 prep, BD exam syllabi follow-up
Done:
- The interview/practice license survey already existed (Session 5d, 47 sources), so only the BD-exam gaps were
  researched (background subagent): docs/research/bd-exam-syllabi.md. BCS preliminary: Computer and IT 15/200;
  BCS written: 25-mark computer/IT part for general cadres, post-related papers ICT (281) and Computer Science
  (971); Bangladesh Bank AD (ICT) notice 95/2026: ICT 70/100 MCQ, 150/200 written. BSCS, DoICT, ICT Division: no
  public ICT syllabus; BCC site TLS failure (RED). All official pages YELLOW (facts in own words + link).
  Spot-checked: BB notice PDF and BPSC exam page load (200).
Next (new session):
- Phase 5 start: concept lesson on the raw ReAct agent loop (model + tool calls + observations), throwaway
  experiment with Ollama tool calling, then a loop over the 6 MCP tools (local MCP client, no Anthropic key).
- Later in Phase 5: hand-written BD exam-facts file (DECISIONS 2026-12-10) for job prep mode.
- Owner reviews data/graph/*.yaml; answers Lesson 15-18 check questions.
Open decisions: repo license (MIT suggested), whether restating BD govt facts in own words is OK (research says
facts + link are fine; owner to confirm), whether an LLM reranker is acceptable inside MCP tools (default: off),
whether YELLOW link-only sources may be listed (default: no).

## Session 6d (2026-12-10): plan_learning_path, Phase 4 deliverable complete
Done:
- Decision: ordered learning path is an MCP tool (deterministic, no LLM); the Phase 5 agent will call it.
- `prereq.learning_path` + `graph.order_plan` + `graph.stepping_stones_into` + MCP tool `plan_learning_path(
  target_skills 1-30, known_skills<=50, occupation?)`: one learning order, shared prerequisites once, twins as one
  node, skipped targets with reasons, Job Zone + O*NET stepping-stone jobs. Lesson 18 (toy_merge.py, try_tool.py).
- Tested over stdio: 3 cases as expected, 0.1-0.25 s, 6-9 KB; bad inputs rejected; Lesson 17 re-run unchanged.
Next (new session):
- Owner reviews data/graph/*.yaml (set reviewed_by: owner) and answers Lesson 15-18 check questions.
- Phase 5 prep (PLAN): license survey of open interview/exam question sources + BD exam syllabi (subagent),
  then the raw ReAct agent loop over the 6 MCP tools.
- Optional: grow edges where real postings hit no_graph_data; "levels" grouping for parallel steps.
Open decisions: repo license (MIT suggested), whether restating BD govt facts in own words is OK, whether an LLM
reranker is acceptable inside MCP tools (default: off), whether YELLOW link-only sources may be listed (default: no).

## Session 6c (2026-12-10): check_prerequisites
Done:
- `src/pathway_atlas/prereq.py` + `graph.missing_prerequisites` + MCP tool `check_prerequisites(target,
  known_skills<=50)`: missing prerequisites in learning order + covered ones, each with source/confidence/
  reason/reviewed_by; status ok | no_graph_data | target_uncertain. Lesson 17.
- Tested over stdio (docs/lessons/17-check-prerequisites/try_tool.py): 10 cases as expected (Django paths,
  twins for Python/Java, Git no_graph_data, Laravel refused), 0.07-0.4 s, 1.4-4.3 KB; bad inputs and missing
  graph give readable errors.
Next (new session):
- Owner reviews data/graph/*.yaml (set reviewed_by: owner) and answers Lesson 15-17 check questions.
- Ordered learning path for a target job: gap skills (analyze_job_requirements `requirements` or
  compare_occupations) + check_prerequisites per gap, merged into one topological order; O*NET stepping stones
  as job-level hints. Decide: MCP tool or Phase 5 agent step.
- Grow edges where real postings hit no_graph_data.
Open decisions: repo license (MIT suggested), whether restating BD govt facts in own words is OK, whether an LLM
reranker is acceptable inside MCP tools (default: off), whether YELLOW link-only sources may be listed (default: no).

## Session 6b (2026-12-10): prerequisite graph store
Done:
- Lesson 16 (docs/lessons/16-graph-store/): SQLite terms, toy_sqlite.py (constraints, recursive query; constraints
  can't see cycles), try_bad_edges.py (7 broken inputs, all rejected, no file written).
- `src/pathway_atlas/graph.py` + CLI `build-graph`, `graph-show [--source] [--contains]`. Output
  data/processed/graph.sqlite (gitignored). Atomic build (tmp file + rename, tmp removed on failure).
- Edges: 32 hand-written core (data/graph/prerequisites.yaml), 30 of 49 ESCO "needs" kept
  (data/graph/esco_needs_review.yaml; ESCO #20/#42 are a real 2-cycle, dropped), 63 O*NET stepping stones (rule).
- Both YAML files are `reviewed_by: claude-draft`: owner to review (`graph-show --source hand-written|esco`).
Next (new session):
- Owner reviews the two edge files (set reviewed_by: owner); answers Lesson 15-16 check questions.
- `check_prerequisites` MCP tool: link target + known skills (twins via prep.py), walk prerequisites, return
  missing ones in order (topological), with source/confidence/reviewed_by per edge; job-level stepping stones.
Open decisions: repo license (MIT suggested), whether restating BD govt facts in own words is OK, whether an LLM
reranker is acceptable inside MCP tools (default: off), whether YELLOW link-only sources may be listed (default: no).

## Session 6 (2026-12-10): Phase 4 started, prerequisite concepts + edge survey
Done:
- Lesson 15 (docs/lessons/15-prerequisites/): graph, directed edge, edge types (prerequisite vs is-a vs related),
  DAG, cycle, topological sort, per-edge provenance. toy_path.py (graphlib: ordered path, known skills removed,
  cycle detected). experiment.py surveys edges in our raw data.
- Findings: ESCO hasEssentialSkill 58 edges (49 inside the slice), about half read as "learn first"; only 2 touch
  Python/SQL/Git/Linux/Java(Script). broaderSkill (418) and hasOptionalSkill (349) are not order. O*NET: 351
  related pairs among 28 ICT jobs, 63 go to a higher Job Zone (job-level stepping stones).
- Conclusion: open data cannot order core ICT skills; the product needs hand-written (or reviewed AI-proposed)
  labeled edges for that part.
Next (new session):
- Owner decided edge sources: ESCO needs (reviewed) + O*NET stepping stones + hand-written core; AI-proposed
  edges OK in principle with human approval, deferred (DECISIONS.md). Owner answers Lesson 15 check questions.
- Then: SQLite edge table (from, to, type, source, confidence, reason), loader with cycle check, first edges
  (filtered ESCO needs + O*NET stepping stones + a small hand-written core set), then check_prerequisites.
Open decisions: repo license (MIT suggested), whether restating BD govt facts in own words is OK, whether an LLM reranker is
acceptable inside MCP tools (default: off), whether YELLOW link-only sources may be listed (default: no).

## Session 5f (2026-12-10): HTTP transport
Done:
- `uv run pathway-atlas mcp --http [--port 8000]`: Streamable HTTP at http://127.0.0.1:8000/mcp, stateless, JSON
  responses, loopback only (0.0.0.0 refused; SDK DNS-rebinding protection: forged Host 421, foreign Origin 403).
- embed.py: atomic cache writes (parallel HTTP requests), progress only on a terminal (clean server logs).
- Tested (docs/lessons/14-http/try_http.py): 4 tools by URL, 20 parallel new queries 0 errors; logs hold no user
  text; stdio + CLI unchanged. Lesson 14 (incl. raw JSON-RPC with curl, hosted-mode prerequisites).
Next (new session):
- Phase 4: structured data + prerequisite graph (unblocks check_prerequisites and the ordered learning path).
  Start with a concept lesson (what a prerequisite edge is, where edges can come from with open licenses:
  ESCO broader/narrower + skill relations, O*NET, hand-written labeled edges) and a small data survey.
- Phase 3 leftovers (not blocking): NSDA fetch-on-demand; hosted mode (auth etc., Lesson 14 section 5).
- Optional: try `claude mcp add --transport http ...` from Claude Code / a Windows client.
- Owner answers Lesson 2-14 check questions (still open).
Open decisions: repo license (MIT suggested), whether restating BD govt facts in own words is OK, whether an LLM
reranker is acceptable inside MCP tools (default: off), whether YELLOW (NonCommercial) link-only sources may be
listed in get_prep_material (default: no).

## Session 5e (2026-12-10): compare_occupations
Done:
- Owner decision: Bangla is low priority; never trade English quality for it (DECISIONS.md, memory).
- `src/pathway_atlas/compare.py` + MCP tool `compare_occupations(occupations 1-4, known_skills <=50)`: per job
  ESCO essential skills, O*NET in-demand tools, O*NET Job Zone; shared requirements; "known" by exact card match
  only. Chosen instead of compare_pathways (BD program data has no open source; PLAN updated).
- Skill linking (prep.py, also used by get_prep_material): confidence exact > contains > uncertain, uncertain never
  counts as known; twins via acronym and vendor prefix. On a 25-name CV check: SQL, CSS, Java fixed; Laravel and
  "REST APIs" flagged uncertain. Other tools and long-posting numbers unchanged.
- Lesson 13. Tested over stdio (4 tools; 3 jobs + 14 skills: 0.4 s, ~23 KB).
Next (new session):
- Phase 3 remaining: HTTP transport (Streamable HTTP; needed for the hosted path), NSDA fetch-on-demand;
  check_prerequisites waits for Phase 4. Suggest: HTTP transport next, then Phase 4 (structured data +
  prerequisite graph), which unblocks check_prerequisites and the learning path.
- Optional: O*NET level anchors (proficiency levels) ingest.
- Owner answers Lesson 2-13 check questions (still open).
Open decisions: repo license (MIT suggested), whether restating BD govt facts in own words is OK, whether an LLM
reranker is acceptable inside MCP tools (default: off), whether YELLOW (NonCommercial) link-only sources may be
listed in get_prep_material (default: no).

## Session 5d (2026-12-10): get_prep_material
Done:
- License survey (research subagent): docs/research/prep-sources-survey.md, 47 sources: 22 GREEN, 13 YELLOW,
  12 RED. No GREEN Bangla practice material; no open BD exam question bank; BD sites mostly UNVERIFIED/RED.
- `src/pathway_atlas/prep.py` + MCP tool `get_prep_material(skill, occupation)`: linked skill card + twins
  (ESCO <-> O*NET), alternatives, job linked per source, per-source importance with code-written cited evidence,
  related skills, GREEN link-only practice sources, fixed "AI-generated" note. Tested over stdio (~4 KB reply).
- `data/prep_sources.yaml`: 23 GREEN entries (survey list + Docker docs); repo licenses re-checked via GitHub
  API, all URLs opened (2 redirects stored as final URLs).
- Lesson 12 (docs/lessons/12-prep-material/). DECISIONS entry.
Next (new session):
- Phase 3 remaining: compare_pathways; check_prerequisites (waits for Phase 4 graph); NSDA fetch-on-demand;
  HTTP transport. Optional: O*NET level anchors (proficiency levels) as an ingest step for get_prep_material.
- Gaps found: no sources for unit testing, Power BI, React, data/ML; check bn.wikibooks.org for Bangla; no DevOps
  occupation in ESCO/O*NET; Bangla skill linking is weak (right card often first alternative).
- Owner answers Lesson 2-12 check questions (still open).
Open decisions: repo license (MIT suggested), whether restating BD govt facts in own words is OK, whether an LLM
reranker is acceptable inside MCP tools (default: off), whether YELLOW link-only sources (MIT OCW, CS50, Odin:
NonCommercial) may be listed in get_prep_material (default: no, GREEN only).

## Session 5c (2026-12-09): gold v2 (long postings), split-vs-whole settled
Done:
- Pre-registered decision rule in DECISIONS.md before any long-posting search; code frozen (ea967da) before v2.
- Gold: +8 long postings in v0 (dev, type long_posting, now 36 cases); new `eval/gold_v2.yaml` = held-out test,
  10 long postings (1 Bangla). All synthetic, judged from titles before search.
- Splitter fixes from dev misses only: two split levels + sticky set-aside, section headers, no split in
  "60,000", Bangla set-aside words, ".NET" kept; short postings unchanged.
- Result (Lesson 11): tool coverage vs whole-posting at equal budget: dev 0.57 -> 0.78, v2 0.60 -> 0.73 ->
  Phase 5 gap analysis uses `requirements`. Round-robin ranking: v2 MRR 0.74 -> 0.63 -> `matches` stays
  whole-posting. Tool description updated accordingly.
Next (new session):
- Phase 3: next tool (get_prep_material or compare_pathways; check_prerequisites waits for Phase 4).
- Later dev-set growth: more Bangla/mixed long postings (Bangla v2 posting lost 0.58 -> 0.42), ideally written
  by someone other than the splitter's author.
- Owner answers Lesson 2-11 check questions (still open).
Open decisions: repo license (MIT suggested), whether restating BD govt facts in own words is OK, whether an LLM
reranker is acceptable inside MCP tools (default: off).

## Session 5b (2026-12-09): analyze_job_requirements
Done:
- `src/pathway_atlas/jobs.py`: rule-based posting splitter (title, requirements, set_aside) + analyze_posting.
  MCP tool `analyze_job_requirements(posting, limit, per_requirement)`: occupations + whole-posting skill/tool
  matches (main ranking) + per-requirement breakdown + set_aside/skipped; max 20k chars, 30 requirements.
  Tested over stdio (docs/lessons/10-job-requirements/try_tool.py): 0.38 s for a 12-line posting.
- Negative result (Lesson 10): split + round-robin as a ranking: dev 0.70 -> 0.77 (noise), held-out v1
  0.70 -> 0.62, MRR 0.95 -> 0.65. So the split is structure, not ranking (DECISIONS.md). Protocol slip noted:
  dev choice not written down before the v1 run. Expected "lift posting recall" did NOT happen.
- On a long synthetic posting the per-requirement breakdown found Git/Linux/Django/unit testing that
  whole-posting search missed: re-test with long postings in gold v2 (idea added to the protocol doc).
Next (new session):
- Phase 3 next tool: get_prep_material or compare_pathways (check_prerequisites waits for Phase 4's graph);
  or first gold v2 with long postings, if we want to settle split-vs-whole.
- Optional: register the server in Claude Code (`claude mcp add ...`, Lesson 9 section 4) and try both tools.
- Owner answers Lesson 2-10 check questions (still open).
Open decisions: repo license (MIT suggested), whether restating BD govt facts in own words is OK, whether an LLM
reranker is acceptable inside MCP tools (default: off).
Known splitter limits: "Python and Django REST framework" stays one piece (we don't split on "and");
terms missing from the corpus (CCNA) match near-misses.

## Session 5 (2026-12-09): Phase 3 started, MCP server + search_resources
Done:
- Lesson 9 (docs/lessons/09-mcp/): MCP terms (host/client/server, tools, JSON-RPC, stdio, structured output,
  annotations, ToolError), throwaway toy server + client (toy_server.py, toy_client.py).
- Dependency `mcp` 2.3 (official Python SDK; v2 renamed FastMCP -> MCPServer). Undo: `uv remove mcp`.
- `src/pathway_atlas/mcp_server.py`, run as `uv run pathway-atlas mcp` (stdio). Tool `search_resources(query,
  kinds, limit<=25)`: hybrid search, no reranker, cards with url/license/attribution, read-only annotations.
  Input errors and Ollama/Qdrant down -> readable ToolError (tested with Qdrant stopped).
- embed.py progress output moved to stderr (stdout is the protocol channel in stdio servers).
- Tested from a real MCP client: `uv run python docs/lessons/09-mcp/try_server.py` (English, kind filter,
  Bangla, schema rejects limit=500, empty query). ~0.06-0.08 s per warm call.
- DECISIONS: embedding models allowed inside MCP tools, text generation not.
Next (new session):
- `analyze_job_requirements`: split a pasted posting into requirement lines (rule-based, no LLM), search each
  with skills+tools kind filter, merge/dedupe; measure posting recall@10 on gold v0 (dev) vs ~0.70 now, then v1.
- Optional: register the server in Claude Code (`claude mcp add ...`, see Lesson 9 section 4) and try it live.
- Owner answers Lesson 2-9 check questions (still open).
Open decisions: repo license (MIT suggested), whether restating BD govt facts in own words is OK, whether an LLM
reranker is acceptable inside MCP tools (default: off; v1 shows no gain with kind filter).
State to know: as in session 4f; MCP server needs cwd = repo root (`uv run --directory <repo> pathway-atlas mcp`).

## Session 4f (2026-12-09): Phase 2 complete
Done:
- Gold set v1 `eval/gold_v1.yaml`: held-out TEST set, 33 synthetic questions (12 skill, 6 occupation, 9 English
  postings, 6 Bangla incl. a mixed-script posting), answers judged from titles before any search.
  v0 is now the DEV set. Protocol: docs/knowledge/evaluation-protocol.md. Lesson 8: docs/lessons/08-gold-v1/.
- Scorer prints a `lang:bn` slice; both sweep scripts accept a gold path (`sweep.py eval/gold_v1.yaml`).
- v1 results (nothing re-tuned): dense hit@1 0.73, hybrid 0.79 (MRR 0.86), hybrid + kind filter 0.94 (MRR 0.96),
  + rerank no gain. Bangla: bge-m3 0.67 vs nomic 0.00. Answers: 0 invalid citations, 94% cite a gold card.
- RRF weight 0.3 partly overfitted (0.3/0.5/1.0 tie on v1); kept, 0.5 is the candidate for later.
- Fix: answers now in the language of the question (2/6 Bangla were English before). Regression checked on v0/v1.
- README has a "Try it" quickstart; PLAN marks Phase 2 done; knowledge index updated.
Next (new session):
- Phase 3: MCP server. Start with concept lesson (MCP = tools/resources over stdio; official Python SDK), then
  `search_resources` tool over store.search_embedded with kind filter (LLM-free), stdio transport, test it from an
  MCP client. Then analyze_job_requirements (split pasted posting into requirements, search each, skills+tools
  kind filter; should lift posting recall@10 ~0.70).
- Owner answers Lesson 2-8 check questions (still open).
- Keep for later: re-check RRF weight 0.5 when the dev set grows (gold v2 ideas in the protocol doc).
Open decisions: repo license (MIT suggested), whether restating BD govt facts in own words is OK, whether an LLM
reranker is acceptable inside MCP tools (default: off; v1 shows no gain with kind filter).
State to know: Qdrant runs via `docker compose up -d` (auto-restarts); index = `cards__bge-m3`. Ollama models
used: bge-m3, qwen3.6:35b (default answers), qwen3-reranker-0.6b (toggle). qwen3:32b and qwen2.5:7b unused.

## Session 4e (2026-12-09)
Done:
- 2g done, Phase 2 (RAG core) complete. `src/pathway_atlas/answer.py`: retrieve (hybrid, 6 skills/tools + 3
  occupations via kind filters, optional rerank) -> qwen3.6:35b answer with [n] citations -> mechanical citation
  check -> source list + attribution from payloads. `uv run pathway-atlas ask "..."`, `eval-answers --llm ...`.
- Gold v0: qwen3.6:35b 0 invalid citations, 1% uncited sentences, every answer cites a gold card, 0.9 s;
  qwen3:32b similar but 7% uncited, 2.6 s. Out-of-scope (Dhaka salary) -> "not covered by the sources".
- embed() retries on Ollama 500 (happened while big models swapped in GPU memory). Lesson 7 written.
- Owner decision: reranker is a toggle (off by default).
Next:
- Owner answers Lesson 2-7 check questions.
- Before Phase 3: gold set v1 (new questions, incl. more postings and Bangla) to re-check tuned knobs.
- Phase 3: MCP server (search_resources first, stdio), LLM-free tools over store.search with kind filters.
Open decisions: repo license (MIT suggested), whether restating BD govt facts in own words is OK, whether an LLM
reranker is acceptable inside MCP tools (default: off).

## Session 4d (2026-12-09)
Done:
- 2f done: `src/pathway_atlas/rerank.py` (qwen3-reranker-0.6b via Ollama logprobs, 4 parallel requests, instruction
  presets generic/strict). `search --rerank N`, `eval-retrieval --rerank N --instruct ...`. Sweep:
  docs/lessons/06-rerank/sweep.py. Lesson 6 written.
- Result: reranker OFF by default (DECISIONS.md). Generic instruction hurts (hit@1 0.57); strict + kind filter
  0.93 vs 0.89 for hybrid + kind filter, at ~300 ms vs ~30 ms. Best cheap pipeline: hybrid + kind filter
  (hit@1 0.89, MRR 0.95, recall@10 0.85).
Next:
- Owner answers Lesson 2-6 check questions.
- 2g: cited answers: qwen3 (Ollama) generates an answer from hybrid top-k cards with [n] citations
  (source, URL, license, attribution); check citations point at retrieved cards.
- Later: gold set v1 (new questions) to re-check tuned knobs (TITLE_REPEAT, RRF_WEIGHTS, reranker).
Open decisions: repo license (MIT suggested), whether restating BD govt facts in own words is OK, whether an LLM
reranker is acceptable inside MCP tools (default: off; now also not worth it on gold v0).

## Session 4c (2026-12-09)
Done:
- 2e done: BM25 sparse vectors (`src/pathway_atlas/sparse.py`, own tokenizer, Qdrant IDF) + hybrid RRF in
  `store.py` (named vectors dense/bm25, prefetch + weighted RRF). `search --mode dense|sparse|hybrid` (default
  hybrid), `eval-retrieval --backend qdrant --mode ...` (repeatable). Re-run `uv run pathway-atlas index` after pulling.
- Plain RRF hurt top-1 (hit@1 0.86 -> 0.71). Sweep (docs/lessons/05-hybrid/sweep.py) chose title+2, weights
  (1, 0.3): hit@1 0.86, MRR 0.91 (= dense), recall@10 0.81 (was 0.75), postings 0.70 (was 0.59). Lesson 5 written.
- Tuned knobs to re-check on gold v1: TITLE_REPEAT, RRF_WEIGHTS (store.py).
Next:
- Owner answers Lesson 2-5 check questions.
- 2f: reranking with qwen3-reranker-0.6b (Ollama logprobs) on hybrid top 20-30; measure hit@1 and latency.
Open decisions: repo license (MIT suggested), whether restating BD govt facts in own words is OK, whether an LLM
reranker is acceptable inside MCP tools (default: off).

## Session 4b (2026-12-09)
Done:
- 2d done: Qdrant v1.20.3 in `compose.yaml` (localhost only; undo `docker compose down`, `rm -rf qdrant_storage/`),
  qdrant-client 1.20. `src/pathway_atlas/store.py` (build_index, search, search_vector; kind filter).
  New commands: `index`, `search "..." [--kind occupation]`, `eval-retrieval --backend qdrant [--oracle-kind]`.
- Qdrant numbers identical to brute force (hit@1 0.86, MRR 0.91). Oracle kind filter: hit@1 0.93, MRR 0.96,
  occupation hit@1 0.71 -> 1.00; postings unchanged (recall@10 0.59). Lesson 4: docs/lessons/04-qdrant/.
Next:
- Owner answers Lesson 2, 3, 4 check questions.
- 2e: sparse (BM25) + dense hybrid with RRF in Qdrant; re-score; expect SQL/exact-token misses to improve.
Open decisions: repo license (MIT suggested), whether restating BD govt facts in own words is OK, whether an LLM
reranker is acceptable inside MCP tools (default: off).

## Session 4 (2026-12-09)
Done:
- 2c done: gold set v0 `eval/gold_v0.yaml` (28 synthetic questions: 15 skill, 7 occupation, 6 BD-style posting
  snippets incl. Git/Linux/SQL; answers as source:kind:title, changelog in file). Scorer:
  `uv run pathway-atlas eval-retrieval [-m MODEL] [-v]` (brute-force cosine, hit@1/hit@5/recall@10/MRR, per type).
  Embedding helper `src/pathway_atlas/embed.py` (Ollama + cache in data/cache/embed/, nomic prefixes).
- Results: English tie (bge-m3 hit@1 0.86 MRR 0.91; nomic 0.89 / 0.92). Bangla check 4/4 vs 0/4 -> bge-m3 chosen
  (DECISIONS.md). Lesson 3: docs/lessons/03-gold-set/ (terms, results, what misses teach, check questions).
- Main weaknesses found: skills crowd out occupations (kind filter / reranker), exact tokens like "SQL" lose
  (BM25), postings recall@10 ~0.59 (split posting into requirements).
Next:
- Owner answers Lesson 2 and Lesson 3 check questions.
- 2d: dense search in Qdrant (docker), bge-m3 vectors + payload metadata, kind filter; re-score with eval-retrieval.
Open decisions: repo license (MIT suggested), whether restating BD govt facts in own words is OK, whether an LLM
reranker is acceptable inside MCP tools (default: off).

## Session 3 (2026-12-09)
Done:
- Phase 2 started (explored scope; sub-steps 2a-2g listed in chat: data in, chunking lesson, gold set v0, dense
  search in Qdrant, sparse+RRF, reranking, cited answers).
- Decision: all models served by Ollama only. bge-reranker-v2-m3 dropped (Ollama 0.40.13 has no rerank endpoint);
  optional LLM yes/no reranker via Ollama logprobs instead (logprobs verified working). Sparse side = BM25 (no model).
- 2a done: `uv init` (Python 3.12 via uv; undo: `uv python uninstall 3.12`), deps httpx + pyyaml.
  `uv run pathway-atlas fetch onet|esco` downloads into gitignored data/raw/.
  O*NET 31.0 text zip (CC BY 4.0, 28 occupations in SOC 15-12xx) and ESCO API slice (87 occupations under ISCO 25
  + 35). ESCO bulk page builds CSV via JavaScript (only an old v1.2.0 RDF link), so API used instead.
- ESCO skill descriptions fetched too (642 skills linked from ISCO 251/252/351; all have descriptions).
  ISCO 352 (broadcasting: sound/camera/video operators) found in the slice; excluded via KEEP_ISCO in esco.py.
- Reranker: Ollama has no rerank endpoint; 3 published Qwen3-Reranker GGUFs broken in Ollama (classifier head or no
  output.weight). `ollama create` from safetensors fails on Windows (needs MLX). Working fix: convert official weights
  ourselves with an explicit output layer -> Ollama model `qwen3-reranker-0.6b`, smoke test ranks correctly,
  ~15-25 ms/passage. Recipe + scripts: tools/reranker/. Build env, official weights and qwen3:0.6b removed
  after the build; only ~/models/qwen3-yesno-0.6b-q8_0.gguf (804 MB) kept to re-import without rebuilding.
- sources.yaml: onet + esco entries (license, attribution, sha256). Explainer: docs/knowledge/data-provenance.md.
- Product statement + job prep feature (Phase 5) added to README, PLAN, DECISIONS.
- 2b done: Lesson 2 (docs/lessons/02-chunking/): cards beat raw descriptions (hit@1 80% vs 40%, MRR 0.88 vs 0.60
  on 10 synthetic questions); long cards didn't hurt at ~225 words. Findings: 37 near-duplicate ESCO language
  descriptions; no Git/Linux in ESCO slice (O*NET tools fill it). `uv run pathway-atlas build-cards` ->
  data/processed/cards.jsonl: 957 cards (ESCO 71 occ + 642 skills, O*NET 28 occ + 216 tools), with
  source_id/url/license/attribution per card. Lesson check questions not yet answered by the owner.
Next:
- Owner answers Lesson 2 check questions (README section 5).
- 2c: gold set v0 (~20-30 posting-style questions, incl. Git/Linux/SQL) + retrieval scoring script; pick bge-m3 vs
  nomic-embed-text by numbers.
Open decisions: repo license (MIT suggested), embedding model (decide with gold set v0 in 2c), whether restating BD
govt facts in own words is OK, whether an LLM reranker is acceptable inside MCP tools (default: off).

## Session 2 (2026-12-09)
Done:
- Lesson 1 (embeddings, cosine similarity, vector search, context window): docs/lessons/01-embeddings/.
- Pulled embedding models into host Ollama: nomic-embed-text, bge-m3 (undo: `ollama rm <name>`).
- Throwaway stdlib demo compared both models + keyword baseline on 10 synthetic docs.
- Lesson README deepened (worked examples, exact commands); demo.py got CLI options (-q, -m, --add-doc, ...).
- Lesson 1 check: PASSED (4/4 after one correction: cosine divides by the *product* of lengths, not the sum).
- Phase 1 survey done: docs/research/phase1-data-survey.md (31 sources: 8 GREEN, 3 YELLOW, 20 RED; incl. LinkedIn,
  Next Jobz, Facebook/Instagram on user request). Spot-checked O*NET (CC BY 4.0) and data.gov.bd (print-only) myself.
- Owner decisions recorded in DECISIONS.md: ICT/software slice, NC sources allowed, no permission letters (NSDA
  link-only), paste-in job postings, Wikimedia contact = repo URL later. NSDA "written permission" clause verified
  in an NSDA ICT CS PDF. Installed poppler-utils (PDF text tools; undo: `sudo apt remove poppler-utils`).
- NSDA rule revised to two-tier (public metadata / local on-demand full text); fetch tool planned for Phase 3.
- data/catalog/nsda-ict.yaml: 231 NSDA ICT docs (70 CS, 25 curricula, 62 CBLM, 73 assessment, 1 other), metadata +
  url + sha256 only, all access: local_only. Spot-checked 2 checksums. Includes AI standards (AI-Assisted Workplace
  Solutions L4, AI in Immersive Technology L6). Known issues in entry notes (DEMO placeholder, scanned covers,
  code mismatches). data/sources.yaml started.
- Freshness finding: ESCO API has no generative-AI / LLM / prompt-engineering skills; plan an own-words
  "AI-era skills" layer + dated documents + paste-in postings for current demand.
Next:
- Phase 2 start: write data/sources.yaml entries (ESCO, O*NET ICT subset), then lesson on chunking + metadata.
Open decisions: repo license (MIT suggested), embedding model (bge-m3 early favourite; decide with gold set),
whether restating facts from BD govt pages in our own words is OK (survey open question).

## Session 1 (2026-12-09)
Done:
- Surveyed machine; WSL2 Ubuntu-26.04 works. Passwordless sudo in WSL (/etc/sudoers.d/user6; undo: delete file).
- ~/.wslconfig: 40GB RAM, mirrored networking, autoMemoryReclaim (undo: delete file, `wsl --shutdown`).
- Installed in WSL: build-essential, make, curl, unzip, jq, docker.io + compose v2, gh, nodejs 22, uv, Claude Code.
- gh logged in as SrothJr. Remote Control (claude remote-control in tmux) confirmed working from CachyOS browser.
- Repo scaffolded; private repo https://github.com/SrothJr/pathway-atlas created.
- Installed 11 reviewed skills from mattpocock/skills into .claude/skills (see SOURCE.md). `teach` skill deliberately
  NOT in this repo: it generates a lessons workspace; use it from a separate folder if wanted.
- Run /setup-matt-pocock-skills once (choose GitHub issues as tracker) before using /to-spec or /to-tickets.
Next:
- Phase 0 lesson: embeddings and vector search demo.
- Then Phase 1 data feasibility survey (use a subagent).
Open decisions: repo license (MIT suggested), embedding model choice, corpus domain slice.
