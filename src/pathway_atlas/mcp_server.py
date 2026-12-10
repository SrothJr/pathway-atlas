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

from pathway_atlas.compare import JOB_ZONES
from pathway_atlas.compare import compare_occupations as compare_occ
from pathway_atlas.jobs import analyze_posting
from pathway_atlas.prep import prep_material
from pathway_atlas.prereq import check_prerequisites as check_prereq
from pathway_atlas.prereq import learning_path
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
    source_id: str = Field(description="data source: esco, onet or hand-written (our own card)")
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


class CardRef(BaseModel):
    """A short pointer to a card (call search_resources with the title for the full card)."""

    id: str
    kind: Kind
    title: str
    source_id: str


class Evidence(BaseModel):
    statement: str = Field(description="what the source says, in our words; cite url")
    card_id: str
    source_id: str
    url: str


class PracticeSource(BaseModel):
    title: str
    url: str
    owner: str
    license: str
    license_url: str
    kind: str = Field(description="questions | exercises | docs | course")
    lang: str
    verdict: str = Field(description="GREEN (open license) | YELLOW (link only) from the license survey")
    use: str = Field(description="what may be done with it; YELLOW: give the link, never quote or reproduce it")


class JobLink(BaseModel):
    esco: CardRef | None = Field(description="closest ESCO occupation")
    onet: CardRef | None = Field(description="closest O*NET occupation")


class PrepMaterial(BaseModel):
    skill: Card | None = Field(description="the card the skill text was linked to (None: nothing found)")
    twins: list[Card] = Field(description="the same skill/tool in the other source")
    alternatives: list[CardRef] = Field(description="other candidates, in case the link is wrong")
    link_confidence: str | None = Field(description="exact | contains | uncertain (uncertain: check alternatives)")
    occupation: JobLink | None = Field(description="the job, linked in each source (None: no job given)")
    importance: dict[str, str] = Field(description="per source: how important the skill is for the job. "
                                       "ESCO: essential/optional. O*NET: in demand/hot technology (US postings). "
                                       "Not a proficiency level.")
    evidence: list[Evidence]
    related: list[CardRef] = Field(description="similar skills/tools in the map")
    practice_sources: list[PracticeSource] = Field(description="practice/learning sources cleared by the license survey (GREEN open, YELLOW link only)")
    note: str


PREP_NOTE = ("Practice questions or explanations you write from this material are AI-generated: label them so. "
             "This is preparation for the skill, not the employer's real test.")


class KnownSkill(BaseModel):
    input: str
    linked: CardRef | None = Field(description="the card this skill was linked to")
    twins: list[CardRef]
    confidence: str | None = Field(description="exact | contains | uncertain; uncertain links never count as known")


class Requirement2(BaseModel):
    title: str
    known: bool = Field(description="a known skill links to exactly this card (False can still mean 'not checked')")


class JobZone(BaseModel):
    zone: int
    name: str
    education: str


class OccupationProfile(BaseModel):
    input: str
    esco: CardRef | None = Field(description="closest ESCO occupation")
    onet: CardRef | None = Field(description="closest O*NET occupation")
    esco_url: str | None
    onet_url: str | None
    job_zone: JobZone | None = Field(description="O*NET preparation level (1-5): education and experience needed")
    essential_skills: list[Requirement2] = Field(description="ESCO essential skills: broad competences; judge "
                                                 "them against the user's CV yourself, 'known' is exact-match only")
    optional_skill_count: int
    in_demand_tools: list[Requirement2] = Field(description="O*NET tools in demand in US job postings")


class OccupationComparison(BaseModel):
    known_skills: list[KnownSkill] | None = Field(description="how each known skill was linked (None: none given)")
    occupations: list[OccupationProfile]
    shared_essential_skills: list[str] = Field(description="essential in every compared ESCO occupation")
    shared_in_demand_tools: list[str] = Field(description="in demand for every compared O*NET occupation")
    note: str


