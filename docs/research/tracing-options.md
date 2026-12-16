# Local tracing + latency for the agent (options survey)

- Accessed: 2026-12-16 (all URLs below). Method: official docs, LICENSE files and release tags read via the GitHub API.
  Nothing was installed, pulled or run. Version numbers are the latest releases on that date.
- Goal: see *where the time goes* in one `agent.run()` (model turns vs MCP tool calls), locally, with no data
  leaving the machine. Later: trace a LangGraph version of the agent on the same gold set and compare.

## 1. Terms (beginner)

- **Trace**: the full record of one request, here one question through `agent.run()`. It is a tree of spans.
- **Span**: one timed piece of work with a name, start/end time, parent, status (ok/error) and key-value
  **attributes** (e.g. `gen_ai.request.model = "qwen3.6:35b"`). Example: "model turn 2, 41.3 s".
- **OpenTelemetry (OTel)**: the vendor-neutral standard + libraries for traces (and metrics/logs). Code calls the
  OTel **API**; an **SDK** + **exporter** send spans over **OTLP** (the OTel wire protocol, HTTP port 4318 or
  gRPC 4317 by convention) to a **backend** (a server with a UI). Swap the backend = change one URL.
- **Semantic conventions**: agreed attribute names so every backend understands spans. Two exist for LLM apps:
  - **OTel GenAI conventions** (`gen_ai.*`; span names like `chat {model}`, `execute_tool {tool}`,
    `invoke_agent`; MCP spans with `mcp.method.name`). Status: **Development** (not stable, names may change).
    Now kept in a separate repo, `open-telemetry/semantic-conventions-genai`.
  - **OpenInference** (Arize, Apache-2.0): `openinference.span.kind` = `LLM`, `TOOL`, `AGENT`, `CHAIN`,
    `RETRIEVER`, ... plus `input.value` / `output.value`. Phoenix uses it natively; Langfuse maps parts of it.
- **Instrumentation**: code that creates spans. *Manual* = we write `with tracer.start_as_current_span(...)`;
  *auto* = a library patches a client (e.g. OpenAI, LangChain) for us.

## 2. Options

| | Langfuse (self-hosted) | Arize Phoenix (local) | Plain OTel + Jaeger |
|---|---|---|---|
| Latest release | v4.99.0 (Python SDK v5.3.0) | arize-phoenix v23.0.0 | Jaeger v2.23.0 |
| License | MIT core; `ee/` folders under a separate commercial license (add-on features need a key) | **Elastic License 2.0** (source-available, not OSI open source; fine for self-use, forbids offering it as a hosted service); OpenInference libs Apache-2.0 | Apache-2.0 (Jaeger and OTel) |
| Containers | **7** with Docker Compose: web, worker, AI Gateway, ClickHouse, MinIO, Redis, Postgres | **1** (`arizephoenix/phoenix`), SQLite inside; +1 if you choose Postgres. Also runs without Docker (`phoenix serve`) | **1** (`jaegertracing/jaeger`, all-in-one, in-memory storage) |
| Footprint (official) | Compose: "at least 4 cores, 16 GiB memory, 100 GiB disk"; "for local use and a single test VM" | Not stated (one Python process + SQLite) | Not stated (one Go binary, in-memory) |
| Ports | UI/API 3000; OTLP **HTTP only** at `/api/public/otel` | UI + OTLP HTTP 6006 (`/v1/traces`), OTLP gRPC 4317 | UI 16686, OTLP 4317/4318 |
| LLM-aware UI | Yes: generations, tokens, cost, sessions, scores, datasets | Yes: LLM/TOOL/AGENT span views, token counts, evals, datasets | No: generic timeline (latency is clear, prompts are plain attributes) |
| Python SDK | `langfuse` v5, built on OTel: `start_as_current_observation(as_type="span"/"generation")`, `@observe` | `arize-phoenix-otel`: `register(project_name, endpoint, auto_instrument)`; OpenInference decorators | `opentelemetry-sdk` + `opentelemetry-exporter-otlp-proto-http` |
| Accepts plain OTel | Yes (maps `gen_ai.*`, OpenInference `input.value`, `langfuse.*`) | Yes (OpenInference first; any OTLP) | Yes (it is the reference) |
| Our Ollama calls | Manual (we use raw httpx, not a client library) | Manual (an `openinference-instrumentation-ollama` exists but patches the `ollama` package, which we do not use) | Manual |
| MCP | Manual spans | `openinference-instrumentation-mcp` only propagates context client -> server (no spans of its own); needs `mcp>=1.24`, untested with our `mcp 2.3` | Manual; GenAI MCP convention says propagate context via `params._meta` |
| LangGraph later | `langfuse.langchain.CallbackHandler` in `config={"callbacks": [...]}` | `openinference-instrumentation-langchain` (auto) | Via OpenInference or OTel GenAI instrumentors exporting OTLP |
| Data leaving the machine | OSS sends 1 aggregated event / 12 h to `eu.posthog.com` (versions, counts, email domains; no traces). Off: `TELEMETRY_ENABLED=false` on all app containers. UI also loads `img.shields.io`, `static.langfuse.com`; `LANGFUSE_DISABLE_SIGNUP_ONBOARDING=true` skips the newsletter step | UI web analytics (page views) on by default: `PHOENIX_TELEMETRY_ENABLED=false`. Google Fonts, telemetry, WASM download: `PHOENIX_ALLOW_EXTERNAL_RESOURCES=false`. Daily model-price fetch from GitHub: `PHOENIX_DISABLE_MODEL_COST_AUTO_UPDATE=true`. Docs: "can be fully air-gapped" | No telemetry setting documented for the binary (UNVERIFIED: none found) |

