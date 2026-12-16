"""The one rights hold list htext applies (``data/rights_hold/rights_hold_v12.json``).

HeOCR's evaluation keeps the authoritative list. htext copies the current version by id only, and applies that
version alone: an older version is never unioned in (Shay 2026-12-16 over-caution release, ``overcaution-1216.json``).
Official builds also run the training gate, which reads the same current version.
"""

from __future__ import annotations

import json
from pathlib import Path

SCHEMA = "htext_rights_hold.v1"
DEFAULT_PATH = Path(__file__).resolve().parents[2] / "data" / "rights_hold" / "rights_hold_v12.json"


def load(path: Path = DEFAULT_PATH) -> dict:
    document = json.loads(Path(path).read_text(encoding="utf-8"))
    if document.get("schema") != SCHEMA or not document.get("version") or not document.get("source"):
        raise ValueError(f"{path}: not an {SCHEMA} file with a version and a source")
    ids = document.get("pby_work_ids")
    if not isinstance(ids, list) or any(type(value) is not int for value in ids) or len(set(ids)) != len(ids):
        raise ValueError(f"{path}: pby_work_ids must be unique integers")
    return document


def held_pby_works(path: Path = DEFAULT_PATH) -> frozenset[int]:
    return frozenset(load(path)["pby_work_ids"])


def version(path: Path = DEFAULT_PATH) -> str:
    return load(path)["version"]
