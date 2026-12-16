# Tracing the agent (optional, off by default)

Why: one `agent.run()` can take minutes. Tracing shows *where* the time goes: which model turn, which MCP tool
call, how many tokens Ollama read and wrote. Options survey: [../research/tracing-options.md](../research/tracing-options.md).

## Terms
- **Trace**: the full record of one question through `agent.run()`. It is a tree of spans.
- **Span**: one timed piece of work: a name, start/end time, a parent, a status (ok/error) and key-value
  **attributes** (e.g. `gen_ai.usage.output_tokens = 30`). An **event** is a timestamped note inside a span.
- **OpenTelemetry (OTel)**: the vendor-neutral standard for traces. Our code calls the OTel API; the SDK sends spans
  over **OTLP** (HTTP) to a **backend** with a UI (here Phoenix). Changing the backend = changing one URL.

## What the agent records (`src/pathway_atlas/tracing.py`)
```
invoke_agent                 one per run(): model, max_steps; at the end turns, stopped, repaired, tool_calls
├── chat {model}             one per model turn: Ollama token counts (input/output) and durations in ns
├── execute_tool {name}      one per MCP tool call: tool name, is_error, chars; error status if it raised
├── (event) nudge            which nudge was sent (practice / memory / exercise)
├── (event) step_limit       the step limit was reached
└── repair                   the one repair turn: why (counts), with its own chat span inside
```
Only timings, counts and names. Question, answer, tool arguments and tool results are **not** recorded unless you
also set `ATLAS_TRACE_CONTENT=1` (a second, separate opt-in). With tracing off nothing changes: no OTel import,
same messages, same result dict (tests: `tests/test_tracing.py`).

## Turn it on
```bash
uv sync --extra tracing          # installs opentelemetry-api, -sdk, -exporter-otlp-proto-http (Apache-2.0)
# start a viewer first (below), then:
ATLAS_TRACING=1 uv run pathway-atlas agent "your question"
```
Spans go to `OTEL_EXPORTER_OTLP_ENDPOINT` + `/v1/traces` (default `http://127.0.0.1:6006`, local Phoenix).
`OTEL_EXPORTER_OTLP_TRACES_ENDPOINT` overrides the full URL. If the extra is not installed, tracing stays off quietly.

## View it in Phoenix
Phoenix (Arize) is a one-container trace viewer that understands LLM spans. License: Elastic License 2.0
(source-available, fine for self-use); our code imports only the Apache-2.0 OTel packages.
1. In `compose.yaml`, uncomment the `phoenix` service (it already turns off Phoenix telemetry, external
   resources and the model-price fetch, and binds to 127.0.0.1 only).
2. `docker compose up -d phoenix`, open http://localhost:6006, run the agent with `ATLAS_TRACING=1`.
3. Click a trace: the waterfall shows each model turn and tool call with its duration.

## Undo
- Instant: unset `ATLAS_TRACING` (and `ATLAS_TRACE_CONTENT`).
- Viewer: `docker compose stop phoenix && docker compose rm phoenix`, then `rm -rf phoenix_data/`.
- Packages: `uv sync` (without `--extra tracing`) removes them from the venv.
- Code: `git revert` the commit that added `tracing.py`.
