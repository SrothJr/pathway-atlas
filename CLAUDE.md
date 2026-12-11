# Pathway Atlas: rules for Claude

Start every session by reading `docs/STATUS.md`, then the phase you are working on in `PLAN.md`.

## Project
Independent RAG + MCP + agent backend for Bangladesh career/learning pathways. English-first (Bangla later).
Local-first: Ollama runs on the Windows host and is reachable from WSL at http://localhost:11434.
No Anthropic API key. Public repo (github.com/SrothJr/pathway-atlas, public since 2026-12-11): every commit is visible,
so keep README and docs/eval-report.md numbers in sync with changes, and check CI after pushing.

## Hard rules
- Commits and PRs: NO Co-Authored-By, NO "Generated with Claude" lines, no Claude attribution of any kind.
- Git identity is set per-repo (SrothJr, GitHub no-reply email). Never use any other email.
- Never commit scraped or third-party data, PDFs, secrets, or anything with unclear license. Only synthetic data
  and `data/sources.yaml` (URL, license, access date, checksum). Synthetic data is always labeled.
- MCP tools expose retrieval and structured data only. They must work without a server-side LLM; optional LLM
  steps (e.g. the reranker) are off by default and turned on by the user.
- Do not put the user's personal details in requests to outside services.

## How we work
- Teaching mode: concept, then tiny throwaway experiment, then project code. Explain each system change and how to undo it.
- User is a beginner in RAG/MCP/agents. Define terms. Prefer small steps.
- Keep sessions small: one task per session. Heavy research goes to subagents. Do not read large files whole.
- End every session by updating `docs/STATUS.md` (done / next / open decisions) and committing.
- Record lasting decisions in `docs/DECISIONS.md`; explanations worth keeping go in `docs/knowledge/`.

## Environment
- Develop in WSL2 (Ubuntu 26.04) under ~/projects. Python via uv (project venv only). Docker Engine in WSL.
- Shared research PC: when another user needs the slot, the user logs out. No automation required.
- Run Claude Code in tmux (`tmux new -s atlas`) so AnyDesk drops do not kill work.
