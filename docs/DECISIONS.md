# Decisions

- 2026-12-09 Independent project, not coupled to HyperLearn.
- 2026-12-09 English-first; Bangla deferred.
- 2026-12-09 Local-first on Ollama; no Anthropic API key.
- 2026-12-09 Open-ended timeline; start with ~200-document corpus.
- 2026-12-09 Data sources undecided; feasibility survey first; synthetic data labeled.
- 2026-12-09 Public repo eventually; create private, audit, then flip public.
- 2026-12-09 Commit identity: SrothJr + GitHub no-reply email; no Claude co-author or attribution lines.
- 2026-12-09 MCP server is retrieval/structured-data only; the user's own agent does reasoning.
- 2026-12-09 Remote access: Claude Code Remote Control in tmux instead of Tailscale/SSH (slot rules, no admin).
- 2026-12-09 First corpus slice: ICT/software careers (where the owner and expected users are looking).
- 2026-12-09 Project is non-commercial for now: NonCommercial-licensed sources (e.g. MIT OCW, Khan Academy) allowed.
  Every source's license is recorded in sources.yaml so NC sources can be removed if that changes.
- 2026-12-09 No permission letters to NSDA/BTEB for now. NSDA documents (copyright page requires written
  permission for reproduction) use a two-tier rule, replacing the earlier "link-only" rule:
  1. Public/shared layer: only metadata (title, code, level, official URL, checksum) in data/catalog/ plus short
     factual notes in our own words. No copied passages, no close paraphrase of whole documents.
  2. Local layer (`access: local_only`): full text is fetched on demand from the official URL by the user's own
     machine, indexed and cached locally (gitignored), and never committed, logged to outside services or served
     to others. A hosted/remote deployment must refuse local_only sources and return link + facts instead.
  Rationale: the user's machine reading the publisher's file is like the user reading it; redistribution by the
  project is what the notice forbids. Not legal advice; revisit if NSDA objects or the project goes commercial.
- 2026-12-09 Job postings: no scraped or stored corpus (all BD job sources RED). analyze_job_requirements works on
  posting text the user pastes at query time (never logged or stored) and matches against ESCO/O*NET skills.
  Labeled synthetic postings for tests/eval.
- 2026-12-09 Wikimedia API contact: the public repo URL, once the repo is public. Not needed for the first slice.
- 2026-12-09 Single point of responsibility for models: every model (embeddings, reranking, generation) runs in
  Ollama. No PyTorch/sentence-transformers or custom model serving in the project. Ollama 0.40.13 has no rerank
  endpoint, so `bge-reranker-v2-m3` (cross-encoder) is dropped. Reranking, if gold-set numbers show it helps, uses an
  LLM yes/no judgement read from Ollama logprobs (Qwen3-Reranker build if a trustworthy one exists, else a qwen3
  model). Reranking stays optional and off by default in MCP tools (MCP must not depend on a server-side LLM).
- 2026-12-09 Reranker (replaces the "Qwen3-Reranker build if trustworthy, else a qwen3 model" part above): the owner
  wants a reranker. We use the official Qwen3-Reranker-0.6B (Apache 2.0), converted by us to GGUF with an explicit
  output layer and imported into Ollama as `qwen3-reranker-0.6b` (recipe: tools/reranker/README.md). Scored with
  P(yes)/(P(yes)+P(no)) from Ollama logprobs; ~15-25 ms per passage. Published GGUF builds were all broken in Ollama.
  Fallback if it scores poorly on the gold set: a separate llama.cpp rerank server with bge-reranker-v2-m3 (accepting
  a second model service). Fine-tuning our own reranker: later, only with our own labelled data.
- 2026-12-09 Product statement: "Paste a job posting (and your CV): get a cited gap analysis, an ordered Bangladesh-aware learning path, and skill-targeted practice for that role, all running privately on your machine."
  The value is structure + the user's own fresh input, not data volume: static sources (ESCO/O*NET/NSDA) are the
  slow-changing map; the pasted posting supplies current demand and tools. No scraping.
- 2026-12-09 Job prep feature (Phase 5): skill-targeted practice for the pasted posting. MCP tool returns cited
  material + level + links to open-licensed question sets; the user's agent generates questions (labeled
  AI-generated), keeping MCP LLM-free. Commercial guide books / scraped question banks are RED. A license survey of
  open question sources runs before Phase 5.
