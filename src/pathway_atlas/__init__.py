"""Pathway Atlas command line. Run `uv run pathway-atlas -h` for commands."""

import argparse
import os
import sys
from pathlib import Path

RAW_DIR = Path("data/raw")  # gitignored: third-party data is never committed
CARDS = Path("data/processed/cards.jsonl")  # gitignored, built by build-cards


def main() -> None:
    """Known failures (service down, model not pulled, build step skipped) print one line with the fix;
    anything else keeps its full traceback (it is a bug). PATHWAY_ATLAS_DEBUG=1: always the traceback."""
    try:
        _main()
    except KeyboardInterrupt:
        sys.exit(130)
    except Exception as exc:
        from pathway_atlas.errors import explain

        msg = None if os.environ.get("PATHWAY_ATLAS_DEBUG") else explain(exc)
        if msg is None:
            raise
        print(f"error: {msg}", file=sys.stderr)
        sys.exit(1)


def _main() -> None:
    parser = argparse.ArgumentParser(prog="pathway-atlas")
    sub = parser.add_subparsers(dest="command", required=True)
    fetch = sub.add_parser("fetch", help="download a source into data/raw/ (gitignored)")
    fetch.add_argument("source", choices=["onet", "esco"])
    sub.add_parser("build-cards", help="turn data/raw/ into data/processed/cards.jsonl (gitignored)")
    ag = sub.add_parser("agent", help="answer with a local LLM that calls the MCP tools (ReAct loop)")
    ag.add_argument("question")
    ag.add_argument("--llm", default=None, help="Ollama model with tool support (default qwen3.6:35b)")
    ag.add_argument("--max-steps", type=int, default=8)
    iv = sub.add_parser("interview", help="mock interview for a pasted posting: questions, your answers, feedback")
    iv.add_argument("posting", help="file with the job posting text")
    iv.add_argument("--have", default="", help="skills you already have, comma separated")
    iv.add_argument("--questions", type=int, default=2, help="questions per gap skill")
    iv.add_argument("--skills", type=int, default=3, help="how many gap skills to practise (in learning order)")
    iv.add_argument("--llm", default=None, help="Ollama model (default qwen3.6:35b)")
    iv.add_argument("--details", action="store_true", help="show the full cited facts (as `prep` does) first")
    pp = sub.add_parser("prep", help="job prep: learning order + practice set for a pasted posting (workflow)")
    pp.add_argument("posting", help="file with the job posting text, or - to read it from stdin")
    pp.add_argument("--have", default="", help="skills you already have, comma separated, e.g. 'Python, Git'")
    pp.add_argument("--questions", type=int, default=3, help="practice questions per gap skill")
    pp.add_argument("--llm", default=None, help="Ollama model (default qwen3.6:35b)")
    sub.add_parser("build-graph", help="build the prerequisite graph data/processed/graph.sqlite (gitignored)")
    gs = sub.add_parser("graph-show", help="print graph edges with titles (for review)")
    gs.add_argument("--source", choices=["hand-written", "esco", "onet"])
    gs.add_argument("--contains", help="only lines containing this text (case-insensitive)")
    ev = sub.add_parser("eval-retrieval", help="score dense retrieval against a gold set")
    ev.add_argument("-m", "--model", action="append", help="embedding model (repeatable); default: all known")
    ev.add_argument("--gold", type=Path, default=Path("eval/gold_v0.yaml"))
    ev.add_argument("-v", "--verbose", action="store_true", help="per-question ranks")
    ev.add_argument("--backend", choices=["brute", "qdrant"], default="brute", help="qdrant needs `index` first")
    ev.add_argument("--oracle-kind", action="store_true", help="filter by the answer kind the gold set expects")
    ev.add_argument("--mode", action="append", choices=["dense", "sparse", "hybrid"],
                    help="qdrant search mode (repeatable); default dense")
    ev.add_argument("--rerank", type=int, default=0, metavar="N", help="rerank the top N hits (qdrant only)")
    ev.add_argument("--instruct", default="strict", help="reranker instruction: generic | strict | custom text")
    ix = sub.add_parser("index", help="load cards into Qdrant (needs `docker compose up -d`)")
    ix.add_argument("-m", "--model", default="bge-m3")
    se = sub.add_parser("search", help="search the Qdrant index")
    se.add_argument("query")
    se.add_argument("-m", "--model", default="bge-m3")
    se.add_argument("-k", type=int, default=5)
    se.add_argument("--mode", choices=["dense", "sparse", "hybrid"], default="hybrid")
    se.add_argument("--rerank", type=int, default=0, metavar="N", help="rerank the top N hits with the reranker")
    se.add_argument("--kind", action="append", choices=["occupation", "skill", "tool"], help="repeatable")
    ask = sub.add_parser("ask", help="cited answer from a local LLM (Ollama) over hybrid search")
    ask.add_argument("question")
    ask.add_argument("--llm", default=None, help="Ollama generation model (default: answer.DEFAULT_MODEL)")
    ask.add_argument("--rerank", type=int, default=0, metavar="N", help="toggle: rerank top N per kind (slower)")
    ea = sub.add_parser("eval-answers", help="generate cited answers for the gold set and check citations")
    ea.add_argument("--llm", action="append", help="Ollama generation model (repeatable)")
    ea.add_argument("--gold", type=Path, default=Path("eval/gold_v0.yaml"))
    ea.add_argument("--rerank", type=int, default=0, metavar="N")
    dr = sub.add_parser("doctor", help="check Ollama, models, data files and Qdrant; print fixes")
    dr.add_argument("--llm", default=None, help="agent model to check (default: agent.DEFAULT_MODEL)")
    eg2 = sub.add_parser("eval-grader", help="score the mock-interview grader's verdicts on a grader gold set")
    eg2.add_argument("--gold", type=Path, default=Path("eval/grader_gold.yaml"))
    eg2.add_argument("--llm", default=None, help="Ollama model (default qwen3.6:35b)")
    eg2.add_argument("--repeat", type=int, default=1, help="runs, each on a fresh model load")
    ep = sub.add_parser("eval-prep", help="score prep's skill picking on a prep gold set (no chat model)")
    ep.add_argument("--gold", type=Path, default=Path("eval/prep_gold.yaml"))
    eg = sub.add_parser("eval-agent", help="run the agent on an agent gold set and score it (mechanical checks)")
    eg.add_argument("--gold", type=Path, default=Path("eval/agent_gold_dev.yaml"))
    eg.add_argument("--llm", default=None, help="Ollama model (default: agent.DEFAULT_MODEL)")
    eg.add_argument("--name", default=None, help="results file name under data/cache/agent_eval/")
    eg.add_argument("--repeat", type=int, default=1, metavar="N",
                    help="run every case N times; shows pass rates and the spread (the agent is not repeatable)")
    mc = sub.add_parser("mcp", help="run the MCP server (stdio for MCP clients; --http for http://HOST:PORT/mcp)")
    mc.add_argument("--http", action="store_true", help="Streamable HTTP instead of stdio")
    mc.add_argument("--host", default="127.0.0.1", help="loopback only: 127.0.0.1, localhost or ::1")
    mc.add_argument("--port", type=int, default=8000)
    wb = sub.add_parser("web", help="local web UI for job prep at http://127.0.0.1:PORT (loopback only)")
    wb.add_argument("--port", type=int, default=8080)
    wb.add_argument("--questions", type=int, default=2, help="practice questions per gap skill")
    wb.add_argument("--llm", default=None, help="Ollama model (default qwen3.6:35b)")
    args = parser.parse_args()

    if args.command == "web":
        from pathway_atlas.web import main as web

        web(port=args.port, model=args.llm, questions=args.questions)
        return
    if args.command == "mcp":
        from pathway_atlas.mcp_server import main as serve

        serve(args.http, args.host, args.port)
        return

    if args.command == "doctor":
        from pathway_atlas.agent import DEFAULT_MODEL
        from pathway_atlas.doctor import run as doctor

        sys.exit(doctor("bge-m3", args.llm or DEFAULT_MODEL))

    if args.command == "eval-grader":
        from pathway_atlas.agent import DEFAULT_MODEL
        from pathway_atlas.eval.prep import evaluate_grader

        evaluate_grader(args.gold, args.llm or DEFAULT_MODEL, max(1, args.repeat))
        return

    if args.command == "eval-prep":
        from pathway_atlas.eval.prep import evaluate as evaluate_prep

        evaluate_prep(args.gold)
        return

    if args.command == "eval-agent":
        from pathway_atlas.agent import DEFAULT_MODEL
        from pathway_atlas.eval.agent import evaluate

        if args.repeat < 1:
            parser.error("--repeat must be 1 or more")
        evaluate(args.gold, args.llm or DEFAULT_MODEL, args.name, args.repeat)
        return

    if args.command == "eval-answers":
        from pathway_atlas.answer import DEFAULT_MODEL
        from pathway_atlas.eval.answers import run as run_answers

        run_answers(args.llm or [DEFAULT_MODEL], CARDS, args.gold, args.rerank)
        return

    if args.command == "ask":
        from pathway_atlas.answer import DEFAULT_MODEL, answer, format_answer

        print(format_answer(answer(args.question, args.llm or DEFAULT_MODEL, args.rerank)))
        return

    if args.command == "eval-retrieval":
        from pathway_atlas.embed import MODELS
        from pathway_atlas.eval.retrieval import run

        run(args.model or list(MODELS), CARDS, args.gold, args.verbose, args.backend, args.oracle_kind,
            tuple(args.mode or ["dense"]), args.rerank, args.instruct)
        return

    if args.command == "index":
        from pathway_atlas.eval.retrieval import load_cards
        from pathway_atlas.store import build_index

        print(build_index(load_cards(CARDS), args.model))
        return

    if args.command == "search":
        from pathway_atlas.store import search

        hits = search(args.query, args.model, args.mode, max(args.k, args.rerank), args.kind)
        if args.rerank:
            from pathway_atlas.rerank import rerank

            hits = [{**h, "score": h["rerank_score"]} for h in rerank(args.query, hits, args.rerank)]
        for h in hits[: args.k]:
            print(f"{h['score']:.3f}  {h['kind']:10} {h['title']}  [{h['source_id']}] {h['url']}")
        return

    if args.command == "agent":
        import asyncio

        from pathway_atlas.agent import DEFAULT_MODEL, run

        r = asyncio.run(run(args.question, args.llm or DEFAULT_MODEL, args.max_steps))
        print(r["answer"])
        c = r["citations"]
        print(f"\n[{len(r['steps'])} tool calls, {r['turns']} model turns, stopped: {r['stopped']}; "
              f"{c['cited']} urls cited, {len(c['unknown_urls'])} not from tools: {c['unknown_urls']}"
              f"{'; RED sources named: ' + ', '.join(r['red_names']) if r['red_names'] else ''}"
              f"{'; RED lines removed: ' + str(len(r['red_removed'])) if r['red_removed'] else ''}]")
        errors = sum(s["is_error"] for s in r["steps"])
        if errors:
            print(f"[{errors} tool call(s) failed; details in data/cache/logs/mcp-server.log. The answer may be "
                  f"missing sources. `uv run pathway-atlas doctor` checks the services.]", file=sys.stderr)
        return

    if args.command == "interview":
        import asyncio

        from pathway_atlas.agent import DEFAULT_MODEL
        from pathway_atlas.interview import interview

        text = Path(args.posting).read_text(encoding="utf-8")
        have = [h.strip() for h in args.have.split(",") if h.strip()]
        try:
            asyncio.run(interview(text, have, input, print, args.llm or DEFAULT_MODEL, args.questions, args.skills,
                                  details=args.details))
        except (EOFError, KeyboardInterrupt):
            print("\n[interview stopped]")
        return

    if args.command == "prep":
        import asyncio

        from pathway_atlas.agent import DEFAULT_MODEL
        from pathway_atlas.prep_mode import prepare

        text = sys.stdin.read() if args.posting == "-" else Path(args.posting).read_text(encoding="utf-8")
        have = [h.strip() for h in args.have.split(",") if h.strip()]
        r = asyncio.run(prepare(text, have, args.llm or DEFAULT_MODEL, args.questions))
        print(r["answer"])
        print(f"\n[{len(r['steps'])} tool calls; targets: {', '.join(r['targets'])}; practice for: "
              f"{', '.join(r['gap_skills']) or 'none'}"
              f"{'; guard removed ' + str(len(r['removed'])) + ' line(s)' if r['removed'] else ''}]")
        return

    if args.command == "build-graph":
        from pathway_atlas.graph import build

        for k, v in build(CARDS, RAW_DIR).items():
            print(f"  {k}: {v}")
        return

    if args.command == "graph-show":
        from pathway_atlas.graph import show

        print("\n".join(show(CARDS, args.source, args.contains)))
        return

    if args.command == "build-cards":
        from pathway_atlas.ingest.cards import build

        for k, v in build(RAW_DIR, Path("data/processed/cards.jsonl")).items():
            print(f"  {k}: {v}")
        return

    if args.command == "fetch":
        if args.source == "onet":
            from pathway_atlas.sources import onet as mod
        else:
            from pathway_atlas.sources import esco as mod
        result = mod.fetch(RAW_DIR)
        print("\nRecord in data/sources.yaml:")
        for k, v in result.items():
            print(f"  {k}: {v}")
