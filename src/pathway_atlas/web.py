"""Local web UI for job prep (`pathway-atlas web`). Same workflow as `prep`, shown as a page.

Two requests, so the page fills in fast:
  POST /api/plan      tools only, no LLM (about 1 s): gap skills, learning order, importance, practice links
  POST /api/practice  the one model call: practice questions (AI-generated), guarded in code like `prep`
/api/practice re-runs the tool part instead of keeping state between requests (it is cheap and deterministic).

Privacy: binds to 127.0.0.1 by default. The posting is held only for the request: never saved or logged
(uvicorn's access log records the path, not the body).
"""

from pathlib import Path

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Route

from pathway_atlas.agent import DEFAULT_MODEL
from pathway_atlas.prep_mode import gather, write_practice

PAGE = Path(__file__).parent / "web_ui" / "index.html"
MAX_POSTING_CHARS = 20_000
QUIET = lambda _msg: None


async def _inputs(request: Request) -> tuple[str, list[str]]:
    body = await request.json()
    posting = str(body.get("posting", "")).strip()[:MAX_POSTING_CHARS]
    have = [s.strip() for s in str(body.get("have", "")).split(",") if s.strip()]
    if not posting:
        raise ValueError("Paste a job posting first.")
    return posting, have


def _ui_plan(g: dict) -> dict:
    """Reshape the tool results for the page. Every url still comes straight from a tool result."""
    plan = g["plan"]
    steps = []
    for s in plan["steps"]:
        steps.append({
            "title": s["skill"]["title"],
            "role": "gap" if s["requested"] else "prerequisite",
            "url": s["url"],
            "before": [{"title": e["needed_for"]["title"], "reason": e.get("reason", ""),
                        "source": e.get("source", ""), "reviewed_by": e.get("reviewed_by", "")}
                       for e in s["needed_for"]],
        })
    skills = [{
        "title": p["skill"]["title"],
        "evidence": [{"statement": e["statement"], "url": e["url"]} for e in p["evidence"]],
        "practice": [{"title": s["title"], "url": s["url"], "verdict": s["verdict"], "use": s["use"],
                      "license": s.get("license", "")} for s in p["practice_sources"]],
    } for p in g["prep"]]
    occ = plan.get("occupation")
    return {
        "job": g["job"],
        "occupation": {"title": occ["title"], "url": plan.get("occupation_url")} if occ else None,
        "job_zone": plan.get("job_zone"),
        "known": [s["input"] for s in plan["skipped"] if s["reason"] == "already known"],
        "not_planned": [{"skill": s["input"], "reason": s["reason"]}
                        for s in plan["skipped"] if s["reason"] != "already known"],
        "unmatched": [{"requirement": u["requirement"], "near": u["near"]} for u in g["unmatched"]],
        "steps": steps,
        "skills": skills,
        "note": plan.get("note", ""),
    }


def _error(exc: Exception) -> JSONResponse:
    from pathway_atlas.errors import explain
    if isinstance(exc, ValueError):
        return JSONResponse({"error": str(exc)}, status_code=400)
    known = explain(exc)  # service down, model not pulled...: one line with the fix
    if known is None:
        raise exc  # a bug: let it show as a 500 with the traceback on the console
    return JSONResponse({"error": known}, status_code=503)


async def page(_request: Request) -> FileResponse:
    return FileResponse(PAGE)


async def api_plan(request: Request) -> JSONResponse:
    try:
        posting, have = await _inputs(request)
        return JSONResponse(_ui_plan(await gather(posting, have, QUIET)))
    except Exception as exc:  # noqa: BLE001 - _error re-raises anything it does not recognise
        return _error(exc)


async def api_practice(request: Request) -> JSONResponse:
    try:
        posting, have = await _inputs(request)
        g = await gather(posting, have, QUIET)
        practice, removed = await write_practice(g["prep"], request.app.state.model, request.app.state.questions,
                                                 QUIET)
        return JSONResponse({"markdown": practice, "removed": len(removed)})
    except Exception as exc:  # noqa: BLE001 - _error re-raises anything it does not recognise
        return _error(exc)


def make_app(model: str = DEFAULT_MODEL, questions: int = 2) -> Starlette:
    app = Starlette(routes=[Route("/", page), Route("/api/plan", api_plan, methods=["POST"]),
                            Route("/api/practice", api_practice, methods=["POST"])])
    app.state.model, app.state.questions = model, questions
    return app


def main(host: str = "127.0.0.1", port: int = 8080, model: str | None = None, questions: int = 2) -> None:
    import uvicorn
    print(f"Pathway Atlas UI: http://{host}:{port}  (Ctrl+C to stop)")
    uvicorn.run(make_app(model or DEFAULT_MODEL, questions), host=host, port=port, log_level="warning")