- 2026-12-09 Embedding model: bge-m3 (via Ollama). Gold set v0 (28 English questions) showed a tie with
  nomic-embed-text (hit@1 0.86 vs 0.89, MRR 0.91 vs 0.92, within one question). A 4-question Bangla check decided
  it: bge-m3 4/4 right at rank 1, nomic-embed-text 0/4 (English-only). Cost: 1024 dims, ~3x slower embedding.
  Details: docs/lessons/03-gold-set/README.md. Revisit if gold set v1 shows a clear English gap.
- 2026-12-09 Vector store: Qdrant v1.20.3 (pinned) via compose.yaml, bound to localhost only, data in
  ./qdrant_storage (gitignored). One collection per embedding model (`cards__<model>`); point id = uuid5(card id);
  payload = full card (so hits are citable) with keyword indexes on kind and source_id. MCP tools pass a kind filter
  matching their purpose instead of classifying questions (oracle run: occupation hit@1 0.71 -> 1.00).
- 2026-12-09 Hybrid retrieval default: dense (bge-m3) + BM25 sparse in the same Qdrant collection (named vectors
  "dense" and "bm25"), fused with weighted RRF (dense 1.0, sparse 0.3), card title repeated 2 extra times in the BM25
  text. BM25 computed by our own tokenizer (src/pathway_atlas/sparse.py, crc32 token ids, no stemming), IDF by
  Qdrant. Gold v0: hit@1/MRR equal to dense (0.86/0.91), recall@10 0.75 -> 0.81, posting recall@10 0.59 -> 0.70.
  Plain equal-weight RRF was worse at top-1 (0.71). Tuned on gold v0: re-check on gold v1.
- 2026-12-09 Reranker stays OFF by default (code kept: src/pathway_atlas/rerank.py, `--rerank N`). Gold v0: with
  the generic instruction it hurt (hit@1 0.86 -> 0.57); with a strict instruction + kind filter it gained one
  question (0.89 -> 0.93) at ~10x latency (~300 ms vs ~30 ms per query). The kind filter alone fixes occupation
  questions. Default instruction when used: "strict". Revisit with gold v1 or a stronger reranker.
- 2026-12-09 Reranker as a user toggle: off by default, available as `--rerank N` on search/ask/eval (owner
  decision). Best used together with a kind filter (Lesson 6).
- 2026-12-09 Cited answers (2g): generation model qwen3.6:35b via Ollama (think off, temperature 0). Gold v0: all
  answers cited, 0 invalid citations, 1% uncited sentences, 0.9 s per answer (qwen3:32b: 7%, 2.6 s). Retrieval for
  answers = hybrid top 6 skills+tools + top 3 occupations (kind filters). Source list, URLs and attribution are
  built by code from card payloads, never by the model. Answers outside the sources: "not covered by the sources".
  The generator lives in the RAG app/agent layer; MCP tools stay LLM-free.
- 2026-12-09 Evaluation protocol: gold v0 = dev set (tuning), gold v1 = held-out test set (measure only; 33
  synthetic questions incl. 6 Bangla, 10 postings). Rules in docs/knowledge/evaluation-protocol.md. v1 confirmed
  bge-m3 (Bangla hit@1 0.67 vs nomic 0.00), hybrid > dense (0.79 vs 0.73), kind filter (0.94), reranker no gain
  with filter. RRF weight 0.3 partly overfitted to v0 (0.3/0.5/1.0 tie on v1); kept 0.3, candidate 0.5 to
  re-check when the dev set grows.
- 2026-12-09 Answers are written in the language of the question; skill/tool/job names stay as in the sources.
  (Found on v1: 2 of 6 Bangla questions were answered in English; requirement fix, not score tuning.)
- 2026-12-09 MCP server (Phase 3): official Python SDK `mcp` 2.3 (`MCPServer`, v2 name of FastMCP), stdio first,
  started as `pathway-atlas mcp`. First tool `search_resources`: hybrid search, no reranker, optional kind filter,
  limit 1-25, structured output with url/license/attribution per card, read-only + idempotent annotations.
  Clarifies the "no server-side LLM" rule: embedding models (bge-m3) are allowed in tools; text generation is not.
  Errors meant for the client's model are raised as `ToolError`; other exceptions stay in the server log.
