# Status log (newest first)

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
