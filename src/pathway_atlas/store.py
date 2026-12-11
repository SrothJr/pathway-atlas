"""Cards in Qdrant: one collection per embedding model, one point per card.

A point = id + vector + payload. The payload is the whole card (title, text, kind, source, url, license,
attribution, metadata), so a search hit already carries everything needed to cite it.
Qdrant runs from compose.yaml (`docker compose up -d`), data in ./qdrant_storage (gitignored).
"""

import re
import uuid

from qdrant_client import QdrantClient, models

from pathway_atlas.config import qdrant_url
from pathway_atlas.embed import embed
from pathway_atlas.sparse import doc_vectors, query_vector

FILTER_FIELDS = ("kind", "source_id")  # payload fields we index for fast filtering


def collection_name(model: str) -> str:
    return "cards__" + model.replace(":", "_")


def point_id(card_id: str) -> str:
    """Qdrant ids must be integers or UUIDs; derive a stable UUID from our card id."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, card_id))


def client() -> QdrantClient:
    return QdrantClient(qdrant_url())


DENSE, SPARSE = "dense", "bm25"  # names of the two vectors each point carries
MODES = ("dense", "sparse", "hybrid")
CANDIDATES = 100  # hybrid: how many hits each side contributes before RRF fusion
TITLE_REPEAT = 2  # extra copies of the card title in the BM25 text (title words count more); set from Lesson 5 sweep
RRF_WEIGHTS = (1.0, 0.3)  # (dense, sparse) weights in RRF fusion; set from Lesson 5 sweep

# Hand-written cards end with "It goes with: Python, REST APIs, ...". Those are the names of OTHER cards, so they
# made e.g. FastAPI outrank "RESTful API" for "Build and consume REST APIs" (retrieval regression, gold v0 dev).
# The sentence stays in the card text and payload (the agent still reads it); it is only left out of the vectors.
GOES_WITH = re.compile(r"\s*It goes with:[^\n]*")


def index_text(card: dict) -> str:
    """The text we embed and BM25-index for a card: its text minus neighbour lists on hand-written cards."""
    return GOES_WITH.sub("", card["text"]) if card["source_id"] == "hand-written" else card["text"]


def build_index(cards: list[dict], model: str, batch: int = 128, title_repeat: int = TITLE_REPEAT,
                name: str | None = None) -> dict:
    """(Re)create the collection for `model` and load every card with a dense and a BM25 vector. Safe to re-run."""
    qc = client()
    name = name or collection_name(model)
    texts = [index_text(c) for c in cards]
    vecs = embed(texts, model, "document")
    sparse = doc_vectors([(c["title"] + "\n") * title_repeat + t for c, t in zip(cards, texts)])
    if qc.collection_exists(name):
        qc.delete_collection(name)
    qc.create_collection(
        name,
        vectors_config={DENSE: models.VectorParams(size=len(vecs[0]), distance=models.Distance.COSINE)},
        sparse_vectors_config={SPARSE: models.SparseVectorParams(modifier=models.Modifier.IDF)},
    )
    for field in FILTER_FIELDS:
        qc.create_payload_index(name, field, models.PayloadSchemaType.KEYWORD)
    points = [models.PointStruct(id=point_id(c["id"]), vector={DENSE: v, SPARSE: sv}, payload=c)
              for c, v, sv in zip(cards, vecs, sparse)]
    for i in range(0, len(points), batch):
        qc.upsert(name, points[i : i + batch])
    return {"collection": name, "points": qc.count(name).count, "dims": len(vecs[0])}


def search_embedded(query: str, dense_vec: list[float], model: str, mode: str = "hybrid", limit: int = 10,
                    kinds: list[str] | None = None, weights: tuple[float, float] = RRF_WEIGHTS,
                    collection: str | None = None) -> list[dict]:
    """Search with an already-embedded query. mode: dense (meaning), sparse (BM25 keywords), hybrid (RRF of both).
    kinds=["occupation"] restricts by card kind; the filter is applied inside each search, not afterwards."""
    flt = None
    if kinds:
        flt = models.Filter(must=[models.FieldCondition(key="kind", match=models.MatchAny(any=kinds))])
    name, qc = collection or collection_name(model), client()
    if mode == "dense":
        res = qc.query_points(name, query=dense_vec, using=DENSE, query_filter=flt, limit=limit)
    elif mode == "sparse":
        res = qc.query_points(name, query=query_vector(query), using=SPARSE, query_filter=flt, limit=limit)
    elif mode == "hybrid":
        res = qc.query_points(
            name,
            prefetch=[models.Prefetch(query=dense_vec, using=DENSE, filter=flt, limit=CANDIDATES),
                      models.Prefetch(query=query_vector(query), using=SPARSE, filter=flt, limit=CANDIDATES)],
            query=models.RrfQuery(rrf=models.Rrf(weights=list(weights))),
            limit=limit,
        )
    else:
        raise ValueError(f"mode must be one of {MODES}")
    return [{**h.payload, "score": h.score} for h in res.points]


def search(query: str, model: str = "bge-m3", mode: str = "hybrid", limit: int = 10,
           kinds: list[str] | None = None) -> list[dict]:
    """Embed a question and return the best cards (payload + score), best first."""
    return search_embedded(query, embed([query], model, "query")[0], model, mode, limit, kinds)