- 2026-12-09 `analyze_job_requirements` (Lesson 10): ranking = whole-posting hybrid search (skills/tools) +
  occupation kind filter; the rule-based requirement split is a per-requirement breakdown, NOT a re-ranking.
  Split + round-robin merge: dev v0 postings recall@10 0.70 -> 0.77 (noise-level, 6 questions), held-out v1
  0.70 -> 0.62, MRR 0.95 -> 0.65. Protocol slip: the dev choice was not written down before the v1 run; the
  decision rests on dev alone (no clear gain), and v1 was not used to tune the splitter. Candidate to re-test
  with long multi-line postings in gold v2 (one synthetic long posting suggests the split helps there).
- 2026-12-09 PRE-REGISTERED (written before any long-posting search was run): split vs whole on long postings.
  Sets: 8 long postings added to gold v0 (dev, type long_posting); gold v2 = new held-out set of 10 long postings.
  Methods: A = whole-posting hybrid search; B = split + round robin (Lesson 10 compare.py); C = everything the
  shipped analyze_job_requirements returns (occupations + matches + per-requirement matches).
  Primary metric: equal-budget recall (B and C vs A at the same number of cards). Secondary: recall@10, MRR (B vs A).
  Dev: bug fixes to the splitter allowed (wrong lines searched/set aside), no knob-chasing; code frozen before v2.
  v2 measured once. Rule: if C beats A by >= 0.10 equal-budget recall on v2 (dev agreeing), Phase 5 gap analysis
  uses the per-requirement breakdown as its main input. If B also has recall@10 >= A and MRR drop <= 0.05 on v2,
  candidate: round-robin `matches` for postings with >= 6 requirements. Otherwise keep the current design.
- 2026-12-09 RESULT of the pre-registered long-posting test (Lesson 11; code frozen at ea967da before the run):
  v2 (10 long postings, measured once): C vs A equal-budget recall 0.60 -> 0.73 (dev 0.57 -> 0.78) -> Phase 5 gap
  analysis uses the per-requirement breakdown (`requirements`) as its main input. B: recall@10 0.28 -> 0.33 but
  MRR 0.74 -> 0.63 (drop > 0.05) -> `matches` stays the whole-posting ranking. Bangla v2 posting worse
  (0.58 -> 0.42): not tuned on; candidate for the next dev set.
- 2026-12-10 get_prep_material (Lesson 12): skill linked to a card + cross-source twins; job linked to the best
  ESCO and the best O*NET occupation; `importance` reported PER SOURCE (ESCO essential/optional, O*NET in
  demand/hot technology), never merged; it is importance, not proficiency level (O*NET level anchors = later
  ingest). Evidence sentences are written by code from card fields. Practice sources are LINK-ONLY, from
  data/prep_sources.yaml, GREEN only (license survey docs/research/prep-sources-survey.md, re-checked: repo
  licenses via GitHub API, URLs opened). YELLOW (NC, unlicensed, all-rights-reserved) stays out for now.
- 2026-12-10 Owner: Bangla is low priority. Never compromise English quality (retrieval, splitting, linking,
  eval choices) to add or improve Bangla support. Existing Bangla behaviour stays only where it costs nothing.
