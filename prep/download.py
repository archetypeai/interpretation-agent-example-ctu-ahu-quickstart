#!/usr/bin/env python3
"""Stage 0: download. The CTU air-handling-unit fault dataset from Mendeley Data (29 MB, CC BY 4.0).

    python prep/download.py

Lists the dataset's files through Mendeley Data's public API and downloads each into data/raw/, checking its size
against the listing. Files already there with the right size are kept.
"""
from __future__ import annotations

import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common import DATASET_ID, DATASET_VERSION, RAW, rel  # noqa: E402

LISTING = (f"https://data.mendeley.com/public-api/datasets/{DATASET_ID}/files"
           f"?folder_id=root&version={DATASET_VERSION}")
# Mendeley refuses Python's default user agent; any ordinary one works.
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; dataset-download)"}


def get(url: str, timeout: int):
    return urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=timeout)


def main() -> int:
    with get(LISTING, 60) as r:
        files = json.load(r)
    RAW.mkdir(parents=True, exist_ok=True)
    for f in files:
        name, size = f["filename"], int(f["size"])
        path = RAW / name
        if path.exists() and path.stat().st_size == size:
            print(f"  {name:<40} {size:>10,} bytes, already here")
            continue
        with get(f["content_details"]["download_url"], 300) as r:
            path.write_bytes(r.read())
        if path.stat().st_size != size:
            raise SystemExit(f"{name}: {path.stat().st_size} bytes, expected {size}")
        print(f"  {name:<40} {size:>10,} bytes")
    print(f"{len(files)} files in {rel(RAW)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
