"""Where the local services are. One place, overridable by environment variables (Lesson 22).

OLLAMA_HOST  same variable Ollama itself uses. Accepts the forms Ollama accepts: "http://host:port", "host:port",
             "host", ":port". "0.0.0.0" (a common server-side setting: listen on all interfaces) means "this
             machine" for a client. Default http://localhost:11434.
QDRANT_URL   default http://localhost:6333.
Read at call time (not import time), so a test or a shell can change them per run.
"""

import os
from urllib.parse import urlsplit

DEFAULT_OLLAMA = "http://localhost:11434"
DEFAULT_QDRANT = "http://localhost:6333"


def ollama_url(path: str = "") -> str:
    """Base url of Ollama (no trailing slash) + path, e.g. ollama_url("/api/chat")."""
    raw = (os.environ.get("OLLAMA_HOST") or "").strip()
    if not raw:
        return DEFAULT_OLLAMA + path
    if "://" not in raw:
        raw = "http://" + raw
    u = urlsplit(raw)
    host = u.hostname or "localhost"
    if host in ("0.0.0.0", "::"):
        host = "localhost"
    if ":" in host:  # IPv6 literal
        host = f"[{host}]"
    port = u.port or (443 if u.scheme == "https" else 11434)
    return f"{u.scheme}://{host}:{port}{u.path.rstrip('/')}{path}"


def qdrant_url() -> str:
    return (os.environ.get("QDRANT_URL") or "").strip().rstrip("/") or DEFAULT_QDRANT
