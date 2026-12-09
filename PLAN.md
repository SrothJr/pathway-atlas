# Pathway Atlas: Plan

Open-ended timeline; we move when the learner (the user) is ready. Each phase = lessons + a working deliverable.

## Principles
Layered build; evaluation from day one; every claim cited; synthetic data always labeled; small corpus (~200 docs) first.

## Stack (initial choices)
Python 3.12 + uv, Ollama (qwen3 family) for generation, BGE-M3 or nomic-embed-text for embeddings,
Qdrant (hybrid dense+sparse), Postgres/SQLite for structured data, optional LLM yes/no reranker via Ollama
logprobs (all models served by Ollama only), FastAPI,
official Python MCP SDK, hand-written agent loop then LangGraph, Langfuse/Phoenix tracing, Ragas + own gold set.

## Phases
0. Foundations: environment (done in session 1), repo, skills, first lesson (embeddings, vector search, context window).
1. Data feasibility survey: public sources, licenses, gaps. Nothing scraped until approved.
2. RAG core (first slice): cited Q&A over a small corpus. Chunking, metadata, dense vs sparse, RRF, reranking, citation prompting.
3. MCP server: search_resources, analyze_job_requirements, check_prerequisites, compare_pathways. stdio then HTTP.
   Plus fetch-on-demand for `access: local_only` catalog sources (e.g. NSDA): local server downloads from the official
   URL, verifies sha256, extracts text, caches under a gitignored dir; disabled in hosted mode (see DECISIONS.md).
4. Structured data + prerequisite graph.
5. Agentic workflow: raw ReAct loop, then LangGraph; personalized study plans with cost, duration, confidence, sources.
6. Evaluation and hardening: gold set, regression tests, tracing, ablations, latency.
7. Showcase: README, architecture diagrams, demo video, eval report, demo UI; later HyperLearn adapter and Bangla.

## Publishing path
Self-host first (docker compose + uvx + 3-line MCP config), then PyPI/GHCR/MCP directories, optionally a hosted
read-only remote MCP on a small VPS (never from the research PC). Optional later: fine-tune embedding/reranker.
