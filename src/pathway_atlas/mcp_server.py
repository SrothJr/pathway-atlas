"""Pathway Atlas MCP server (Phase 3). Lesson 9: docs/lessons/09-mcp/.

MCP (Model Context Protocol) lets any MCP client (Claude Desktop, Claude Code, an agent we write later) discover
and call our tools. Tools here expose retrieval and structured data only: no server-side LLM. The client's own
model decides when to call a tool and writes the answer; we return cards it can cite.

Transport: stdio. The client starts `pathway-atlas mcp` as a subprocess and sends JSON-RPC over stdin/stdout,
so nothing in this process may print to stdout. Run from the repo root (relative data/cache paths).
"""

import logging
from typing import Annotated, Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import ToolAnnotations
from pydantic import BaseModel, Field

from pathway_atlas.jobs import analyze_posting
from pathway_atlas.store import search

Kind = Literal["occupation", "skill", "tool"]
MODEL = "bge-m3"  # embedding model of the Qdrant index (chosen in Lesson 3)
MAX_LIMIT = 25
MAX_POSTING_CHARS = 20_000  # about 3000 words; longer pastes are rejected with a readable error
log = logging.getLogger(__name__)
logging.getLogger("httpx").setLevel(logging.WARNING)  # one INFO line per HTTP request is noise on stderr

server = MCPServer(
    "pathway-atlas",
    instructions=(
        "Retrieval over an ICT career map: occupations (ESCO, O*NET), skills (ESCO) and software tools (O*NET). "
        "Each result carries url, license and attribution; cite them when you use a result. "
        "Results are reference cards, not live job market data."
    ),
)


class Card(BaseModel):
    """One search hit: a card plus what is needed to cite it."""

    id: str = Field(description="stable card id, e.g. esco:skill:<uuid> or onet:tool:<name>")
    kind: Kind
    title: str
    text: str = Field(description="card text the score was computed on")
    source_id: str = Field(description="data source: esco or onet")
    url: str = Field(description="link to the original record")
    license: str
    attribution: str = Field(description="attribution text the license asks for")
    score: float = Field(description="hybrid RRF score; only meaningful for ranking within one call")


class SearchResult(BaseModel):
    query: str
    results: list[Card]


class Requirement(BaseModel):
    requirement: str = Field(description="one requirement as found in the posting (lead-ins like 'must know' removed)")
    matches: list[Card] = Field(description="best skill/tool cards for this requirement alone")


class JobAnalysis(BaseModel):
    title: str | None = Field(description="job title if the posting starts with one")
    occupations: list[Card] = Field(description="occupations matching the whole posting")
    matches: list[Card] = Field(description="skills/tools for the whole posting, best first (the main ranking)")
    requirements: list[Requirement] = Field(description="per-requirement breakdown, in posting order")
    set_aside: list[str] = Field(description="lines not searched: degree, years of experience, logistics")
    skipped: list[str] = Field(description="requirements beyond the per-call limit, not searched")


def _card(hit: dict) -> Card:
    return Card(**{f: hit[f] for f in Card.model_fields})


def _backend_error(exc: Exception) -> ToolError:
    """Ollama or Qdrant not running, etc.: full traceback stays in the server log, the model gets a hint."""
    log.exception("search failed")
    return ToolError(f"search backend unavailable ({type(exc).__name__}): check Ollama and Qdrant")


@server.tool(annotations=ToolAnnotations(read_only_hint=True, idempotent_hint=True, open_world_hint=False))
def search_resources(
    query: Annotated[str, Field(description="question, skill name, or a requirement line from a job posting")],
    kinds: Annotated[list[Kind] | None, Field(description="only these card kinds; omit for all")] = None,
    limit: Annotated[int, Field(ge=1, le=MAX_LIMIT, description="number of results")] = 10,
) -> SearchResult:
    """Search the ICT career map (occupations, skills, tools) with hybrid dense + keyword search.

    Works with English or Bangla queries. Use kinds=["occupation"] to find jobs, kinds=["skill", "tool"] to find
    what to learn: without a filter, skills usually outnumber occupations. For a long job posting, search each
    requirement separately rather than pasting the whole posting.
    """
    query = query.strip()
    if not query:
        raise ToolError("query is empty")  # ToolError: this message is shown to the client's model
    try:
        hits = search(query, MODEL, "hybrid", limit, list(kinds) if kinds else None)
    except Exception as exc:
        raise _backend_error(exc) from exc
    return SearchResult(query=query, results=[_card(h) for h in hits])


@server.tool(annotations=ToolAnnotations(read_only_hint=True, idempotent_hint=True, open_world_hint=False))
def analyze_job_requirements(
    posting: Annotated[str, Field(description="the job posting text, pasted as-is (English or Bangla)")],
    limit: Annotated[int, Field(ge=1, le=MAX_LIMIT, description="skills/tools for the whole posting")] = 10,
    per_requirement: Annotated[int, Field(ge=1, le=5, description="matches per single requirement")] = 3,
) -> JobAnalysis:
    """Map a pasted job posting onto the ICT career map: matching occupations, the skills/tools it asks for, and
    a per-requirement breakdown.

    `matches` (whole posting, best first) is the best ranking for a quick overview. `requirements` covers more of
    what the posting asks for (on long postings ~0.73 vs ~0.60 of the right cards): use it for a gap analysis,
    requirement by requirement, against what the user already knows. Requirements whose matches look
    unrelated are probably not covered by the map (e.g. certifications like CCNA): say so instead of guessing.
    `set_aside` lists lines that were not searched (degree, years of experience, logistics).
    Splitting is rule-based (no language model), so unusual formatting can produce odd requirement lines.
    """
    posting = posting.strip()
    if not posting:
        raise ToolError("posting is empty")
    if len(posting) > MAX_POSTING_CHARS:
        raise ToolError(f"posting is too long ({len(posting)} characters, max {MAX_POSTING_CHARS})")
    try:
        r = analyze_posting(posting, limit, per_requirement)
    except Exception as exc:
        raise _backend_error(exc) from exc
    return JobAnalysis(
        title=r["title"], occupations=[_card(h) for h in r["occupations"]], matches=[_card(h) for h in r["matches"]],
        requirements=[Requirement(requirement=q["requirement"], matches=[_card(h) for h in q["matches"]])
                      for q in r["requirements"]],
        set_aside=r["set_aside"], skipped=r["skipped"])


def main() -> None:
    server.run("stdio")