Notes:
- Langfuse is the most complete product but the heaviest: 7 containers and 16 GiB on a shared PC where Ollama
  already holds a 35B model. It fits a server, not our laptop-sized loop.
- Jaeger shows latency well but knows nothing about LLMs; fine as a zero-risk baseline.
- Ollama already measures inside each call: `/api/chat` (non-streaming) returns `total_duration`,
  `load_duration`, `prompt_eval_duration`, `eval_duration` (nanoseconds) and `prompt_eval_count`,
  `eval_count` (tokens). `_chat()` currently drops them (returns only `message`). These split one model turn
  into "model load", "read prompt" and "write answer", which wall-clock time alone cannot.

## 3. Recommendation for this repo

**Instrument once with the plain OTel API (vendor-neutral), view in Phoenix; Jaeger as the fallback.**

Why: the OTel API is a no-op when no SDK is configured, so the code costs nothing when tracing is off and the
backend is a URL, not a dependency. Phoenix is 1 container with an LLM-aware UI and documented switches to go
fully offline. Langfuse stays an option later (it also accepts OTLP) if we need its prompt/score features.
License caveat to state in README/DECISIONS: Phoenix is ELv2 (source-available), our code stays MIT-clean
because it only imports Apache-2.0 OTel packages.

### Smallest first step (one session)

**Done in Session 26** (`src/pathway_atlas/tracing.py`, `tests/test_tracing.py`, commented `phoenix` in
`compose.yaml`; how-to in [../knowledge/tracing.md](../knowledge/tracing.md)). Not yet run against a live Phoenix.

1. **Dependencies**: an optional extra, e.g. `[project.optional-dependencies] tracing = ["opentelemetry-api",
   "opentelemetry-sdk", "opentelemetry-exporter-otlp-proto-http"]`. Core install unchanged.
2. **Off by default**: a tiny `tracing.py` that sets up the SDK only if `ATLAS_TRACING=1` (endpoint from the
   standard `OTEL_EXPORTER_OTLP_ENDPOINT`, default `http://127.0.0.1:6006`). Otherwise the global no-op tracer.
   If the extra is not installed, import fails quietly and tracing stays off.
