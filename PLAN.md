# Pathway Atlas: Plan

Open-ended timeline; we move when the learner (the user) is ready. Each phase = lessons + a working deliverable.

## Product (north star)
Paste a job posting (and your CV): get a cited gap analysis, an ordered Bangladesh-aware learning path, and skill-targeted practice for that role, all running privately on your machine.
Freshness comes from the user's pasted posting/CV; our data is the slow-changing map (occupations, skills,
prerequisites, BD credentials). Every phase is checked against this.

## Principles
Layered build; evaluation from day one; every claim cited; synthetic data always labeled; small corpus (~200 docs) first.

## Stack (initial choices)
Python 3.12 + uv, Ollama (qwen3 family) for generation, BGE-M3 for embeddings (chosen in 2c, multilingual),
Qdrant (hybrid dense+sparse), Postgres/SQLite for structured data, optional LLM yes/no reranker via Ollama
logprobs (all models served by Ollama only), FastAPI,
official Python MCP SDK, hand-written agent loop then LangGraph, Langfuse/Phoenix tracing, Ragas + own gold set.

## Phases
0. Foundations: environment (done in session 1), repo, skills, first lesson (embeddings, vector search, context window).
1. Data feasibility survey: public sources, licenses, gaps. Nothing scraped until approved.
2. (Done 2026-12-09, Lessons 2-8) RAG core (first slice): cited Q&A over a small corpus, tuned for posting-style questions (skill -> jobs, gaps). Chunking, metadata, dense vs sparse, RRF, reranking, citation prompting.
3. MCP server (mostly done 2026-12-10, Lessons 9-14). Done: search_resources, analyze_job_requirements,
   get_prep_material (cited material + per-source importance + GREEN link-only practice sources; no LLM),
   compare_occupations (instead of compare_pathways, which waits for real BD program data), stdio + Streamable HTTP
   (loopback only). Open: fetch-on-demand for `access: local_only`
   catalog sources (e.g. NSDA): local server downloads from the official URL, verifies sha256, extracts text,
   caches under a gitignored dir; disabled in hosted mode (see DECISIONS.md); hosted mode (auth, Lesson 14).
4. (Mostly done 2026-12-10, Lessons 15-18) Structured data + prerequisite graph (started 2026-12-10, Lesson 15: open data has almost no skill-order
   edges for core ICT skills; edge sources to decide: filtered ESCO "needs", O*NET stepping stones, hand-written,
   AI-proposed + reviewed). Decided: ESCO reviewed + O*NET stepping stones + hand-written; AI-proposed later.
   Done (Lesson 16): SQLite graph (`build-graph`, `graph-show`), 32 hand-written + 30 ESCO prerequisite edges,
   63 O*NET stepping stones, cycle/id/duplicate checks. Done (Lesson 17): check_prerequisites MCP tool.
   Done (Lesson 18): plan_learning_path MCP tool (one order for many gap skills + Job Zone + stepping stones).
   Phase 4 deliverable complete 2026-12-10; open: owner review of edge files, grow edges from real postings.
5. Agentic workflow (started 2026-12-10, Lesson 19: raw ReAct loop `pathway-atlas agent` done; Lesson 20: agent
   gold set 10 dev + 10 test, `eval-agent` scorer, prompt v3 + RED guard, test 7 -> 8/10): raw ReAct loop, then LangGraph; personalized study plans with cost, duration, confidence, sources.
   Done: job prep workflow (`prep`, web UI) and mock interview (`interview`); Sessions 20-23 (2026-12-16):
   draft-triggered prep nudge, per-tool O*NET citations, 146 official-doc sources (owner reviewed), url safety
   net; Session 24: exercise nudge (dev 21/22, v2 10/10). Open: LangGraph version, study
   plans with cost/duration. Job prep mode: per gap skill, the agent generates practice questions / mock interview / answer feedback from
   get_prep_material (labeled AI-generated). Skill-targeted, not the employer's real exam.
   Before this phase: license survey of open interview/exam question sources (subagent) and BD exam syllabi
   (facts in own words only; scraped question banks and guide books are RED).
   Done 2026-12-10: docs/research/prep-sources-survey.md (Session 5d) + docs/research/bd-exam-syllabi.md.
6. Evaluation and hardening: gold set (incl. paste-a-posting cases), regression tests, tracing, ablations, latency.
   Started: gold sets (retrieval v0/v1/v2, agent dev/test, prep, grader), eval-agent --repeat 3, CI (ruff + pytest),
   docs/eval-report.md (2026-12-11). Done: retrieval hit@1 regression, fresh agent test set v2, 41 unit
   tests (Sessions 19-23), held-out v3 (Session 24), research notes for the faithfulness judge and
   tracing (Session 25); Session 26: optional OTel tracing, tool_texts in eval rows, MAX_STEPS 12 (v3 9/10).
   Open: faithfulness judge (steps 2+), first real trace in Phoenix, latency. Ordered backlog: docs/STATUS.md (newest).
7. Showcase: README, architecture diagrams, demo video, eval report, demo UI; later HyperLearn adapter and Bangla.
   Mostly done 2026-12-11: repo public, README (Mermaid diagram, results, roadmap, demo video), eval report, local
   web UI (`pathway-atlas web`). Open: HyperLearn adapter, Bangla, hosted read-only MCP.

## Publishing path
Self-host first (docker compose + uvx + 3-line MCP config), then PyPI/GHCR/MCP directories, optionally a hosted
read-only remote MCP on a small VPS (never from the research PC). Optional later: fine-tune embedding/reranker.
