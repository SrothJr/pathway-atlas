"""Fetch the ICT slice of ESCO from the official ESCO API (no key needed).

License: ESCO may be "downloaded, used, reproduced and reused for any purpose" (Decision 2011/833/EU).
Required attribution: "This service uses the ESCO classification of the European Commission."

What we fetch: every ESCO occupation under ISCO-08 group 25 (ICT professionals) and 35 (ICT technicians),
one JSON file per occupation in data/raw/esco/occupations/ (gitignored). Files already on disk are skipped,
so an interrupted run can simply be restarted.
"""

import hashlib
import json
import time
from pathlib import Path

import httpx

API = "https://ec.europa.eu/esco/api"
ISCO_ROOTS = ["C25", "C35"]  # ICT professionals, ICT technicians
USER_AGENT = "pathway-atlas/0.1 (non-commercial research)"
PAUSE_SECONDS = 0.3  # be polite to a free public API


def _get(client: httpx.Client, kind: str, uri: str) -> dict:
    r = client.get(f"{API}/resource/{kind}", params={"uri": uri, "language": "en"})
    r.raise_for_status()
    time.sleep(PAUSE_SECONDS)
    return r.json()


def _occupation_uris(client: httpx.Client, isco_code: str) -> list[str]:
    """Walk down the ISCO tree from one group and collect the ESCO occupations below it."""
    found: list[str] = []
    todo = [f"http://data.europa.eu/esco/isco/{isco_code}"]
    while todo:
        links = _get(client, "concept", todo.pop())["_links"]
        todo += [c["uri"] for c in links.get("narrowerConcept", [])]
        found += [o["uri"] for o in links.get("narrowerOccupation", [])]
    return found


def fetch(raw_dir: Path) -> dict:
    out_dir = raw_dir / "esco" / "occupations"
    out_dir.mkdir(parents=True, exist_ok=True)

    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=30) as client:
        todo = [u for code in ISCO_ROOTS for u in _occupation_uris(client, code)]
        seen: set[str] = set()
        while todo:
            uri = todo.pop()
            if uri in seen:
                continue
            seen.add(uri)
            path = out_dir / (uri.rsplit("/", 1)[1] + ".json")
            if path.exists():
                data = json.loads(path.read_text())
            else:
                data = _get(client, "occupation", uri)
                path.write_text(json.dumps(data, ensure_ascii=False, indent=1))
            todo += [o["uri"] for o in data["_links"].get("narrowerOccupation", [])]
            print(f"  {data.get('code', '?'):10} {data.get('title')}")

    # One checksum for the whole snapshot: sha256 over the sorted file names and their contents.
    h = hashlib.sha256()
    files = sorted(out_dir.glob("*.json"))
    for f in files:
        h.update(f.name.encode())
        h.update(f.read_bytes())
    return {"url": API, "occupations": len(files), "sha256": h.hexdigest(), "path": str(out_dir)}