3. **Spans in `agent.py`** (timings + counts only; no question/answer text unless `ATLAS_TRACE_CONTENT=1`, which
   keeps the module docstring's privacy promise "nothing is saved"):
   - `invoke_agent` root span around the body of `run()`: attrs `gen_ai.request.model`, `max_steps`;
     at the end `turns`, `stopped`, `repaired`, `len(trace)`.
   - `chat {model}` span around each `asyncio.to_thread(_chat, ...)` (loop + step-limit turn), next to the
     existing `time.perf_counter()`: `gen_ai.operation.name="chat"`, `gen_ai.usage.input_tokens` =
     `prompt_eval_count`, `gen_ai.usage.output_tokens` = `eval_count`, plus the Ollama durations as
     `ollama.*` attributes (needs `_chat` to also return those fields). `openinference.span.kind="LLM"`.
   - `execute_tool {name}` span around `client.call_tool(...)`: `gen_ai.tool.name`, `is_error`, `chars`;
     `openinference.span.kind="TOOL"`; on exception `span.record_exception` + error status.
   - Small spans for the nudge and the `_finish` repair turn (`CHAIN`), so extra turns are visible.
   - MCP server side: skip for now (separate process over stdio; the client-side tool span already gives
     latency). Context propagation via `params._meta` is a later step.
4. **Viewer**: a commented-out `phoenix` service in `compose.yaml` (pinned version tag, ports bound to
   `127.0.0.1` like Qdrant, `PHOENIX_TELEMETRY_ENABLED=false`, `PHOENIX_ALLOW_EXTERNAL_RESOURCES=false`,
   `PHOENIX_DISABLE_MODEL_COST_AUTO_UPDATE=true`, `PHOENIX_WORKING_DIR` on a gitignored volume).
5. **Test**: unit test with the SDK's `InMemorySpanExporter`: one fake run yields 1 root, N chat, M tool spans.
6. **Undo**: unset `ATLAS_TRACING` (instant); `docker compose stop phoenix` and delete its volume folder;
   `git revert` the commit removes the spans and the extra.

The existing stderr log and the `steps[].seconds` in the result stay; evals do not change. For the LangGraph
step, turn on `openinference-instrumentation-langchain` against the same Phoenix project and compare traces of
the same gold questions side by side.

### Open questions
- Does `openinference-instrumentation-mcp` work with `mcp 2.3`? (declares `mcp>=1.24`; not tested.)
- Phoenix RAM/disk with SQLite is not documented; measure on first run (`docker stats`) after the GPU is free.
- GenAI conventions are "Development": pin the attribute names we use in one place (`tracing.py`).

## 4. Sources (accessed 2026-12-16)

- Langfuse self-hosting overview: https://langfuse.com/self-hosting
- Langfuse Docker Compose (7 containers, 4 cores / 16 GiB / 100 GiB): https://langfuse.com/self-hosting/deployment/docker-compose
- Langfuse telemetry (`TELEMETRY_ENABLED`): https://langfuse.com/self-hosting/security/telemetry
- Langfuse OTLP endpoint + attribute mapping: https://langfuse.com/integrations/native/opentelemetry
- Langfuse Python SDK: https://langfuse.com/docs/observability/sdk/overview
- Langfuse LangChain/LangGraph: https://langfuse.com/integrations/frameworks/langchain
- Langfuse LICENSE (MIT + `ee/`): https://github.com/langfuse/langfuse/blob/main/LICENSE
- Phoenix self-hosting: https://arize.com/docs/phoenix/self-hosting
- Phoenix Docker: https://arize.com/docs/phoenix/self-hosting/deployment-options/docker
- Phoenix configuration (telemetry, external resources, SQLite): https://arize.com/docs/phoenix/self-hosting/configuration
- Phoenix Python tracing quickstart: https://arize.com/docs/phoenix/tracing/llm-traces-1/quickstart-tracing-python
- Phoenix LICENSE (ELv2): https://github.com/Arize-ai/phoenix/blob/main/LICENSE
- OpenInference (spec, MCP/LangChain/Ollama instrumentors): https://github.com/Arize-ai/openinference
- OpenInference span kinds: https://github.com/Arize-ai/openinference/blob/main/spec/general/span-kinds.md
- OTel GenAI semantic conventions (moved): https://github.com/open-telemetry/semantic-conventions-genai
- OTel GenAI execute_tool / inference / MCP pages: https://github.com/open-telemetry/semantic-conventions-genai/tree/main/docs
- Jaeger getting started (v2.23.0, all-in-one): https://www.jaegertracing.io/docs/latest/getting-started/
- Jaeger repo (Apache-2.0): https://github.com/jaegertracing/jaeger
- Ollama `/api/chat` response fields: https://docs.ollama.com/api/chat