COMPARE_NOTE = ("'known' is an exact card match only. ESCO essential skills are broad competences a CV rarely "
                "names: judge them from the CV. O*NET 'in demand' and Job Zones describe the US labour market; "
                "Bangladesh employers may differ.")


class EdgeReason(BaseModel):
    needed_for: CardRef = Field(description="the skill this one should be learned before")
    source: str = Field(description="hand-written (Pathway Atlas's own judgement) | esco (ESCO 'essential for the "
                        "skill', reviewed)")
    confidence: str = Field(description="high | medium")
    reason: str
    reviewed_by: str = Field(description="owner | claude-draft (not yet reviewed by the project owner)")


class PrereqStep(BaseModel):
    skill: CardRef
    url: str
    why: list[EdgeReason]


class PrerequisiteCheck(BaseModel):
    status: Literal["ok", "no_graph_data", "target_uncertain"] = Field(
        description="ok | no_graph_data: no prerequisite edges recorded for the target (entry-level OR simply not "
                    "covered; do not claim it has none) | target_uncertain: target not confidently linked, no path "
                    "given; pick from alternatives and call again")
    target: CardRef | None
    target_twins: list[CardRef]
    target_link_confidence: str | None = Field(description="exact | contains | uncertain")
    alternatives: list[CardRef] = Field(description="other candidates for the target, in case the link is wrong")
    known_skills: list[KnownSkill] = Field(description="how each known skill was linked; uncertain never counts")
    already_known_target: bool = Field(description="a known skill links to the target itself")
    missing: list[PrereqStep] = Field(description="prerequisites not covered by known skills, in learning order "
                                      "(each one comes after its own prerequisites)")
    covered: list[PrereqStep] = Field(description="prerequisites the known skills already cover (their own "
                                      "prerequisites are assumed known too)")
    note: str


PREREQ_NOTE = ("A prerequisite here means 'helps a lot to learn first', not 'impossible without'. The graph is "
               "small and covers core ICT skills; edges with reviewed_by 'claude-draft' are not yet reviewed by the "
               "project owner. Cite skill urls (ESCO / O*NET) and say which edges are the project's own judgement "
               "(source hand-written).")


class PlanStep(BaseModel):
    skill: CardRef
    url: str
    requested: bool = Field(description="True: one of target_skills; False: a prerequisite the plan added")
    input: str | None = Field(description="the target_skills text this step came from (requested steps only)")
    has_graph_data: bool = Field(description="False: no prerequisite edges recorded for this target (not the "
                                 "same as 'none needed')")
    needed_for: list[EdgeReason] = Field(description="later steps this one prepares for, with the reason")


class Covered(BaseModel):
    skill: CardRef
    needed_for: list[str] = Field(description="titles of plan skills this known skill already prepares for")


class SkippedTarget(BaseModel):
    input: str
    reason: str = Field(description="not confidently linked | already known | same skill as an earlier target")
    linked: CardRef | None
    alternatives: list[CardRef] = Field(description="other candidates if it was not confidently linked")


class SteppingStone(BaseModel):
    job: CardRef
    url: str
    confidence: str = Field(description="medium (O*NET Primary relatedness) | low (Supplemental)")
    reason: str


class LearningPlan(BaseModel):
    known_skills: list[KnownSkill]
    steps: list[PlanStep] = Field(description="one learning order for all targets: every step comes after the "
                                  "steps it needs; shared prerequisites appear once")
    covered: list[Covered]
    skipped: list[SkippedTarget]
    occupation: CardRef | None = Field(description="O*NET occupation the job was linked to (None: no job given)")
    occupation_url: str | None
    job_zone: JobZone | None
    stepping_stones: list[SteppingStone] = Field(description="related jobs needing less preparation (O*NET): "
                                                 "possible first jobs on the way to the target job")
    note: str


