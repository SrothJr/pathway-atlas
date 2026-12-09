# Status log (newest first)

## Session 1 (2026-12-09)
Done:
- Surveyed machine; WSL2 Ubuntu-26.04 works. Passwordless sudo in WSL (/etc/sudoers.d/user6; undo: delete file).
- ~/.wslconfig: 40GB RAM, mirrored networking, autoMemoryReclaim (undo: delete file, `wsl --shutdown`).
- Installed in WSL: build-essential, make, curl, unzip, jq, docker.io + compose v2, gh, nodejs 22, uv, Claude Code.
- gh logged in as SrothJr. Remote Control (claude remote-control in tmux) confirmed working from CachyOS browser.
- Repo scaffolded (this commit).
Next:
- Install AI Hero skills (read each SKILL.md first; editable install via npx skills; MIT licensed).
- Phase 0 lesson: embeddings and vector search demo.
- Then Phase 1 data feasibility survey (use a subagent).
Open decisions: repo license (MIT suggested), embedding model choice, corpus domain slice.
