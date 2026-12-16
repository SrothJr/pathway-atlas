# Knowledge base
Short explainers written as we learn (embeddings, chunking, hybrid search, MCP, agents ...). One topic per file.

- [data-provenance.md](data-provenance.md): where the data comes from, licenses, checksums.
- [evaluation-protocol.md](evaluation-protocol.md): dev set (gold v0) vs held-out test set (gold v1), and how to measure a change.
- [showcase-and-demo.md](showcase-and-demo.md): web UI, headless-Chrome screenshots, recording and editing the demo video.
- [tracing.md](tracing.md): optional OpenTelemetry traces of the agent loop (spans, ATLAS_TRACING, Phoenix viewer, undo).
- [../eval-report.md](../eval-report.md): current numbers, negative results and limits (public-facing).
- [../lessons/09-mcp/README.md](../lessons/09-mcp/README.md): MCP terms (host/client/server, tools, JSON-RPC, stdio, ToolError).
- [../lessons/10-job-requirements/README.md](../lessons/10-job-requirements/README.md): query decomposition, round robin, equal-budget comparison, a negative result.
- [../lessons/11-long-postings/README.md](../lessons/11-long-postings/README.md): pre-registration, code freeze, coverage vs ranking (split helps coverage on long postings).
- [../lessons/12-prep-material/README.md](../lessons/12-prep-material/README.md): entity linking, twins, per-source evidence, importance vs proficiency level, link-only sources.
- [../research/prep-sources-survey.md](../research/prep-sources-survey.md): license survey of practice/learning sources (22 GREEN, 13 YELLOW, 12 RED).
- [../lessons/13-compare-occupations/README.md](../lessons/13-compare-occupations/README.md): coverage by exact match, link confidence, Job Zones, precision over recall.
- [../lessons/14-http/README.md](../lessons/14-http/README.md): Streamable HTTP, stateless, loopback, DNS rebinding, atomic writes.
- [../lessons/15-prerequisites/README.md](../lessons/15-prerequisites/README.md): prerequisite graphs, DAG, topological sort, edge types, which open edges exist.
- [../lessons/16-graph-store/README.md](../lessons/16-graph-store/README.md): SQLite edge table, constraints, atomic build, cycle and id checks.
- [../lessons/17-check-prerequisites/README.md](../lessons/17-check-prerequisites/README.md): check_prerequisites, walking backwards, known skills cut the walk, twins, no data vs no prerequisites.
- [../lessons/18-learning-path/README.md](../lessons/18-learning-path/README.md): plan_learning_path, merging paths, canonical twin nodes, tie-breaking, stepping stones.
- [../lessons/19-agent-loop/README.md](../lessons/19-agent-loop/README.md): agent, ReAct, tool calling, step limit, citation check + repair turn.