PLAN_NOTE = ("The order is one valid order, not the only one; steps with no edges between them can be learned in "
             "any order or in parallel. Prerequisite edges are small and mostly hand-written (project's own "
             "judgement; reviewed_by tells if the owner reviewed them). Stepping stones and Job Zones come from "
             "O*NET (US labour market); Bangladesh career routes may differ. Cite skill and job urls.")


def _ref(hit: dict) -> CardRef:
    return CardRef(**{f: hit[f] for f in CardRef.model_fields})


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
    a per-requirement breakdown. Use it whenever the user pastes a posting, even a short one (a job title plus a
    few requirement lines) and even when they also ask what they are missing.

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


@server.tool(annotations=ToolAnnotations(read_only_hint=True, idempotent_hint=True, open_world_hint=False))
def get_prep_material(
    skill: Annotated[str, Field(description="a skill or tool name, e.g. 'PostgreSQL' or 'unit testing'")],
    occupation: Annotated[str | None, Field(description="target job, e.g. 'database administrator'")] = None,
) -> PrepMaterial:
    """Material to prepare for one skill: the cited skill cards (definition, from ESCO and/or O*NET), how important
    the skill is for the target job according to each source, related skills, and links to open-licensed
    practice sources.

    Use it per gap skill (e.g. from analyze_job_requirements) to write practice questions or a study note.
    Check `skill`: if it looks wrong, pick from `alternatives` and call again with that title (English titles link
    best; Bangla input links less reliably). Cite `evidence` urls. Everything you generate from this is
    AI-generated and must be labeled so; it is skill practice, not the employer's real exam.
    """
    skill = skill.strip()
    if not skill:
        raise ToolError("skill is empty")
    try:
        r = prep_material(skill, (occupation or "").strip() or None)
    except Exception as exc:
        raise _backend_error(exc) from exc
    occ = r["occupation"]
    return PrepMaterial(
        skill=_card(r["skill"]) if r["skill"] else None, twins=[_card(t) for t in r["twins"]],
        alternatives=[_ref(a) for a in r["alternatives"]], link_confidence=r["link_confidence"],
        occupation=JobLink(**{k: (_ref(v) if v else None) for k, v in occ.items()}) if occ else None,
        importance=r["importance"], evidence=[Evidence(**e) for e in r["evidence"]],
        related=[_ref(h) for h in r["related"]],
        practice_sources=[PracticeSource(**{f: s[f] for f in PracticeSource.model_fields}) for s in r["practice_sources"]],
        note=PREP_NOTE)


@server.tool(annotations=ToolAnnotations(read_only_hint=True, idempotent_hint=True, open_world_hint=False))
def compare_occupations(
    occupations: Annotated[list[str], Field(min_length=1, max_length=4,
                                            description="1-4 target jobs, e.g. ['web developer', 'data analyst']")],
    known_skills: Annotated[list[str] | None, Field(max_length=50, description="the user's skills, short names "
                                                    "('Python', 'PostgreSQL', 'unit testing'), e.g. from a CV")] = None,
) -> OccupationComparison:
    """Compare target jobs: required skills (ESCO essential), tools in demand (O*NET), preparation needed (O*NET
    Job Zone), what the jobs share, and, if known_skills are given, which requirements the user already covers.

    Use it to choose between career targets named by the user, or for a gap analysis from a CV against named jobs.
    Not for a pasted job posting (a title followed by requirement lines): use analyze_job_requirements for that,
    so the posting's own requirements are compared, not a generic job profile. Pass skills as short names;
    check `known_skills` for how each was linked: 'uncertain' links (e.g. a framework not in the map) never count.
    'known: false' means 'no exact match', not 'certainly missing': judge broad ESCO skills from the CV.
    Cite esco_url / onet_url.
    """
    occupations = [o.strip() for o in occupations if o.strip()]
    if not occupations:
        raise ToolError("no occupation given")
    skills = [k.strip() for k in (known_skills or []) if k.strip()] or None
    try:
        r = compare_occ(occupations, skills)
    except Exception as exc:
        raise _backend_error(exc) from exc
    return OccupationComparison(
        known_skills=None if r["known_skills"] is None else [
            KnownSkill(input=k["input"], linked=_ref(k["card"]) if k["card"] else None,
                       twins=[_ref(t) for t in k["twins"]], confidence=k["confidence"]) for k in r["known_skills"]],
        occupations=[OccupationProfile(
            input=d["input"], esco=_ref(d["esco"]) if d["esco"] else None, onet=_ref(d["onet"]) if d["onet"] else None,
            esco_url=d["esco"] and d["esco"]["url"], onet_url=d["onet"] and d["onet"]["url"],
            job_zone=JobZone(**d["job_zone"]) if d["job_zone"] else None,
            essential_skills=[Requirement2(**x) for x in d["essential_skills"]],
            optional_skill_count=d["optional_skill_count"],
            in_demand_tools=[Requirement2(**x) for x in d["in_demand_tools"]]) for d in r["occupations"]],
        shared_essential_skills=r["shared_essential_skills"], shared_in_demand_tools=r["shared_in_demand_tools"],
        note=COMPARE_NOTE)


