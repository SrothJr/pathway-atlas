# Lesson 9: MCP server, first tool `search_resources` (2026-12-09)

Goal: expose our retrieval as an **MCP tool** that any MCP client (Claude Desktop, Claude Code, our own agent in
Phase 5) can discover and call, without any LLM running inside our server.

Run from the repo root. Needs Qdrant up with the index built (`docker compose up -d`, `uv run pathway-atlas index`)
and Ollama with `bge-m3`.

---

## 1. Terms

- **MCP (Model Context Protocol)**: an open standard for connecting AI applications to tools and data. Without it,
  every app needs custom glue code for every tool. With it, we write one server and every MCP client can use it.
- **Host / client / server**: the *host* is the AI app the user talks to (e.g. Claude Desktop). Inside it, an
  MCP *client* holds a connection to one MCP *server* (our program). The host's model decides when to call a tool.
- **Tool**: a function the model can call. The server publishes for each tool its name, a description (taken from
  the docstring) and an **input schema** (JSON Schema, generated from Python type hints). The model reads the
  description and schema to decide when and how to call it. So docstrings are now prompts: write them for a model.
- **Resource / prompt**: two other MCP primitives. A resource is data the *app* can attach by URI, and a prompt
  is a template the *user* picks. We use tools for now, because our features are actions the model chooses.
- **JSON-RPC**: the message format. Each request is a small JSON object such as `{"method": "tools/call", "params":
  {...}}`, and each response matches it by id. First the client and server do an `initialize` handshake. Then the
  client calls `tools/list` (discovery) and `tools/call` (use).
- **Transport**: how the JSON messages travel. **stdio** means the client starts our server as a subprocess and
  writes to its stdin and reads its stdout. It is local only, with no network or ports. **Streamable HTTP** is
  the network option. We will need it later for a hosted server.
- **stdout rule**: in an stdio server, stdout *is* the protocol channel. One stray `print()` corrupts it. Logs and
  progress go to **stderr**, which the client shows or saves as a log. (We moved `embed.py`'s progress line to
  stderr for this reason.)
- **Structured output**: besides the text content, a tool can return JSON that matches a published **output schema**.
  Our tool returns `{"query", "results": [Card...]}` and each Card has url, license and attribution, so the
  client's model can cite them.
- **Tool annotations**: hints for the client, e.g. `read_only_hint=True` (changes nothing) and
  `idempotent_hint=True` (calling it twice does the same thing). Clients may use these to skip confirmation prompts.
  They are hints, not security.
- **Tool error vs protocol error**: if a tool fails, it returns a normal result with `is_error=True` and a message
  the *model* can read and react to (e.g. retry with a shorter query). In the SDK, raise `ToolError` for messages
  the model should see. Any other exception counts as a crash: it is logged on the server and the model only sees
  "Error executing tool". That way internal details don't leak by accident.

**Why "no server-side LLM"?** Our tools return evidence (cards with sources). The client's model, which the user
already chose and pays for, does the reasoning. This keeps the server cheap, deterministic and easy to evaluate.
The bge-m3 **embedding** model is allowed. It turns text into vectors and generates no text, the same as before in
Phase 2.

## 2. Throwaway experiment (toy server)

`toy_server.py` has one tool, `word_count(text: str) -> int`. `toy_client.py` starts it over stdio, lists the
tools and calls the one tool:

```
tool: word_count | Count the words in a piece of text.
input schema: {"type": "object", "properties": {"text": {"title": "Text", "type": "string"}}, "required": ["text"], ...}
content: ['9']
structured: {'result': 9}
```

What it shows: the schema came from the type hint `text: str` and the description from the docstring. The result
arrives twice, once as text (for any client) and once as structured JSON (for clients that read schemas).

SDK note: the official Python SDK is `mcp` v2.3. In v2 the high-level server class is `MCPServer`
(`from mcp.server.mcpserver import MCPServer`). Older tutorials call it `FastMCP`. The client class is `mcp.Client`.

## 3. Project code

`src/pathway_atlas/mcp_server.py`, started with `uv run pathway-atlas mcp` (by a client, not by hand).

`search_resources(query, kinds=None, limit=10)`:
- runs the Phase 2 hybrid search (bge-m3 dense + BM25, weighted RRF) through `store.search`, with no reranker
- `kinds`: optional list of `occupation | skill | tool`. It is the kind filter from Lesson 4. The docstring tells
  the model to use it, because without it skills crowd out occupations.
- `limit`: 1 to 25, checked by the schema, so a bad value is rejected before our code runs
- returns cards with id, kind, title, text, source_id, url, license, attribution, score
- errors: an empty query, or Ollama/Qdrant being down, comes back as a readable `ToolError`

Test from a real MCP client (this script starts the server just like Claude Desktop would):

```bash
uv run python docs/lessons/09-mcp/try_server.py
```

Results (2026-12-09):

| call | top results | time |
|---|---|---|
| "Experience with Git and Linux command line" | Git, Kali Linux, GitLab, Red Hat Enterprise Linux, GitHub | 1.5 s (first call: connections) |
| "build REST APIs with Python", kinds=[occupation] | Web Developers, Blockchain Engineers, Database Architects | 0.08 s |
| "ডেটাবেস পরিচালনা" (Bangla: database management) | Database Administrators (O*NET), database administrator (ESCO) | 0.06 s |
| limit=500 | rejected by schema: "less than or equal to 25" | 0 s |
| query="   " | `query is empty` | 0 s |
| Qdrant stopped | `search backend unavailable ... check Ollama and Qdrant` | ~timeout |

Notice "Kali Linux" ranked second for a generic Linux line. This is a known limit of single-line search, and it is
why `analyze_job_requirements` comes next.

## 4. Use it from Claude Desktop / Claude Code (optional)

Client config (the `--directory` matters because the server uses relative data paths):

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

Claude Code: `claude mcp add pathway-atlas -- uv run --directory /path/to/pathway-atlas pathway-atlas mcp`
(undo: `claude mcp remove pathway-atlas`). Claude Desktop on Windows would have to start the command inside WSL
(`wsl.exe ...`). We'll handle that when we package the server.

## 5. Undo

`uv remove mcp` removes the SDK. Delete `src/pathway_atlas/mcp_server.py` and the `mcp` subcommand in `__init__.py`.

## 6. Check questions (answer in chat)

1. Why would a single `print("debug")` inside `search_resources` break the server, while the same print in
   `pathway-atlas search` is harmless?
2. The model never sees our Python code. What does it see that tells it when to pass `kinds=["occupation"]`?
3. Why does `search_resources` return url, license and attribution on every card instead of only titles?
4. An empty query raises `ToolError`, but a bug like a `KeyError` shows only "Error executing tool". Why is the
   difference a good design?
5. bge-m3 runs inside our server. Why doesn't that break the "no server-side LLM" rule?
