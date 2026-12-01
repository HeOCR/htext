"""When was the scanned copy printed? Answered only from evidence read off the printed volume.

A catalogue or archive record's date is not that evidence: for a serial it is often the year the series began, and a
later reprint keeps it. A pair's ``year`` field and any other record date are therefore ignored here. To count as
printed before the United States cutoff a pair needs::

    "printing": {"year": 1923, "evidence": "title_page"}

``year`` is the latest year the evidence allows (a Hebrew year that spans 1922/23 is 1923). A pair without it is
``unverified``, which no card may describe as printed before the cutoff.
"""
from __future__ import annotations

import datetime
from typing import Any

EVIDENCE = ("title_page", "copyright_page", "colophon", "dated_issue_leaf")
BEFORE = "printed_before_us_cutoff"
AFTER = "printed_on_or_after_us_cutoff"
UNVERIFIED = "unverified"


class PrintingDateError(ValueError):
    pass


def us_cutoff(as_of: int) -> int:
    """First publication year that is not yet out of the 95-year United States term in ``as_of``."""
    return as_of - 95


def status(pair: dict[str, Any], *, as_of: int | None = None) -> str:
    printing = pair.get("printing")
    if printing is None:
        return UNVERIFIED
    year, evidence = printing.get("year"), printing.get("evidence")
    if evidence not in EVIDENCE:
        raise PrintingDateError(
            f"{pair.get('id')}: printing evidence {evidence!r} is not read from the printed volume; use one of {EVIDENCE}"
        )
    if type(year) is not int or not 1400 <= year <= 2100:
        raise PrintingDateError(f"{pair.get('id')}: printing year must be a whole year, got {year!r}")
    return BEFORE if year < us_cutoff(as_of or datetime.date.today().year) else AFTER
