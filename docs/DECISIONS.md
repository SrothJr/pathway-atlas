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
- 2026-12-09 No permission letters to NSDA/BTEB for now. NSDA competency standards (copyright page requires written
  permission for reproduction) are used as link-only references: title, code, level, official URL, our own
  one-line summary. Their text is not ingested.
- 2026-12-09 Job postings: no scraped or stored corpus (all BD job sources RED). analyze_job_requirements works on
  posting text the user pastes at query time (never logged or stored) and matches against ESCO/O*NET skills.
  Labeled synthetic postings for tests/eval.
- 2026-12-09 Wikimedia API contact: the public repo URL, once the repo is public. Not needed for the first slice.
