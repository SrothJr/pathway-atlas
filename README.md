# Pathway Atlas

[![CI](https://github.com/SrothJr/pathway-atlas/actions/workflows/ci.yml/badge.svg)](https://github.com/SrothJr/pathway-atlas/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

Evidence-grounded career and learning-path help for software/ICT jobs: retrieval-augmented generation (RAG),
hybrid search, an MCP server, and a local agent. Local-first: everything runs on your machine.

**What it offers:** Paste a job posting (and your skills): get a cited gap analysis, an ordered learning path, and
skill-targeted practice for that role, all running privately on your machine.

- **Fresh data comes from you:** the posting you paste (and your CV) is read at query time, never stored or logged.
  No scraping.
- **We supply the stable map:** standard occupations and skills (ESCO, O*NET) and a reviewed prerequisite graph.
  Bangladesh context (NSDA levels, exam facts) is an optional layer, added where open sources exist.
- **Every claim is cited**, and the agent checks in code that each cited url really came from a tool.
- **Reusable:** an MCP server exposes 6 tools to any MCP client (Claude Code, Claude Desktop, your own agent).
  The tools need no LLM; the reasoning happens in the client.

https://github.com/user-attachments/assets/3d1add39-a00f-44d3-a44f-c3fcc25c2aab

*37 s demo: paste a posting, get the gap, a learning order with reasons, practice links, then AI-generated practice
questions. Recorded on the local web UI with a synthetic posting.*

![Pathway Atlas web UI: a pasted posting, the skills you have and lack, a learning order with reasons, and
license-checked practice links](docs/demo/ui.png)

*The local web UI on a synthetic posting (`uv run pathway-atlas web`, then open http://127.0.0.1:8080/?example).*

**Status:** working end to end (search, MCP server, agent, job-prep web UI and mock-interview modes), English only.
Evaluated on synthetic gold sets: [docs/eval-report.md](docs/eval-report.md). Roadmap below.

## How it works

```mermaid
flowchart LR
    U["You: question or pasted job posting"] --> A
    subgraph local["Your machine"]
        A["Agent (ReAct loop)<br/>qwen3 via Ollama"] -- "MCP (stdio / HTTP)" --> M["MCP server<br/>6 tools, no LLM"]
        C["Any MCP client<br/>(Claude Code, Claude Desktop...)"] -- MCP --> M
        M --> S["Hybrid search<br/>Qdrant dense + sparse, RRF"]
        M --> G["Prerequisite graph<br/>SQLite"]
        M --> P["Practice sources<br/>license-checked links"]
        A --> V["Citation check in code<br/>+ repair turn"]
    end
    V --> R["Cited answer"]
    subgraph build["Build once"]
        E["ESCO API + O*NET"] --> K["970 skill / tool / job cards"]
        K -- "bge-m3 embeddings" --> S
        H["Reviewed edges: ESCO, O*NET,<br/>hand-written"] --> G
    end
```

- **Retrieval:** each card is indexed twice, as a dense `bge-m3` embedding (meaning) and a sparse keyword vector
  (exact names like "PostgreSQL"). The two rankings are fused with weighted Reciprocal Rank Fusion (RRF).
- **Tools, not answers:** the MCP server only retrieves and structures data (gap analysis, prerequisite order,
  stepping-stone jobs, practice links), so it needs no LLM and any MCP client can use it.
- **Grounding in code:** the agent's answer is checked for URLs that came from no tool result and for sources on a
  "do not recommend" list. A failed check triggers one repair turn. Lines that still name a listed source are then
  removed in code, and any URL still not from a tool is reported in the result line.
- **Workflows where an agent is not needed:** `prep` and `interview` run fixed steps. The model only writes practice
  questions and feedback, labeled AI-generated.

## Results

| what | set | score |
|---|---|---|
| Retrieval, hybrid search | 33 held-out questions | hit@1 0.76, hit@5 0.94, MRR 0.84 (dense alone 0.70 / 0.94 / 0.81) |
| Agent behavior checks (tools, citations, no invented URLs, declines) | 10 fresh held-out / 22 dev cases | 10/10 and 21/22, 3 of 3 runs |
| Job-prep skill extraction (no LLM) | 8 postings | 8/8, 27/27 skills, 0 wrong picks |

The report covers the method, what did not work (plain RRF, the LLM reranker, posting splitting) and the limits:
small synthetic sets, and checks that test behavior rather than faithfulness.
[docs/eval-report.md](docs/eval-report.md)

---

## Quickstart

Tested on Ubuntu in WSL2 (Windows 11). Other Linux should work; macOS is untested.

### 1. Install the prerequisites

| what | why | get it |
|---|---|---|
| [uv](https://docs.astral.sh/uv/) | Python 3.12 + dependencies (project venv only) | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| Docker Engine + compose | runs Qdrant, the vector database | [docs.docker.com/engine/install](https://docs.docker.com/engine/install/) |
| [Ollama](https://ollama.com) | runs the models locally at `http://localhost:11434` | on WSL you can run it on the Windows host |

Pull the models:

```bash
ollama pull bge-m3        # embeddings, 1.2 GB (needed for search)
ollama pull qwen3.6:35b   # agent model, 24 GB (needs a large GPU or lots of RAM)
```

No big GPU? Any Ollama model with tool calling works via `--llm`, for example `qwen2.5:7b` (4.7 GB). It is much
weaker here: 4/10 against 9/10 for `qwen3.6:35b` on an early 10-case version of our agent dev set, mostly because it forgets to cite.

### 2. Get the code and build the data (once)

```bash
git clone https://github.com/SrothJr/pathway-atlas.git && cd pathway-atlas
uv sync                                   # create .venv and install dependencies
uv run pathway-atlas fetch onet           # O*NET database from the publisher (~1 min)
uv run pathway-atlas fetch esco           # ESCO ICT slice from the official API (~11 min, polite pauses;
                                          #   if interrupted, run again: it resumes)
uv run pathway-atlas build-cards          # -> data/processed/cards.jsonl (970 cards)
uv run pathway-atlas build-graph          # -> data/processed/graph.sqlite (prerequisite graph)
docker compose up -d                      # start Qdrant on localhost:6333
uv run pathway-atlas index                # embed the cards with bge-m3 and load them into Qdrant
uv run pathway-atlas doctor               # check everything above; prints a fix for anything missing
```

Downloads go to `data/raw/`, built files to `data/processed/`, caches to `data/cache/`. All three are
gitignored: third-party data is never committed ([DATA_POLICY.md](DATA_POLICY.md)).

### 3. Ask the agent

```bash
uv run pathway-atlas agent "I know HTML and CSS. What should I learn to become a React developer?"
```

Paste a job posting by putting it in a file and passing the text:

```bash
uv run pathway-atlas agent "$(cat posting.txt)
My skills: Java, Git. What am I missing and how should I prepare?"
```

The answer cites its sources. The last line reports what the checks found, e.g.
`[2 tool calls, 3 model turns, stopped: answered; 8 urls cited, 0 not from tools: []]`. Tool steps are printed to
stderr. Nothing is saved, and the question only goes to your local Ollama. Typical time: 3 to 15 s.

To prepare for a posting, `prep` runs fixed steps instead of letting the model choose: it finds the posting's skills,
drops the ones you have, orders the rest with their prerequisites, and lists cited importance and cleared practice
links per gap skill. The model then writes only a practice set (questions + model answers), labeled AI-generated:

```bash
uv run pathway-atlas prep posting.txt --have "Python, Git"      # or: cat posting.txt | ... prep - --have ...
```

Requirement lines that match no skill confidently are listed as "Not matched confidently", not guessed.

For a mock interview on the same posting (questions per gap skill, you type answers, you get AI-generated
feedback; `skip` = next skill, `quit` = stop; nothing is saved):

```bash
uv run pathway-atlas interview posting.txt --have "Python, Git"
```

Or use the web UI (same workflow as `prep`, as a page; serves on 127.0.0.1 only, nothing is saved):

```bash
uv run pathway-atlas web          # then open http://127.0.0.1:8080 (add ?example to run the synthetic example)
```

The skill gap and learning order appear in about a second, using the tools only. The practice questions follow a few
seconds later from the local model, labeled AI-generated.

### 4. Use the tools from Claude Code or another MCP client

Claude Code (stdio; `--directory` matters because the server reads data with relative paths):

```bash
claude mcp add pathway-atlas -- uv run --directory /path/to/pathway-atlas pathway-atlas mcp
# undo: claude mcp remove pathway-atlas
```

JSON config used by most MCP clients:

```json
{
  "mcpServers": {
    "pathway-atlas": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/pathway-atlas", "pathway-atlas", "mcp"]
    }
  }
}
```

Or over HTTP (loopback only): `uv run pathway-atlas mcp --http` serves `http://127.0.0.1:8000/mcp`; then
`claude mcp add --transport http pathway-atlas http://127.0.0.1:8000/mcp`. A Windows app (e.g. Claude Desktop)
cannot start a WSL command directly; the HTTP route is the simpler way there.

Qdrant and Ollama (with `bge-m3`) must be running for the search tools. If they are not on localhost, pass the
settings to the server: `claude mcp add -e OLLAMA_HOST=host:11434 -e QDRANT_URL=http://host:6333 pathway-atlas -- ...`

| tool | what it returns |
|---|---|
| `search_resources` | cited occupation/skill/tool cards for a query (hybrid dense + keyword search) |
| `analyze_job_requirements` | the skills and tools a pasted posting asks for, linked to standard cards |
| `compare_occupations` | 1-4 jobs side by side: essential skills, in-demand tools, Job Zone, what you already know |
| `check_prerequisites` | what to learn before a target skill, given what you know (with the source of each edge) |
| `plan_learning_path` | one learning order for several gap skills, plus stepping-stone jobs |
| `get_prep_material` | cited material for a skill, links to openly licensed practice sources, and the official docs link for a tool |

### Every day

Start:

```bash
tmux new -s atlas           # or `tmux attach -t atlas`: survives remote-desktop drops
cd ~/projects/pathway-atlas
docker compose up -d        # Qdrant (restarts by itself after a reboot once started)
uv run pathway-atlas doctor # Ollama reachable? models pulled? index matches the cards?
```

Stop (frees the GPU and memory for other users of the machine):

```bash
docker compose down         # stop Qdrant (data stays in qdrant_storage/)
# Unload models from Ollama's memory. Ollama itself keeps running; models reload on the next request.
for m in qwen3.6:35b qwen3-reranker-0.6b; do
  curl -s localhost:11434/api/generate -d "{\"model\":\"$m\",\"keep_alive\":0}" >/dev/null
done
curl -s localhost:11434/api/embed -d '{"model":"bge-m3","input":[],"keep_alive":0}' >/dev/null  # embedding model
curl -s localhost:11434/api/ps              # "models":[] = nothing loaded (or `ollama stop <model>` on Windows)
```

### Troubleshooting

Start with `uv run pathway-atlas doctor`. It checks the folder, Ollama and its models, the data files and Qdrant,
and prints a `fix:` line for each problem.

Known failures print one line, `error: <what is wrong>. Fix: <command>`, for example
`error: Ollama has no model 'qwen3.6:35b' (...). Fix: ollama pull qwen3.6:35b`. Anything else prints a full Python
traceback: that is a bug, please report it. `PATHWAY_ATLAS_DEBUG=1` shows the traceback for known failures too.

| symptom | fix |
|---|---|
| Ollama runs on another machine or port | `export OLLAMA_HOST=192.168.1.5:11434` (same variable and forms Ollama uses) |
| Qdrant runs elsewhere | `export QDRANT_URL=http://host:6333` |
| `agent` says "tool call(s) failed" | details in `data/cache/logs/mcp-server.log`; usually Qdrant or Ollama is down (`doctor`) |
| `fetch esco` stopped halfway | run it again; finished records are skipped |
| search results look stale after a rebuild | `uv run pathway-atlas index` (`doctor` checks the index matches the cards) |

## For developers

```bash
uv run pathway-atlas --help                                       # all commands
uv run pathway-atlas search "Linux command line" --kind tool      # raw hybrid search
uv run pathway-atlas ask "Junior PHP developer: PHP, MySQL, Git. What should I learn?"   # single-shot RAG answer
uv run pathway-atlas graph-show --source hand-written             # review prerequisite edges
uv run pathway-atlas eval-retrieval --gold eval/gold_v1.yaml -m bge-m3 --backend qdrant --mode hybrid
uv run pathway-atlas eval-agent --repeat 3                        # agent gold set, dev split, 3 runs (~5 min)
uv run pathway-atlas eval-agent --gold eval/agent_gold_test.yaml --repeat 3   # held-out test: measure only, after committing
uv run pathway-atlas build-graph                                  # after editing/reviewing data/graph/*.yaml
uv run python docs/lessons/21-reproducible-cards/try_shuffle.py   # cards must not depend on ESCO API order
```

Evaluation rules (dev vs held-out test): [docs/knowledge/evaluation-protocol.md](docs/knowledge/evaluation-protocol.md).
Each build step is explained, with small experiments, in [docs/lessons/](docs/lessons/) (Lessons 1-32).
Current state and next steps: [docs/STATUS.md](docs/STATUS.md).

- Agent eval answers go to `data/cache/agent_eval/<name>.jsonl` (gitignored). Each row has `checks`, `tools`,
  `first_draft` (RED names / invented urls before the repair turn) and `red_removed` (lines the code removed).
- Practice sources: edit `data/prep_sources.yaml` (GREEN or YELLOW only, our own titles, license checked; see
  docs/research/*-survey.md). No rebuild needed; `get_prep_material` reads it on every call.
- Changing a tool docstring or the agent prompt is an agent change: measure it with `eval-agent --repeat 3`.
Decisions and their reasons: [docs/DECISIONS.md](docs/DECISIONS.md).

## Roadmap

- Faithfulness grading: an LLM judge plus human spot checks (does each cited source support the sentence?).
- Stop the agent building O*NET page urls by pattern (dev d02: `?e=Git` from `?e=Oracle%20Java`). Users are already
  protected: code removes any url no tool returned; the eval still counts it as a failure.
- Fix the last held-out agent failure ("make me exercises" without a tool call), on new dev cases first.
- Tracing (Langfuse/Phoenix) and latency profiling; a LangGraph version of the agent for comparison.
- Hosted read-only MCP server; a small demo UI; Bangla as an optional layer.

## Data and attribution

Gold sets and examples in `eval/` and `docs/` are synthetic and labeled as such. Sources are listed with license,
access date and checksum in [data/sources.yaml](data/sources.yaml).

- This service uses the ESCO classification of the European Commission.
- This page includes information from the O*NET 31.0 Database by the U.S. Department of Labor, Employment and
  Training Administration (USDOL/ETA). Used under the CC BY 4.0 license. O*NET is a trademark of USDOL/ETA.

## License

Code and synthetic data: [MIT](LICENSE). Third-party data that the build steps download (ESCO, O*NET) is
not in this repo and keeps its own license; see the attribution section above and `data/sources.yaml`.