@server.tool(annotations=ToolAnnotations(read_only_hint=True, idempotent_hint=True, open_world_hint=False))
def check_prerequisites(
    target: Annotated[str, Field(description="the skill or tool to learn, e.g. 'Django' or 'Kubernetes'")],
    known_skills: Annotated[list[str] | None, Field(max_length=50, description="skills the user already has, "
                                                    "short names ('Python', 'HTML'), e.g. from a CV")] = None,
) -> PrerequisiteCheck:
    """What to learn before a target skill, given the user's known skills: missing prerequisites in learning order,
    each with the edge that explains it (source, confidence, reason), plus prerequisites already covered.

    Use it per gap skill to order a learning path, or to answer "am I ready for X?". Check `status` first:
    'no_graph_data' means the graph has no edges for the target (not 'no prerequisites'); 'target_uncertain' means
    the target was not confidently linked: call again with a title from `alternatives`. Known skills cut the
    walk: knowing Python counts as knowing what Python needs.
    """
    target = target.strip()
    if not target:
        raise ToolError("target is empty")
    skills = [k.strip() for k in (known_skills or []) if k.strip()]
    try:
        r = check_prereq(target, skills)
    except FileNotFoundError as exc:
        log.exception("graph missing")
        raise ToolError("prerequisite graph not built on this server (run `pathway-atlas build-graph`)") from exc
    except Exception as exc:
        raise _backend_error(exc) from exc

    def step(s: dict) -> PrereqStep:
        return PrereqStep(skill=_ref(s["card"]), url=s["card"]["url"], why=[
            EdgeReason(needed_for=_ref(w["needed_for"]), **{k: w[k] for k in ("source", "confidence", "reason",
                                                                              "reviewed_by")}) for w in s["why"]])

    return PrerequisiteCheck(
        status=r["status"], target=_ref(r["target"]) if r["target"] else None,
        target_twins=[_ref(c) for c in r["target_twins"]], target_link_confidence=r["target_confidence"],
        alternatives=[_ref(a) for a in r["alternatives"]],
        known_skills=[KnownSkill(input=k["input"], linked=_ref(k["card"]) if k["card"] else None,
                                 twins=[_ref(t) for t in k["twins"]], confidence=k["confidence"])
                      for k in r["known_skills"]],
        already_known_target=r["already_known_target"],
        missing=[step(s) for s in r["missing"]], covered=[step(s) for s in r["covered"]], note=PREREQ_NOTE)


