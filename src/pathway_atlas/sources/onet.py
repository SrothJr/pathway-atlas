"""Download the O*NET database (text format) from the official site.

License: CC BY 4.0 (https://www.onetcenter.org/license_db.html). The files go to data/raw/onet/ (gitignored);
only the URL, version and sha256 are recorded in data/sources.yaml.
"""

import hashlib
import zipfile
from pathlib import Path

import httpx

VERSION = "31.0"
URL = "https://www.onetcenter.org/dl_files/database/db_31_0_text.zip"
USER_AGENT = "pathway-atlas/0.1 (non-commercial research)"


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def fetch(raw_dir: Path) -> dict:
    out_dir = raw_dir / "onet"
    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / URL.rsplit("/", 1)[1]

    if not zip_path.exists():  # download once; delete the file to re-download
        with httpx.stream("GET", URL, headers={"User-Agent": USER_AGENT}, timeout=60, follow_redirects=True) as r:
            r.raise_for_status()
            with zip_path.open("wb") as f:
                for chunk in r.iter_bytes():
                    f.write(chunk)

    extract_dir = out_dir / zip_path.stem
    if not extract_dir.exists():
        with zipfile.ZipFile(zip_path) as z:
            for member in z.namelist():  # refuse paths that would escape the target folder
                if member.startswith("/") or ".." in Path(member).parts:
                    raise ValueError(f"unsafe path in zip: {member}")
            z.extractall(out_dir)

    return {"version": VERSION, "url": URL, "sha256": sha256_of(zip_path), "path": str(zip_path)}
