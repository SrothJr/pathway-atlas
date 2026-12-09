# Data provenance: where every fact comes from

**Provenance** = the record of where a piece of data came from: publisher, URL, license, version, date fetched,
and a checksum. In a RAG system every answer cites a chunk, and every chunk must trace back to one entry in
`data/sources.yaml`. If we can't say where a fact came from, we can't cite it, and we can't remove it if a license
changes.

## Terms
- **Raw data**: files exactly as the publisher gave them. Lives in `data/raw/` (gitignored, never committed).
- **Checksum (sha256)**: a fingerprint of a file. Same bytes = same fingerprint. Lets anyone check that they got the
  same version we used: `sha256sum data/raw/onet/db_31_0_text.zip`.
- **Snapshot checksum**: for an API we get many small files, so we fingerprint all of them together
  (sorted names + contents). If ESCO changes one occupation, the fingerprint changes.
- **Bulk download vs API**: a bulk file is the whole dataset in one go (O*NET zip, 13 MB). An API answers small
  questions one at a time (ESCO: "give me occupation X"). We used the API for ESCO to fetch only the ICT slice.
- **Attribution**: the credit line a license requires. CC BY 4.0 (O*NET) and ESCO's decision both require one;
  the exact text is stored in `sources.yaml` so the app can show it.

## Our two structured sources (Phase 2)
| | ESCO | O*NET |
|---|---|---|
| Who | European Commission | US Department of Labor |
| Shape | occupation -> description, alternative names, essential/optional skills | ~47 tables keyed by SOC code: tasks, skills, knowledge, tools ("Hot Technology"), education |
| Our slice | 87 occupations under ISCO 25 + 35 | 28 occupations with SOC 15-12xx |
| Bias | European framing | US framing |

Neither is Bangladesh-specific. BD context comes later (NSDA local_only, own-words notes).

## How to refetch
```bash
uv run pathway-atlas fetch onet   # downloads once; delete data/raw/onet/ to force a fresh download
uv run pathway-atlas fetch esco   # skips files already on disk; delete data/raw/esco/ to refetch
```
Then compare the printed sha256 with `data/sources.yaml`. A different value means the publisher changed the data.

## Tables are not prose
Embeddings are trained on sentences. A table row like `15-1252.00 | Python | Hot=Y` embeds poorly. Lesson 2
(chunking + metadata) turns rows into short text "cards" (one occupation, its description and its skills) and keeps
the structured fields (codes, source id, license) as metadata next to each card.
