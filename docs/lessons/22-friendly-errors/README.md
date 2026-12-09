# Lesson 22: Friendly errors, one config place, `doctor` (2026-12-10)

Goal: when a service is down or a step was skipped, the user gets one line saying what is wrong and the command
that fixes it, instead of a 100-line Python traceback. Real bugs keep their traceback.

```bash
uv run pathway-atlas doctor                                  # check everything, print fixes
OLLAMA_HOST=:1 uv run pathway-atlas search "Linux xyz"       # simulate "Ollama down" without stopping Ollama
QDRANT_URL=http://localhost:1 uv run pathway-atlas search "Linux"   # simulate "Qdrant down"
```

---

## 1. Terms

- **Exception / traceback**: Python's way to stop on an error, and the list of function calls that led there.
  Great for the developer of the code, noise for a user whose only problem is "Docker isn't running".
- **Translate at the edge**: library code keeps raising normal exceptions; only the outermost layer (the CLI's
  `main`) turns *known* failures into messages. Unknown ones pass through untouched, so bugs stay visible.
- **Exception group**: async code (the MCP client runs tasks in a group) wraps the real error in a group. That was
  the unreadable `+------` box. `errors.leaves()` unwraps groups and follows each error's cause chain.
- **Environment variable**: a setting the shell gives every program it starts (`export OLLAMA_HOST=...`).
  `OLLAMA_HOST` is Ollama's own variable, so users who already set it get the same behaviour here.
- **Health check (`doctor`)**: check prerequisites *before* the real work, with a fix per failure.

## 2. Experiment: what users saw before (same commands as the table in section 4)

| failure | before |
|---|---|
| Ollama down | `httpx.ConnectTimeout` traceback; in `agent` an exception-group box |
| model not pulled | exception-group box (the real message, `model 'x' not found`, hidden inside) |
| Qdrant down | `qdrant_client ... ResponseHandlingException: timed out` |
| Qdrant down, in `agent` | no crash; tool error goes to the model; 108 lines of server traceback in the terminal |
| missing built file | `FileNotFoundError: data/processed/cards.jsonl` (no hint which command builds it) |

Found while setting this up: the MCP SDK starts the server subprocess with a **minimal environment** (PATH, HOME,
...). A user's `OLLAMA_HOST` would silently not reach the tools. `agent._server()` now forwards the two settings.

## 3. What changed

- `config.py`: `ollama_url()` (parses `OLLAMA_HOST` like Ollama: `host`, `host:port`, `:port`, full url;
  `0.0.0.0` -> localhost; https without port -> 443) and `qdrant_url()` (`QDRANT_URL`). Replaces 5 hard-coded urls.
- `errors.py`: `explain(exc)` -> one line or None. Known: Ollama unreachable, Ollama model missing (model name
  from the request), Qdrant unreachable, Qdrant index missing, missing raw/processed files (with the command that
  makes them, plus "run from the repo folder" when outside it), GraphError (already readable).
- `__init__.main()`: prints `error: ...` and exits 1 for known failures; re-raises everything else;
  `PATHWAY_ATLAS_DEBUG=1` always re-raises. Ctrl-C exits 130 quietly.
- `agent`: server stderr goes to `data/cache/logs/mcp-server.log` (gitignored, overwritten per run, no user
  text); the CLI says when tool calls failed and points there and to `doctor`.
- `doctor.py`: folder, Ollama + embedding model (required) + agent model (warning only, `--llm` is possible),
  raw/processed files, Qdrant + index exists + index size equals the number of cards.

## 4. After

| failure | now |
|---|---|
| Ollama down | `error: Ollama is not reachable at http://localhost:1. Fix: start Ollama ...` |
| model not pulled | `error: Ollama has no model 'no-such-model:1b' (...). Fix: ollama pull no-such-model:1b` |
| Qdrant down | `error: Qdrant is not reachable at http://localhost:1 (timed out). Fix: docker compose up -d ...` |
| Qdrant down, in `agent` | clean trace + `[1 tool call(s) failed; details in data/cache/logs/mcp-server.log ...]` |
| missing built file | `error: data/processed/cards.jsonl is missing. Fix: uv run pathway-atlas build-cards` |
| unknown error (ValueError, KeyError in a group, other files, other hosts) | unchanged full traceback |

Healthy path unchanged: search, MCP server from another folder (6 tools), agent dev 9/10 (noise band 8-9).

## 5. Check questions

1. Why not catch *every* exception and print a short message?
2. Why does the error code read the model name from the HTTP request instead of from the CLI argument?
3. Why did `OLLAMA_HOST` need forwarding to the MCP server, when the CLI itself already saw it?
4. `doctor` treats a missing agent model as a warning but a missing embedding model as a failure. Why?

## 6. Undo

`git revert` the commit. No new dependencies. Delete `data/cache/logs/` to drop the server log.
