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

from pathway_atlas.store import search

Kind = Literal["occupation", "skill", "tool"]
MODEL = "bge-m3"  # embedding model of the Qdrant index (chosen in Lesson 3)
MAX_LIMIT = 25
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
    except Exception as exc:  # e.g. Ollama or Qdrant not running; full traceback stays in the server log
        log.exception("search failed")
        raise ToolError(f"search backend unavailable ({type(exc).__name__}): check Ollama and Qdrant") from exc
    return SearchResult(query=query, results=[Card(**{f: h[f] for f in Card.model_fields}) for h in hits])


def main() -> None:
    server.run("stdio")
