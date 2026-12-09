"""Cards in Qdrant: one collection per embedding model, one point per card.

A point = id + vector + payload. The payload is the whole card (title, text, kind, source, url, license,
attribution, metadata), so a search hit already carries everything needed to cite it.
Qdrant runs from compose.yaml (`docker compose up -d`), data in ./qdrant_storage (gitignored).
"""

import uuid

from qdrant_client import QdrantClient, models

from pathway_atlas.embed import embed

QDRANT_URL = "http://localhost:6333"
FILTER_FIELDS = ("kind", "source_id")  # payload fields we index for fast filtering


def collection_name(model: str) -> str:
    return "cards__" + model.replace(":", "_")


def point_id(card_id: str) -> str:
    """Qdrant ids must be integers or UUIDs; derive a stable UUID from our card id."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, card_id))


def client() -> QdrantClient:
    return QdrantClient(QDRANT_URL)


def build_index(cards: list[dict], model: str, batch: int = 128) -> dict:
    """(Re)create the collection for `model` and load every card. Safe to re-run: it starts from empty."""
    qc = client()
    name = collection_name(model)
    vecs = embed([c["text"] for c in cards], model, "document")
    if qc.collection_exists(name):
        qc.delete_collection(name)
    qc.create_collection(name, vectors_config=models.VectorParams(size=len(vecs[0]), distance=models.Distance.COSINE))
    for field in FILTER_FIELDS:
        qc.create_payload_index(name, field, models.PayloadSchemaType.KEYWORD)
    points = [models.PointStruct(id=point_id(c["id"]), vector=v, payload=c) for c, v in zip(cards, vecs)]
    for i in range(0, len(points), batch):
        qc.upsert(name, points[i : i + batch])
    return {"collection": name, "points": qc.count(name).count, "dims": len(vecs[0])}


def search_vector(vector: list[float], model: str, limit: int = 10, kinds: list[str] | None = None) -> list[dict]:
    """Nearest cards to an already-embedded query. kinds=["occupation"] restricts by card kind."""
    flt = None
    if kinds:
        flt = models.Filter(must=[models.FieldCondition(key="kind", match=models.MatchAny(any=kinds))])
    hits = client().query_points(collection_name(model), query=vector, query_filter=flt, limit=limit).points
    return [{**h.payload, "score": h.score} for h in hits]


def search(query: str, model: str = "bge-m3", limit: int = 10, kinds: list[str] | None = None) -> list[dict]:
    """Embed a question and return the nearest cards (payload + score), best first."""
    return search_vector(embed([query], model, "query")[0], model, limit, kinds)
