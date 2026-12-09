# Lesson 4: Dense search in a vector database (Qdrant) (2026-12-09)

Goal: move the cards from "compare against everything in a Python loop" to a real vector database. Keep the
gold-set numbers identical, and add the one thing a loop does badly: filtering by metadata.

Run from the repo root. Needs Ollama with `bge-m3`, Docker, and `data/processed/cards.jsonl`.

---

## 1. Terms

- **Vector database**: stores vectors and finds the nearest ones to a query vector quickly. Qdrant is one; others
  are pgvector (Postgres), Milvus, Weaviate. We use Qdrant because it does dense + sparse (hybrid, step 2e) in one place.
- **Collection**: a named set of points, all with the same vector size and distance measure (like a table).
  We use one collection per embedding model: `cards__bge-m3`. Vectors from different models must never be mixed.
- **Point**: one stored item = **id** + **vector** + **payload**. Qdrant ids must be numbers or UUIDs, so we turn
  each card id (`esco:skill:...`) into a stable UUID (`uuid5`). The same card always gets the same point id.
- **Payload**: JSON stored next to the vector. We store the *whole card*: title, text, kind, source, URL, license,
  attribution. A hit can then be cited without looking anything up elsewhere.
- **Payload index**: makes filtering on a field fast. We index `kind` and `source_id`.
- **Filter**: "only points where kind is occupation". Qdrant applies it *during* the search, so you still get
  k results that all match. (Filtering after a top-10 search could leave you with 0 results.)
- **Dense** search: what we've done so far. Every text becomes one vector, and closeness of meaning is what counts.
  The opposite is **sparse** (keyword, BM25), which comes in 2e.
- **ANN** (approximate nearest neighbours): with millions of points, Qdrant uses an index (HNSW) that checks only
  part of the data and is almost always right. With 957 points it effectively checks everything.

## 2. What was set up (and how to undo it)

| change | undo |
|---|---|
| `compose.yaml`: Qdrant `v1.20.3` (pinned version), ports 6333/6334 on **localhost only** | `docker compose down` |
| data stored in `./qdrant_storage/` (gitignored) | `rm -rf qdrant_storage/` |
| Docker image `qdrant/qdrant:v1.20.3` downloaded | `docker image rm qdrant/qdrant:v1.20.3` |
| Python dependency `qdrant-client` 1.20 | `uv remove qdrant-client` |

The container restarts automatically with Docker (`restart: unless-stopped`). Web dashboard to look around:
http://localhost:6333/dashboard

## 3. Commands

```bash
docker compose up -d                                   # start Qdrant
uv run pathway-atlas index                             # (re)build collection cards__bge-m3 from cards.jsonl
uv run pathway-atlas search "Linux command line" -k 5
uv run pathway-atlas search "testing software to find bugs" --kind occupation
uv run pathway-atlas eval-retrieval -m bge-m3 --backend qdrant
uv run pathway-atlas eval-retrieval -m bge-m3 --backend qdrant --oracle-kind
```

`index` deletes and rebuilds the collection each time, so it's always safe to re-run after `build-cards`.

## 4. Results (gold set v0, bge-m3)

| run | hit@1 | hit@5 | recall@10 | MRR | occupation hit@1 |
|---|---|---|---|---|---|
| brute force (2c) | 0.86 | 0.96 | 0.75 | 0.91 | 0.71 |
| Qdrant | 0.86 | 0.96 | 0.75 | 0.91 | 0.71 |
| Qdrant + oracle kind filter | 0.93 | 1.00 | 0.81 | 0.96 | **1.00** |

- **Identical numbers** for brute force and Qdrant: the move changed *where* vectors live, not *what* is found.
  Always check this when changing infrastructure. If the numbers had moved, something would be broken.
- **Oracle** means we cheated on purpose: the filter came from the gold set's question type. That gives an
  upper bound: "if we always knew which kind of answer is wanted, occupation questions would be perfect".
- In the product we won't need a guessing classifier. Each MCP tool knows what it wants: `compare_pathways`
  searches occupations, and `analyze_job_requirements` searches skills + tools. So the filter is realistic.
- Postings didn't change (recall@10 0.59). They need several kinds at once, so a filter can't help there. That's
  for hybrid search (2e) and splitting postings into requirements (Phase 3).
- Speed: ~30 ms per question either way. At 957 cards most of that is the HTTP round trip, not the search.

## 5. Check questions (answer in chat)

1. What three things make up a Qdrant point, and why do we put the license and URL in the payload?
2. Why one collection per embedding model? What would go wrong if bge-m3 and nomic vectors shared one?
3. Why is filtering *inside* the search better than taking the top 10 and then dropping non-occupations?
4. The oracle run scored higher. Why is it still a fair number to use when planning the MCP tools?