- 2026-12-10 compare_occupations instead of compare_pathways (Lesson 13): comparing BD study routes needs program
  data (fees, duration, entry rules) with no open source; synthetic numbers would be fabricated facts.
  compare_occupations compares 1-4 jobs (ESCO essential skills, O*NET in-demand tools, O*NET Job Zone) and marks
  requirements known by EXACT card match only. Skill linking: confidence exact > contains > uncertain (rank
  breaks ties); uncertain links never count as known; twins also via acronym ("CSS" ~ "Cascading style sheets
  CSS") and vendor prefix ("Oracle Java"). compare_pathways stays open until real program data exists.
- 2026-12-10 HTTP transport (Lesson 14): `pathway-atlas mcp --http` = Streamable HTTP at 127.0.0.1:8000/mcp,
  stateless, JSON responses, LOOPBACK ONLY (SDK DNS-rebinding protection is automatic there; other hosts are
  refused until auth + rate limits exist). Embedding cache writes are atomic (parallel requests). Hosted-mode
  prerequisites listed in Lesson 14 section 5 (auth, allowed hosts, no on-disk vectors of user queries).
- 2026-12-10 Prerequisite graph edge sources (Lesson 15): now = (1) ESCO hasEssentialSkill edges kept only after
  review, source esco, CC BY 4.0; (2) O*NET stepping stones (related job AND higher Job Zone), job -> job, source
  onet, CC BY 4.0; (3) hand-written edges for core ICT skills, each with a one-line reason, owner-reviewed, labeled
  `hand-written`. Never: broaderSkill / optional / related turned into prerequisites. (4) AI-proposed edges are
  acceptable in principle to the owner if a human approves each one and it stays labeled AI-generated; deferred
  to a later step (generated offline only, never inside an MCP tool).
- 2026-12-10 Graph store (Lesson 16): SQLite file data/processed/graph.sqlite (gitignored, derived), one `edges`
  table (before_id, after_id, type prerequisite|stepping_stone, source, confidence, reason, reviewed_by). Our edge
  files are committed: data/graph/prerequisites.yaml (hand-written) and data/graph/esco_needs_review.yaml (card ids
  + our keep/drop review, no ESCO text). O*NET stepping stones are computed by rule (related + higher Job Zone).
  Build fails, writing nothing, on cycles, unknown ids, duplicates, missing reasons, occupation prerequisites.
- 2026-12-10 check_prerequisites (Lesson 17): known skills (confident links only) cut the backward walk, so their
  own prerequisites count as known; target and known skills count as all their twin ids; an `uncertain` target
  gets no path (status target_uncertain); a target with no incoming edges is `no_graph_data`, never "no
  prerequisites". Every step carries source, confidence, reason and reviewed_by.
- 2026-12-10 plan_learning_path is an MCP tool (Lesson 18), not only an agent step: merging is deterministic and
  LLM-free. One backward walk from all targets; twins collapse to the id the graph edges use; ties: most-needed
  first, requested targets after plain prerequisites. Skipped targets carry a reason. Stepping stones (O*NET) and
  Job Zone added when a job is given. No durations/costs (no open BD course data).
- 2026-12-10 BD exam syllabi (docs/research/bd-exam-syllabi.md, official sources only): no page has an open
  license, so every exam is YELLOW: syllabus FACTS (subjects, marks, topic list) in our own words + link to the
  official page, re-checked each recruitment round; never store syllabus text or question papers; guide books and
  coaching sites stay RED. Clearest bank IT source: Bangladesh Bank Assistant Director (ICT), notice 95/2026.
  Phase 5 job prep may use a hand-written exam-facts file (exam, owner, url, own-words topics, marks,
  verified date, skill tags) as context. Not built yet.
- 2026-12-10 Owner: international software first. Bangla AND Bangladesh-specific context (exam syllabi, NSDA,
  BD employers) are optional layers, not priorities; software skills, docs and requirements are international.
  Knowledge sources: public is not the same as openly licensed. Index (store + serve excerpts) only openly
  licensed docs; others link-only. Checked via GitHub API: huggingface/transformers, course, hub-docs, diffusers,
  peft = Apache-2.0; anthropics/claude-cookbooks = MIT; anthropics/courses = NOASSERTION (archived);
  anthropics/prompt-eng-interactive-tutorial = no license (link-only). Anthropic's docs site licence not checked
  (link-only until checked). Repo licence covers docs inside the repo unless a file says otherwise (check per
  repo before ingest).
- 2026-12-10 Agent loop (Lesson 19): hand-written ReAct loop in the CLIENT (`pathway-atlas agent`), qwen3.6:35b
  via Ollama, temperature 0, our MCP server over stdio, max 8 turns, tool results cut at 12k chars. Citation check
  in code (urls must appear in tool results; scheme/trailing slash ignored) + at most ONE repair turn; leftovers
  reported. No prompt tuning on the 5 try questions; an agent gold set comes first.
- 2026-12-10 Agent evaluation (Lesson 20): agent gold set split 10 dev (eval/agent_gold_dev.yaml) + 10 test
  (eval/agent_gold_test.yaml), mechanical checks (`eval-agent`). Prompt v3 + RED-source repair guard chosen on dev
  alone (6 -> 9/10), frozen in commit 4c9fa11 before one test run (7 -> 8/10). RED names live in agent.RED_NAMES
  (from the license survey) and are checked in code, not just asked for in the prompt.
- 2026-12-10 Reproducible cards (Lesson 21): ESCO skill-link lists are sorted (case-insensitive) in build-cards,
  because the API returns them in varying order and card text keeps only the first 15. try_shuffle.py is the
  regression check. New baselines after rebuild: retrieval unchanged within noise; agent dev 8/10, test 7/10.
  Agent eval is not repeatable at temperature 0: compare agent changes over 2-3 runs per side.
- 2026-12-10 Errors and settings (Lesson 22): service addresses come from OLLAMA_HOST (Ollama's own variable and
  forms) and QDRANT_URL, defaults localhost; the agent forwards both to the MCP server subprocess. The CLI turns
  known failures into one `error: ... Fix: ...` line; unknown errors keep the traceback (PATHWAY_ATLAS_DEBUG=1:
  always). `doctor` command for setup checks. Agent's MCP server stderr goes to data/cache/logs/mcp-server.log.
- 2026-12-10 Agent comparisons (Lesson 23): `eval-agent --repeat 3` on both sides, same session. Better only if new
  worst run >= old best run, or a case goes always-fail -> always-pass with none going back; otherwise a tie, keep
  the simpler version. Baseline: dev runs 8/8/8, test 6/8/8.
- 2026-12-10 Posting router (Lesson 24): a pasted posting (2+ bullet/numbered lines) is detected by a regex in
  agent.py, and a note telling the model to use analyze_job_requirements first is added to the system prompt.
  Rule-based, no LLM. RED repair quotes the offending lines; if a RED name survives the repair, the code removes those
  lines and records them (`red_removed`). New baselines: agent dev 10/10/10, test 8/8/8.
- 2026-12-10 License: MIT for code and synthetic data (LICENSE, pyproject). Downloaded third-party data keeps its own
  license and is never committed.
- 2026-12-10 LLM reranker inside MCP tools: allowed as an opt-in. Off by default (tools must work without a
  server-side LLM); the user turns it on from the frontend (a setting/tool parameter once the frontend exists).
- 2026-12-10 YELLOW sources (prep-sources-survey.md): allowed as link-only entries. We write each course card
  ourselves from facts (topics, level, length, prerequisites, skills it maps to) plus the link; no text copied or
  closely paraphrased, verdict YELLOW, source and license recorded in data/prep_sources.yaml. Their curricula may
  be used as topic checklists; our own practice questions are written fresh. Provenance is never hidden.
- 2026-12-10 Practice sources v2: get_prep_material returns GREEN and YELLOW sources, each with `verdict` and a `use`
  rule (YELLOW: link only, never quote). Added 7 GREEN open alternatives to RED sites and 10 YELLOW courses
  (red-alternatives-survey.md). NeetCode not listed (repo name trips the RED guard; its list points to LeetCode);
  its pattern names may serve as a topic checklist. Codewars added to RED_NAMES. The tool's docstring is kept
  word-for-word, because rewording it moved unrelated dev cases (see evaluation-protocol.md). Baselines: agent dev
  10,9,9, test 9,9,9.
- 2026-12-10 Eval (Lesson 25): `no_red` counts code-removed RED lines as failures (measure the model, not the
  safety net); gold `tools_all`; dev v0.2 adds d11-d14. Tried and rejected: a posting-note sentence sending
  "how do I prepare" to get_prep_material (dev 14,13,14 -> 11,11,12).
- 2026-12-10 RED names (Lesson 26): the model adds famous practice sites from memory even with tool sources in hand;
  prompt text (L25) and a practice nudge (L26) did not change that. The code layer (guard -> repair -> line
  removal) is the protection; `first_draft` records how often it is needed. Practice nudge rejected (tie).
- 2026-12-10 Job prep mode (Lesson 27): built as a WORKFLOW (`pathway-atlas prep`), not by prompting the agent:
  code calls analyze_job_requirements -> plan_learning_path -> get_prep_material per gap skill, renders the cited
  facts itself, and the model writes only the practice set (no urls given or allowed). Order: practice set first,
  mock interview (question -> user answer -> feedback) next session. Requirement lines -> skills by rule-based
  `jobs.pick` (exact name, else names mentioned in the line, else none = reported), run client-side in `prep` on
  local cards. Rejected: exposing it as a `named` field in analyze_job_requirements (agent dev d12 lost its
  citations every run; A/B confirmed). MCP tool output unchanged this session.
- 2026-12-10 Agent eval (Lesson 28): every `--repeat` run starts on a fresh model load (unload, keep_alive 0);
  runs record Ollama version + model digest. Warm-load repeats were not independent (d04 failed for a whole load,
  passed after a reload). New baselines on Ollama 0.40.21: dev 15/16 (d15), test 8/10 (t03, t08), 5 identical
  runs each. `eval-prep` (eval/prep_gold.yaml) scores prep's skill picking: 7/8 (p05 = Kotlin data gap).
- 2026-12-10 Mock interview (Lesson 29): `pathway-atlas interview`, a code-driven loop on top of prep's tool
  steps; separate interviewer and grader calls with Ollama structured output; verdicts good/partial/wrong/no
  answer; nothing saved. Grader checked on clear-cut cases only (eval-grader 10/10 x3).
- 2026-12-11 Map gaps (Lesson 31): skills ESCO/O*NET lack are added two ways. (1) O*NET tools without hot/in-demand
  flags via an allowlist (data/cards/onet_extra_tools.yaml), still cited to O*NET. (2) Our own cards
  (data/cards/hand_written.yaml, source_id=hand-written, url = official docs, reviewed_by claude-draft -> owner) only
  when no source has the skill. Hand-written cards describe; they never count as importance evidence. Rejected:
  dropping the O*NET filter (~1,100 obscure tools), hand-written-only (weaker citation where O*NET has the tool).
- 2026-12-11 Per-item review flag: a hand-written card or edge may set its own `reviewed_by`, overriding the file
  value, so drafts can be added next to owner-approved items. ruff is a dev dependency; old style findings are
  not mass-fixed.
- 2026-12-11 Agent workflow checks in code, not prompt wording (Session 17): a question mentioning practise/practice
  that finishes without get_prep_material gets ONE nudge to call it; an answer with no citations while the tool
  results had urls gets the existing single repair turn (only answers < 300 chars count as declines). Interview
  shows a short fact block by default (`--details` = full). pytest is a dev dependency; tests/ uses synthetic data.
- 2026-12-11 Unsourced sites (Lesson 32): named-from-memory resources are measured with a fixed list of well-known
  learning sites (agent.KNOWN_SITES), flagged when named but in no tool result. Counted in eval-agent, not pass/fail,
  nothing removed. Rejected: flagging every capitalized name (mostly noise). Same session: unsourced names in the
  first draft join the single repair turn (dev 6 -> 3 answers, only false alarms left). Interview summary keeps
  skipped / not-reached skills with their practice links.
- 2026-12-11 Repo made public after an audit (no secrets, no third-party data, synthetic sets labeled; NSDA catalog
  = titles/links only, owner OK). CI on GitHub Actions: ruff + pytest only (no Ollama/Qdrant); pytest collects tests/.
- 2026-12-11 Demo UI (owner asked: terminal output too cluttered to record). `pathway-atlas web`: Starlette + uvicorn
  (already installed via the MCP SDK, now declared) + one static HTML page with plain JS, no build step, no CDN,
  127.0.0.1 only. Two requests: /api/plan (tools only, ~1.5 s) then /api/practice (the one model call, ~6 s).
  Model Markdown is HTML-escaped before rendering. Rejected for now: Streamlit/Gradio (heavy deps, less control).
- 2026-12-11 Retrieval: hand-written cards' "It goes with: ..." sentence is left out of the indexed text
  (store.index_text; dense + BM25), kept in the card text the agent reads. It named other cards and pulled
  neighbour queries (FastAPI over RESTful API). Dev v0 hybrid hit@1 0.75 -> 0.78; v1 measured once 0.70 -> 0.76.
  Rejected: dropping all relation lines (dense worse), plural folding in BM25 (sparse worse on occupations).
  Dev gold label for "Android app development" left as Google Android only (Android Studio not added).
- 2026-12-11 Agent held-out set is now eval/agent_gold_test_v2.yaml (10 synthetic cases, written before any run,
  committed unchanged; owner delegated the review). The old test set stays for comparison only.
- 2026-12-11 Agent baseline reset to dev 15, test 9, v2 8 (repeat 3). Old code + old index re-run on the restarted
  Ollama server gave the same 15/9, so the earlier 16/10 depended on the server session, not on code.
- 2026-12-16 Agent: the prep nudge (call get_prep_material before answering) is triggered by the DRAFT as well as
  by the word "practise": a draft naming urls / KNOWN_SITES / RED names that no tool returned is sent back with tools
  (agent.prep_nudge), and that draft is removed from the conversation (kept, its urls were copied into every
  rewrite, dev d15). Rejected: more question keywords ("learn", "link", "site"), which would fit the dev wording
  only. Undo: revert agent.prep_nudge and the loop change.
- 2026-12-16 O*NET tool cards cite https://www.onetonline.org/search/tech/example?e=<tool name> (per-tool page; hot
  tools redirect to the Hot Technologies page; unknown name = 404) instead of onetcenter.org/database.html. O*NET
  has no tool id, so the name is the key. All 220 checked 200 on 2026-12-16. The live page shows current O*NET
  data, our cards database 31.0. Rejected: the category page (find/descriptor/result/2.E.7.e, ~68 tools each).
  Hand-written cards already return their official doc url via get_prep_material (no change). Undo: the url line
  in ingest/cards.py, then build-cards + index.
