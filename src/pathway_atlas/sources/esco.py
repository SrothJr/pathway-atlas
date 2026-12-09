"""Fetch the ICT slice of ESCO from the official ESCO API (no key needed).

License: ESCO may be "downloaded, used, reproduced and reused for any purpose" (Decision 2011/833/EU).
Required attribution: "This service uses the ESCO classification of the European Commission."

What we fetch (one JSON file per record, gitignored):
1. data/raw/esco/occupations/: every ESCO occupation under ISCO-08 groups 25 and 35.
2. data/raw/esco/skills/: every skill linked (essential or optional) from occupations in KEEP_ISCO groups.
   Group 352 (telecom and *broadcasting* technicians: sound/camera/video operators) is not ICT careers,
   so its skills are not fetched and ingest skips its occupations.
Files already on disk are skipped, so an interrupted run can simply be restarted.
"""

import hashlib
import json
import time
from pathlib import Path

import httpx

API = "https://ec.europa.eu/esco/api"
ISCO_ROOTS = ["C25", "C35"]  # ICT professionals, ICT technicians
KEEP_ISCO = ("251", "252", "351")  # software/apps, database/network, ICT operations & user support
USER_AGENT = "pathway-atlas/0.1 (non-commercial research)"
PAUSE_SECONDS = 0.3  # be polite to a free public API


def _get(client: httpx.Client, kind: str, uri: str) -> dict:
    r = client.get(f"{API}/resource/{kind}", params={"uri": uri, "language": "en"})
    r.raise_for_status()
    time.sleep(PAUSE_SECONDS)
    return r.json()


def _cached(client: httpx.Client, kind: str, uri: str, out_dir: Path) -> dict:
    """Return the record from disk if we have it, otherwise fetch and save it."""
    path = out_dir / (uri.rsplit("/", 1)[1] + ".json")
    if path.exists():
        return json.loads(path.read_text())
    data = _get(client, kind, uri)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    return data


def _occupation_uris(client: httpx.Client, isco_code: str) -> list[str]:
    """Walk down the ISCO tree from one group and collect the ESCO occupations below it."""
    found: list[str] = []
    todo = [f"http://data.europa.eu/esco/isco/{isco_code}"]
    while todo:
        links = _get(client, "concept", todo.pop())["_links"]
        todo += [c["uri"] for c in links.get("narrowerConcept", [])]
        found += [o["uri"] for o in links.get("narrowerOccupation", [])]
    return found


def is_kept(occupation: dict) -> bool:
    return occupation.get("code", "").startswith(KEEP_ISCO)


def linked_skill_uris(occupation: dict) -> list[str]:
    links = occupation["_links"]
    return [s["uri"] for s in links.get("hasEssentialSkill", []) + links.get("hasOptionalSkill", [])]


def fetch(raw_dir: Path) -> dict:
    root = raw_dir / "esco"
    occ_dir, skill_dir = root / "occupations", root / "skills"
    occ_dir.mkdir(parents=True, exist_ok=True)
    skill_dir.mkdir(parents=True, exist_ok=True)

    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=30) as client:
        print("Occupations:")
        occupations: dict[str, dict] = {}
        todo = [u for code in ISCO_ROOTS for u in _occupation_uris(client, code)]
        while todo:
            uri = todo.pop()
            if uri in occupations:
                continue
            data = occupations[uri] = _cached(client, "occupation", uri, occ_dir)
            todo += [o["uri"] for o in data["_links"].get("narrowerOccupation", [])]
            print(f"  {data.get('code', '?'):10} {data.get('title')}")

        skill_uris = sorted({u for o in occupations.values() if is_kept(o) for u in linked_skill_uris(o)})
        print(f"Skills linked from ISCO {', '.join(KEEP_ISCO)}: {len(skill_uris)}")
        for i, uri in enumerate(skill_uris, 1):
            _cached(client, "skill", uri, skill_dir)
            if i % 50 == 0 or i == len(skill_uris):
                print(f"  {i}/{len(skill_uris)}")

    # One checksum for the whole snapshot: sha256 over sorted relative paths and their contents.
    h = hashlib.sha256()
    files = sorted(root.rglob("*.json"))
    for f in files:
        h.update(str(f.relative_to(root)).encode())
        h.update(f.read_bytes())
    return {
        "url": API,
        "occupations": len(list(occ_dir.glob("*.json"))),
        "skills": len(list(skill_dir.glob("*.json"))),
        "sha256": h.hexdigest(),
        "path": str(root),
    }
