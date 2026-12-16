"""Line pairs apply the same author-death rule as htext's Ben-Yehuda text builds."""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import pytest

from htext.linepairs import pby_rights

DUMP = "https://raw.githubusercontent.com/projectbenyehuda/public_domain_dump/abc/txt/p1/m{}.txt"


def _person(name, death_year):
    return {"name": name, "death_year": death_year}


@pytest.fixture
def index_path(tmp_path):
    rows = [
        {"pby_work_id": 1, "authors": [_person("A", 1930)], "translators": []},
        {"pby_work_id": 2, "authors": [_person("B", 1973)], "translators": []},
        {"pby_work_id": 3, "authors": [_person("C", 1920)], "translators": [_person("D", 1960)]},
        {"pby_work_id": 4, "authors": [_person("E", None)], "translators": []},
        {"pby_work_id": 5, "authors": [], "translators": []},
        {"pby_work_id": 6, "authors": [_person("F", 1955)], "translators": []},
        # Rows as the committed index writes them: every work is in PBY's public_domain_dump.
        {"pby_work_id": 7, "authors": [_person("אלמוני/ת", None)], "translators": [], "pby_public_domain": True},
        {"pby_work_id": 8, "authors": [_person("G", None)], "translators": [], "pby_public_domain": True,
         "source_edition_year": 1899},
        {"pby_work_id": 9, "authors": [_person("H", None)], "translators": [], "pby_public_domain": True,
         "source_edition_year": 1959},
        {"pby_work_id": 10, "authors": [_person("I", 1900)], "translators": [_person("J", None)], "pby_public_domain": True},
        {"pby_work_id": 11, "authors": [_person("אלמוני/ת", None)], "translators": [_person("K", 1962)], "pby_public_domain": True},
        # Lead ruling 2026-12-16: a later edition's year alone no longer keeps a checked work out.
        {"pby_work_id": 12, "authors": [_person("אלמוני/ת", None)], "translators": [_person("M", 1943)],
         "pby_public_domain": True, "source_edition_year": 1968, "later_edition_released": True},
        {"pby_work_id": 60226, "authors": [_person("L", 1900)], "translators": [], "pby_public_domain": True},
    ]
    path = tmp_path / "index.jsonl.gz"
    with gzip.open(path, "wt", encoding="utf-8") as handle:
        handle.writelines(json.dumps(row) + "\n" for row in rows)
    return path


def _pair(work, **transcription):
    return {"id": f"scan:pby:{work}", "transcription": {"id": f"pby:{work}", "url": DUMP.format(work), **transcription}}


@pytest.mark.parametrize("work", [1, 6, 7, 8, 10, 12])
def test_a_work_whose_creators_are_all_out_of_term_passes(index_path, work):
    pby_rights.check([_pair(work)], index_path=index_path, as_of=2026)


@pytest.mark.parametrize(
    "work, reason",
    [
        (2, "creator_in_term"),
        (3, "creator_in_term"),
        (4, "creator_death_year_unknown"),
        (5, "anonymous_unresolved"),
        (9, "death_year_unknown_published_after:1955"),
        (11, "creator_in_term"),
        (60226, "rights_hold"),
        (99, "work_not_in_rights_index"),
    ],
)
def test_failing_unknown_and_missing_works_stop_the_build(index_path, work, reason):
    with pytest.raises(pby_rights.PbyRightsError, match=reason):
        pby_rights.check([_pair(1), _pair(work)], index_path=index_path, as_of=2026)


def test_a_conflicting_or_missing_work_id_stops_the_build(index_path):
    for pair in (_pair(1, url=DUMP.format(2)), _pair(1, id="pby:", url="https://example.org/x.txt", source="Project Ben-Yehuda")):
        with pytest.raises(pby_rights.PbyRightsError, match="work_id_missing_or_conflicting"):
            pby_rights.check([pair], index_path=index_path, as_of=2026)


def test_a_dump_address_alone_is_screened(index_path):
    pair = {"id": "x", "transcription": {"url": DUMP.format(2)}}
    with pytest.raises(pby_rights.PbyRightsError, match="creator_in_term"):
        pby_rights.check([pair], index_path=index_path, as_of=2026)


def test_a_missing_index_stops_only_builds_that_use_ben_yehuda(tmp_path):
    pby_rights.check([{"id": "s", "transcription": {"id": "sefaria:x", "url": "https://example.org"}}], index_path=tmp_path / "none.gz")
    with pytest.raises(pby_rights.PbyRightsError, match="index is missing"):
        pby_rights.check([_pair(1)], index_path=tmp_path / "none.gz")


def test_the_committed_index_is_present_and_has_failing_and_passing_works():
    index = pby_rights.load_index()
    verdicts = {bool(row["pd_israel"]) for row in index.values()}
    assert verdicts == {True, False}


@pytest.mark.parametrize("module", ["editions.py", "release_editions.py"])
def test_the_builder_and_the_packager_call_the_screen(module):
    source = (Path(pby_rights.__file__).parent / module).read_text(encoding="utf-8")
    assert "pby_rights.check(" in source
