"""Owner rulings on single PBY works (``data/pby/rights_rulings/``).

``later_edition_release_v1.json`` lists works that htext kept out only because the edition PBY transcribed is dated
after 1955. heocr-lead ruled on 2026-12-16 (Shay): a later edition's editorial or pointing layer creates no rights htext
honours, so such a work is released when every author and translator died before 1956 and no later contributor added
text (translation, prose or notes) that ends up in the lines. Each listed work carries the evidence it was checked on.
The death-year rule still comes first: a creator in term keeps the work out whatever this list says.
"""

from __future__ import annotations

import json
from pathlib import Path

SCHEMA = "htext_pby_later_edition_release.v1"
DEFAULT_PATH = Path(__file__).resolve().parents[3] / "data" / "pby" / "rights_rulings" / "later_edition_release_v1.json"


def load(path: Path = DEFAULT_PATH) -> dict:
    document = json.loads(Path(path).read_text(encoding="utf-8"))
    if document.get("schema") != SCHEMA or not document.get("ruling"):
        raise ValueError(f"{path}: not an {SCHEMA} file with a ruling")
    works = document.get("released")
    if not isinstance(works, list) or not works:
        raise ValueError(f"{path}: released must be a non-empty list")
    ids = [row.get("pby_work_id") for row in works]
    if any(type(value) is not int for value in ids) or len(set(ids)) != len(ids):
        raise ValueError(f"{path}: released pby_work_id values must be unique integers")
    if any(not row.get("evidence") for row in works):
        raise ValueError(f"{path}: every released work needs its evidence")
    return document


def later_edition_works(path: Path = DEFAULT_PATH) -> frozenset[int]:
    return frozenset(row["pby_work_id"] for row in load(path)["released"])
