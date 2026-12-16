"""Author-death screen for Ben-Yehuda transcriptions used as line-pair labels.

The Ben-Yehuda public-domain dump is not enough by itself: htext's own text builds also require every author and
translator to be out of term (:func:`htext.pby.rights.israel_status`). Line pairs apply the same rule, from the same
committed rights index. A build or package stops when a work fails it, is missing from the index, or cannot be
identified.
"""

from __future__ import annotations

import datetime
import gzip
import json
import re
from pathlib import Path
from typing import Any, Iterable

from htext import rights_hold
from htext.pby.rights import israel_status

#: The latest committed rights index. A newer index version replaces this path.
DEFAULT_INDEX = Path(__file__).resolve().parents[3] / "data" / "pby" / "v3" / "pby_rights_index.v1.jsonl.gz"
_DUMP_PATH = re.compile(r"public_domain_dump/.*/m(\d+)\.txt$")
_ID = re.compile(r"^pby:(\d+)$")


class PbyRightsError(SystemExit):
    """The build or package must stop."""


def is_pby(transcription: dict[str, Any]) -> bool:
    return (
        str(transcription.get("id", "")).startswith("pby:")
        or "public_domain_dump" in str(transcription.get("url", ""))
        or "ben-yehuda" in str(transcription.get("source", "")).lower()
    )


def work_ids(transcription: dict[str, Any]) -> set[int]:
    """The work ids named by the transcription's id and address."""
    found = set()
    for pattern, value in ((_ID, transcription.get("id")), (_DUMP_PATH, transcription.get("url"))):
        match = pattern.search(str(value or ""))
        if match:
            found.add(int(match.group(1)))
    return found


def load_index(path: Path = DEFAULT_INDEX) -> dict[int, dict[str, Any]]:
    if not Path(path).is_file():
        raise PbyRightsError(f"pby rights: the rights index is missing ({Path(path).name}); build stopped")
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        return {int(row["pby_work_id"]): row for row in map(json.loads, handle)}


def failures(
    pairs: Iterable[dict[str, Any]], index: dict[int, dict[str, Any]], *, as_of: int,
    held: frozenset[int] | None = None,
) -> list[tuple[str, str]]:
    """``(pair id, reason)`` for every Ben-Yehuda pair that may not be used."""
    held = rights_hold.held_pby_works() if held is None else held
    out = []
    for pair in pairs:
        transcription = pair.get("transcription") or {}
        if not is_pby(transcription):
            continue
        ids = work_ids(transcription)
        if len(ids) != 1:
            out.append((pair["id"], "work_id_missing_or_conflicting"))
            continue
        work_id = ids.pop()
        if work_id in held:
            out.append((pair["id"], "rights_hold"))
            continue
        record = index.get(work_id)
        if record is None:
            out.append((pair["id"], "work_not_in_rights_index"))
            continue
        creators = [*record["authors"], *record["translators"]]
        year = record.get("first_publication_year")
        allowed, basis = israel_status(
            creators,
            [row["name"] for row in creators],
            as_of=as_of,
            publication_year=year if year is not None else record.get("source_edition_year"),
            pby_public_domain=record.get("pby_public_domain") is True,
            later_edition_released=year is None and record.get("later_edition_released") is True,
        )
        if not allowed:
            out.append((pair["id"], basis))
    return out


def check(pairs: Iterable[dict[str, Any]], *, index_path: Path = DEFAULT_INDEX, as_of: int | None = None) -> None:
    """Stop unless every Ben-Yehuda pair passes. Manifests with no Ben-Yehuda pair need no index."""
    pairs = [pair for pair in pairs if is_pby(pair.get("transcription") or {})]
    if not pairs:
        return
    bad = failures(pairs, load_index(index_path), as_of=as_of or datetime.date.today().year)
    if bad:
        lines = "\n".join(f"  {pair_id}: {reason}" for pair_id, reason in bad)
        raise PbyRightsError(f"pby rights: {len(bad)} pair(s) may not be used; remove them from the manifest:\n{lines}")
