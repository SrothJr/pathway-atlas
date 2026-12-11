"""BM25 sparse vectors, computed by us (no model). Qdrant adds the IDF part (Modifier.IDF) at query time.

A sparse vector is {token_id: weight} for only the words present, instead of 1024 numbers.
- Document side: BM25 term weight  tf*(k1+1) / (tf + k1*(1 - b + b*doc_len/avg_len))
  (repeats help with diminishing returns; long cards are discounted).
- Query side: weight 1 per distinct word. Qdrant multiplies by IDF (rare words count more) and sums.
"""

import re
import zlib
from collections import Counter

from qdrant_client import models

K1, B = 1.2, 0.75

# Keeps tech tokens intact: "c++", "c#", "pl/sql" -> "pl", "sql"; "node.js" -> "node", "js".
TOKEN_RE = re.compile(r"[a-z0-9]+[+#]*")
STOPWORDS = frozenset(
    ["a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "for", "from", "has", "have", "how", "i", "in", "is", "it", "its", "of", "on", "or", "our", "the", "this", "to", "we", "what", "which", "who", "with", "you", "your", "must", "will", "should", "may", "also"]
)


def tokenize(text: str) -> list[str]:
    return [t for t in TOKEN_RE.findall(text.lower()) if t not in STOPWORDS]


def token_id(token: str) -> int:
    """Stable id per word (crc32), the same in every run. Python's hash() changes between runs, so we don't use it."""
    return zlib.crc32(token.encode())


def doc_vectors(texts: list[str]) -> list[models.SparseVector]:
    toks = [tokenize(t) for t in texts]
    avg_len = sum(map(len, toks)) / len(toks)
    out = []
    for words in toks:
        tf = Counter(words)
        norm = K1 * (1 - B + B * len(words) / avg_len)
        weights = {token_id(w): n * (K1 + 1) / (n + norm) for w, n in tf.items()}
        out.append(models.SparseVector(indices=list(weights), values=list(weights.values())))
    return out


def query_vector(text: str) -> models.SparseVector:
    ids = sorted({token_id(w) for w in tokenize(text)})
    return models.SparseVector(indices=ids, values=[1.0] * len(ids))