@server.tool(annotations=ToolAnnotations(read_only_hint=True, idempotent_hint=True, open_world_hint=False))
def plan_learning_path(
    target_skills: Annotated[list[str], Field(min_length=1, max_length=30, description="skills to learn, short "
                                              "names, e.g. the gaps found for a job ('Django', 'Docker')")],
    known_skills: Annotated[list[str] | None, Field(max_length=50, description="skills the user already has, "
                                                    "e.g. from a CV")] = None,
    occupation: Annotated[str | None, Field(description="target job, e.g. 'database administrator', for Job Zone "
                                            "and stepping-stone jobs")] = None,
) -> LearningPlan:
    """One ordered learning plan for several target skills: their missing prerequisites are added, shared ones
    appear once, and every step comes after what it needs. Each step says what it prepares for and why.
    Optionally, for a target job: O*NET Job Zone and related jobs that need less preparation (stepping stones).

    Use it after finding gap skills (analyze_job_requirements, compare_occupations) to turn them into a study
    order. Check `skipped`: targets not confidently linked are left out (retry with a title from alternatives).
    Steps with has_graph_data false have no prerequisite data, which is not proof they need none.
    """
    targets = [s.strip() for s in target_skills if s.strip()]
    if not targets:
        raise ToolError("no target skill given")
    skills = [k.strip() for k in (known_skills or []) if k.strip()]
    try:
        r = learning_path(targets, skills, (occupation or "").strip() or None)
    except FileNotFoundError as exc:
        log.exception("graph missing")
        raise ToolError("prerequisite graph not built on this server (run `pathway-atlas build-graph`)") from exc
    except Exception as exc:
        raise _backend_error(exc) from exc
    occ, zone = r["occupation"], r["job_zone"]
    return LearningPlan(
        known_skills=[KnownSkill(input=k["input"], linked=_ref(k["card"]) if k["card"] else None,
                                 twins=[_ref(t) for t in k["twins"]], confidence=k["confidence"])
                      for k in r["known_skills"]],
        steps=[PlanStep(skill=_ref(s["card"]), url=s["card"]["url"], requested=s["requested"], input=s["input"],
                        has_graph_data=s["has_graph_data"],
                        needed_for=[EdgeReason(needed_for=_ref(w["needed_for"]), **{
                            k: w[k] for k in ("source", "confidence", "reason", "reviewed_by")})
                            for w in s["needed_for"]]) for s in r["steps"]],
        covered=[Covered(skill=_ref(c["card"]), needed_for=c["needed_for"]) for c in r["covered"]],
        skipped=[SkippedTarget(input=s["input"], reason=s["reason"], linked=_ref(s["card"]) if s["card"] else None,
                               alternatives=[_ref(a) for a in s["alternatives"]]) for s in r["skipped"]],
        occupation=_ref(occ) if occ else None, occupation_url=occ["url"] if occ else None,
        job_zone=JobZone(zone=zone, name=JOB_ZONES[zone][0], education=JOB_ZONES[zone][1]) if zone else None,
        stepping_stones=[SteppingStone(job=_ref(s["card"]), url=s["card"]["url"], confidence=s["confidence"],
                                       reason=s["reason"]) for s in r["stepping_stones"]],
        note=PLAN_NOTE)


LOOPBACK = ("127.0.0.1", "localhost", "::1")


def main(http: bool = False, host: str = "127.0.0.1", port: int = 8000) -> None:
    """stdio (default): started by an MCP client. http: Streamable HTTP at http://HOST:PORT/mcp.

    HTTP is stateless (no session: our tools only read) with plain JSON responses. Loopback only: the SDK then
    turns on DNS-rebinding protection (requests with a foreign Host/Origin header are refused). A public server
    needs authentication and rate limits first, so other hosts are refused here.
    """
    if not http:
        server.run("stdio")
        return
    if host not in LOOPBACK:
        raise SystemExit(f"refusing to listen on {host}: only {', '.join(LOOPBACK)} (no auth yet; see Lesson 14)")
    server.run("streamable-http", host=host, port=port, stateless_http=True, json_response=True)
