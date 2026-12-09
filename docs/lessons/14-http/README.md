# Lesson 14: MCP over Streamable HTTP (2026-12-10)

Goal: run the same MCP server as a small local web service, so clients can connect by URL instead of starting it
as a subprocess, and do it safely.

Run from the repo root. Needs Qdrant (index built) and Ollama with `bge-m3`.

---

## 1. Terms

- **Streamable HTTP**: the MCP network transport. The server runs on its own, and every JSON-RPC message is an
  HTTP POST to one URL (ours: `http://127.0.0.1:8000/mcp`). The answer is plain JSON, or an event stream when the
  server wants to send several messages.
- **stdio vs HTTP**: with stdio the client starts our server as a subprocess, and with HTTP the server is already
  running. Same tools, same code. Only the transport differs.
- **Stateless**: every request stands alone, and the server keeps no session between requests. Our tools only
  read data, so they need no session state. It also makes the server easy to restart or run several times.
- **JSON response mode**: answers come back as one JSON body instead of a stream (`json_response=True`), which is
  easier to read and debug.
- **Loopback (127.0.0.1 / localhost)**: an address only reachable from the same machine. `0.0.0.0` would mean
  "every network card", reachable from the network.
- **DNS rebinding**: an attack where a web page you visit tricks your browser into sending requests to a server on
  your own machine. The defence is to refuse requests whose `Host` or `Origin` header is not localhost. The SDK
  turns this on automatically when the server listens on loopback.
- **Atomic write**: write to a temporary file, then rename it into place. The rename is all-or-nothing, so a
  parallel reader never sees a half-written file.

## 2. Throwaway experiment: raw JSON-RPC with curl

The toy server from Lesson 9, run over HTTP, then plain `curl` requests:

```
initialize   -> {"result":{"capabilities":{...,"tools":{...}},"protocolVersion":"2025-06-18","serverInfo":{"name":"toy"}}}
tools/list   -> {"result":{"tools":[{"name":"word_count","inputSchema":{...},"outputSchema":{...}}]}}
tools/call   -> {"result":{"content":[{"text":"4","type":"text"}],"isError":false,"structuredContent":{"result":4}}}
Host: evil.example               -> "Invalid Host header"   HTTP 421
Origin: https://evil.example     -> "Invalid Origin header" HTTP 403
```

This is the whole protocol: a handshake, discovery, a call. Everything earlier in Lessons 9-13 travelled the same
way over stdin/stdout.

Shell note: `pkill -f toy_http.py` killed the shell running it, because the pattern also matched the shell's own
command line. Use `pkill -f "toy_htt[p].py"`: the brackets stop the pattern from matching itself.

## 3. Project code

```bash
uv run pathway-atlas mcp                         # stdio (for clients that start the server)
uv run pathway-atlas mcp --http [--port 8000]    # Streamable HTTP at http://127.0.0.1:8000/mcp
```

- `mcp_server.main(http, host, port)`: stateless, JSON responses, loopback only. `--host 0.0.0.0` is refused:
  a public server needs authentication and rate limits first (not built).
- `embed.py`: the cache files are now written atomically, because over HTTP several requests run in parallel
  threads. Embedding progress is printed only when stderr is a terminal, so server logs stay clean.

Test (`try_http.py`, server running):

| check | result |
|---|---|
| all 4 tools by URL | OK. First call per new text 0.3-2.4 s (embedding), cached 0.06-0.17 s |
| 20 parallel calls with new queries | 0 errors, 0.4 s |
| forged Host / foreign Origin | HTTP 421 / 403 |
| server log | status lines and refusals only, no query or posting text |
| stdio mode and CLI | unchanged |

## 4. Connect a client

Claude Code: `claude mcp add --transport http pathway-atlas http://127.0.0.1:8000/mcp`
(undo: `claude mcp remove pathway-atlas`). The server must be running (for example in tmux).
Windows apps with WSL mirrored networking (our `.wslconfig`) should reach `127.0.0.1:8000` too. Not tested yet.

## 5. Before any public (hosted) server

Not built, written down so it isn't forgotten:
- authentication (the SDK supports OAuth / bearer tokens), rate limits, request size limits
- `allowed_hosts` / `allowed_origins` set to the real domain (protection is off for non-loopback hosts by default)
- no on-disk cache of user query/posting vectors (today `data/cache/embed/` keeps them; fine locally)
- NSDA fetch-on-demand disabled (DECISIONS.md)

## 6. Check questions (answer in chat)

1. Our tools are the same over stdio and HTTP. What exactly changes between the two?
2. Why is "stateless" a good fit for our server?
3. What does DNS-rebinding protection check, and why is it only automatic on loopback?
4. Why did the embedding cache need atomic writes for HTTP but not for stdio?
5. Name two things a public server needs that our local one doesn't.
