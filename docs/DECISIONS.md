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