- 2026-12-16 Official docs as practice sources: every O*NET tool card with no other source gets its vendor's or
  project's own docs page in data/prep_sources.yaml (146 entries; kind docs, verdict YELLOW = link only, vendor
  terms not reviewed; owner reviewed all 146 on 2026-12-16). Rule-based selection, not by eval case. Not added: 21 generic
  categories / customer-only docs, 14 urls that block automated checks (403/406/202; owner may check by browser).
  New optional field card_ids (exact card match): the term "c" would also match "C#"/"C++".
- 2026-12-16 Twin titles ignore a trailing "software" or "CI" (prep.base_title). Over all 970 cards this adds
  exactly 2 twin pairs (Ansible, Jenkins), both correct. Undo: GENERIC_SUFFIX in prep.py.
- 2026-12-16 Url safety net (owner chose it over citation ids): after the repair turn, urls not in any tool result
  are removed in code (agent.strip_unknown_urls; Markdown links keep their text, bracketed citations go) and
  reported as urls_removed. eval-agent counts them as no_unknown failures (same rule as RED lines), so the net
  protects users without moving any score. Citation ids ([S1] -> url in code) stay a possible later step.
- 2026-12-16 Exercise requests with no tool call (v05): owner chose a draft check over more question keywords or a
  prompt line. Rule (code, no LLM): no tool called + draft has a code block or 3+ numbered practice items ->
  nudge to call get_prep_material. Plain numbered steps do not count. Reproduced on dev d21 first.
- 2026-12-16 Held-out v3 replaces v2 (owner: write v3 before the citation-id change). v2 reached 10/10 after fixes
  were measured on it. v3 baseline 8/10 on unchanged code; v2 is kept and still reported.
- 2026-12-17 Citation ids ([S1] -> url in code) not adopted (owner): dev 20/22 at best against 21/22 with urls
  visible + the url safety net. d02 stays a known failure, handled by the safety net. Revisit only with a design
  that tells the model what each source is without showing the url (e.g. source titles), measured on dev first.
- 2026-12-17 MAX_STEPS 8 -> 12: the model makes one tool call per turn; 5 gap skills need ~10 turns (dev d24, v3 w09).
- 2026-12-17 Tracing: OpenTelemetry API only in our code (Apache-2.0), off unless ATLAS_TRACING=1; text only with
  ATLAS_TRACE_CONTENT=1. Viewer Phoenix (Elastic License 2.0, source-available; self-use only, commented out in
  compose.yaml with its telemetry turned off). Langfuse self-host deferred (7 containers, 16 GiB).
- 2026-12-17 Eval rows keep tool_texts (what the model saw) so a faithfulness judge can grade cached runs.
