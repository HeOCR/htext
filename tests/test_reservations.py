"""Whole-unit eval reservations."""

from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path

import pytest

from htext.pby.build import build
from htext.reservations import EVAL_SCHEMA, SCHEMA, Reservations
from tests.test_build import _config


def _write(path: Path, works, **overrides) -> Path:
    document = {"schema": SCHEMA, "set": "TEST-v1", "registry": "example/registry#1", "works": works}
    document.update(overrides)
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def _eval_file(path: Path, sets, schema: str = EVAL_SCHEMA) -> Path:
    path.write_text(json.dumps({"schema": schema, "owner": "eval", "as_of": "2026-11-18", "reservations": sets,
                               "supersedes": {"file": "v1.json", "sha256": "0"}}), encoding="utf-8")
    return path


# Shaped like eval's reservations/eval_reservations_v1.json, with made-up ids.
EVAL_SETS = [
    {"set": "print_scan", "registration": "r", "fixture": "f.json", "pby_work_ids": [2, 77],
     "reshumot_booklets": {"kovetz_hatakanot": [100, 101], "yalkut_hapirsumim": [5]}},
    {"set": "midcentury", "splits": [{"file": "s.json", "sha256": "0"}], "unit_ids": ["plenary:K10_125", "reshumot_scanned:sefer_hachukim_9"]},
    {"set": "pmod", "unit_ids": ["knesset_protocol:398637", "plenary:K10_125"]},
    {"set": "dbench", "source_pages": 750, "note": "n", "reshumot_born_digital_booklets": ["kovetz_hatakanot_100", "sefer_hachukim_7"]},
    {"set": "phist", "labels": {"file": "l.json", "sha256": "0"},
     "item_ids": ["wikisource_he_proofread:ws_index_1725257__p0003", "wikisource_he_proofread:ws_index_1725257__p0011"]},
    {"set": "handwriting", "registration": "r", "note": "n", "hash_source_ids": ["hash_a", "hash_b"]},
    {"set": "line_verify", "pby_work_ids": [3, 4], "pby_work_ids_basis": "alignment", "item_ids": ["benyehuda_nli_aligned:nli_990018546440205171__c0014#L017", "wikisource_he_proofread:ws_index_42__p0002#L005"]},
]


def test_load_and_lookup(tmp_path):
    path = _write(tmp_path / "r.json", [{"source": "pby", "work_id": 2}, {"source": "pby", "work_id": "8"}, {"source": "other", "work_id": "x"}])
    reservations = Reservations.load([path])
    assert reservations.reserved("pby", 2) and reservations.reserved("pby", "8")
    assert not reservations.reserved("pby", 1) and not reservations.reserved("other", 2)
    (row,) = reservations.card()
    assert row == {"schema": SCHEMA, "set": "TEST-v1", "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "units": {"other": 1, "pby": 2}}


def test_eval_schema_is_read_and_items_are_cut_to_units(tmp_path):
    reservations = Reservations.load([_eval_file(tmp_path / "eval.json", EVAL_SETS)])
    # v2 adds the PBY works behind line_verify's aligned records, and HASH units.
    assert reservations.units["pby"] == {"2", "77", "3", "4"}
    assert reservations.units["hash"] == {"hash_a", "hash_b"}
    # Scanned and born-digital Reshumot are the same booklets.
    assert reservations.units["reshumot"] == {"kovetz_hatakanot_100", "kovetz_hatakanot_101", "yalkut_hapirsumim_5", "sefer_hachukim_7", "sefer_hachukim_9"}
    assert "reshumot_scanned" not in reservations.units
    assert reservations.reserved("plenary", "K10_125") and reservations.reserved("knesset_protocol", "398637")
    # A Wikisource page reserves its whole Index; an aligned line reserves its whole record.
    assert reservations.units["wikisource"] == {"ws_index_1725257", "ws_index_42"}
    assert "wikisource_he_proofread" not in reservations.units
    assert reservations.units["benyehuda_nli_aligned"] == {"nli_990018546440205171"}
    assert [row["set"] for row in reservations.card()] == [row["set"] for row in EVAL_SETS]
    assert reservations.card()[0]["units"] == {"pby": 2, "reshumot": 3}


# Shaped like eval's v3 P-hist hold-out set, with made-up ids.
PHIST_SET = {
    "set": "P-hist eval hold-out",
    "registration": {"file": "candidates.json", "sha256": "0"},
    "rule": "Each book is held out whole, with every other edition.",
    "books": ["ws_index_900", "someiabook00test"],
    "wikisource_indexes": ["ws_index_900", "ws_index_901"],
    "ia_identifiers": ["someiabook00test", "rashibook00test"],
    "strata": {"rashi_stratum": ["rashibook00test"]},
    "pby_work_ids": [5, 6],
    "sefaria_works": ["Made Up Responsa"],
}


def test_eval_schema_v3_reads_the_phist_holdout(tmp_path):
    path = _eval_file(tmp_path / "v3.json", [*EVAL_SETS, PHIST_SET], schema="heocr_eval_reservations.v3")
    reservations = Reservations.load([path])
    assert reservations.units["wikisource"] == {"ws_index_1725257", "ws_index_42", "ws_index_900", "ws_index_901"}
    assert reservations.units["ia"] == {"someiabook00test", "rashibook00test"}
    assert reservations.units["sefaria"] == {"Made Up Responsa"}
    assert reservations.reserved("pby", 5) and reservations.reserved("pby", "6") and reservations.reserved("pby", 77)
    assert reservations.card()[-1] == {
        "schema": "heocr_eval_reservations.v3",
        "set": "P-hist eval hold-out",
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "units": {"ia": 2, "pby": 2, "sefaria": 1, "wikisource": 2},
    }


# Shaped like eval's v4 top-up set, with made-up ids.
TOPUP_SET = {
    "set": "P-hist top-up",
    "registration": {"source": "candidates.json"},
    "rule": "Each book is held out whole.",
    "books": ["topupbook00test", "reservebook00test"],
    "reserves": ["reservebook00test"],
    "conditional": {"condbook00test": "scored only if the editor is not living"},
    "ia_identifiers": ["topupbook00test", "reservebook00test", "condbook00test"],
    "pby_work_ids": [8],
    "pby_work_ids_basis": "same texts",
}


def test_eval_schema_v4_reads_the_topup(tmp_path):
    path = _eval_file(tmp_path / "v4.json", [*EVAL_SETS, PHIST_SET, TOPUP_SET], schema="heocr_eval_reservations.v4")
    reservations = Reservations.load([path])
    assert reservations.units["ia"] >= {"topupbook00test", "reservebook00test", "condbook00test"}
    assert reservations.reserved("pby", 8) and reservations.reserved("pby", 5)
    assert reservations.card()[-1]["units"] == {"ia": 3, "pby": 1}


def test_ia_aliases_reserve_the_other_copies(tmp_path):
    aliased = {**TOPUP_SET, "set": "aliased", "ia_aliases": {"othercopy00test": "another printing of topupbook00test"}}
    reservations = Reservations.load([_eval_file(tmp_path / "v18.json", [*EVAL_SETS, aliased])])
    assert reservations.units["ia"] >= {"topupbook00test", "othercopy00test"}


def test_wiki_works_reserve_their_pages(tmp_path):
    wiki = {"set": "wiki", "wiki_works": [{"wiki": "hewikibooks", "work": "Made Up Book", "page_ids": [7, 9]}],
            "wiki_text_projection": {"kind": "hashed windows", "count": 2}}
    reservations = Reservations.load([_eval_file(tmp_path / "v18.json", [*EVAL_SETS, wiki])])
    assert reservations.units["wiki"] == {"hewikibooks:7", "hewikibooks:9"}


@pytest.mark.parametrize("work", [{"wiki": "hewikibooks"}, {"page_ids": [1]}, "hewikibooks:1"])
def test_wiki_works_fail_closed(tmp_path, work):
    with pytest.raises(ValueError):
        Reservations.load([_eval_file(tmp_path / "eval.json", [{"set": "x", "wiki_works": [work]}])])


def test_ia_aliases_must_be_a_mapping(tmp_path):
    with pytest.raises(ValueError):
        Reservations.load([_eval_file(tmp_path / "eval.json", [{"set": "x", "ia_aliases": ["othercopy00test"]}])])


@pytest.mark.parametrize(
    "sets",
    [
        [],
        [{"set": "x", "wikisource_indexes": ["900"]}],  # not an Index id
        [{"set": "x", "books": ["wikisource:ws_index_900"]}],  # books are bare ids
        [{"set": "x", "new_kind_of_ids": [1]}],  # unknown field: fail closed
        [{"pby_work_ids": [1]}],  # no set name
        [{"set": "x", "note": "only metadata"}],  # reserves nothing
        [{"set": "x", "unit_ids": ["no-prefix"]}],
        [{"set": "x", "tanakh_ranges": ["Neh.3.1-Ezra.3.2"]}],  # a range crosses books
        [{"set": "x", "tanakh_ranges": ["Neh.3.9-Neh.3.2"]}],  # a range runs backwards
        [{"set": "x", "tanakh_ranges": ["Neh 3:1-15"]}],  # not OSIS refs
        [{"set": "x", "maps": {"ws_index_1": "a book, not a PBY work"}}],
    ],
)
def test_eval_schema_fails_closed(tmp_path, sets):
    with pytest.raises(ValueError):
        Reservations.load([_eval_file(tmp_path / "eval.json", sets)])


@pytest.mark.parametrize(
    "overrides, works",
    [
        ({"schema": "something_else"}, [{"source": "pby", "work_id": 1}]),
        ({"set": ""}, [{"source": "pby", "work_id": 1}]),
        ({}, []),
        ({}, [{"source": "pby"}]),
        ({}, [{"work_id": 1}]),
    ],
)
def test_malformed_files_are_refused(tmp_path, overrides, works):
    with pytest.raises(ValueError):
        Reservations.load([_write(tmp_path / "r.json", works, **overrides)])


def test_a_reserved_work_is_kept_with_a_generic_tag(mini_dump, mini_creators, mini_leakage, tmp_path):
    reserved = _eval_file(tmp_path / "eval.json", [{"set": "print_scan", "pby_work_ids": [2]}])
    output = tmp_path / "out"
    card = build(_config(mini_dump, mini_creators, mini_leakage, output, reservations=[reserved]))
    index = [json.loads(line) for line in gzip.decompress((output / "pby_line_index.v1.jsonl.gz").read_bytes()).decode("utf-8").splitlines()]
    assert {row["pby_work_id"] for row in index} == {1, 2, 4, 5, 8}
    assert {tuple(row["tags"]) for row in index if row["pby_work_id"] == 2} == {("eval_reservation",)}
    assert all(row["tags"] == [] for row in index if row["pby_work_id"] != 2)
    assert any(row["tags"].get("eval_reservation") for row in card["files"].values())
    assert "pby_work_ids" not in (output / "corpus_card.json").read_text(encoding="utf-8")


def test_no_reservations_is_recorded(mini_dump, mini_creators, mini_leakage, tmp_path):
    output = tmp_path / "out"
    card = build(_config(mini_dump, mini_creators, mini_leakage, output))
    assert card["inputs"]["eval_reservations"] == []
    assert "training gate did not run" in (output / "CORPUS_CARD.md").read_text(encoding="utf-8")


# Shaped like eval's v5-v7 pointed-print set and its PBY-editions set, with made-up ids and ranges.
POINTED_SETS = [
    {"set": "pointed print", "registration": "r", "scope": "s", "pby_all_editions": True, "pby_work_ids": [11, 12],
     "withdrawn_v1_pby_work_ids_still_reserved": [13], "tanakh_ranges": ["Ruth.2.3-Ruth.2.5", "Joel.1.19-Joel.2.2"],
     "tanakh_parallels_reserved": {"Ruth.2.3-Ruth.2.5": "Obad.1.4-Obad.1.6 (a parallel)"},
     "binds": ["every training list"], "s16c_sampling_corpus_files": {"pby:11": ["a.txt"]}, "fonts": "later",
     "htext_status": {"rule": "a or b", "counts": {"a": 1, "b": 1}}},
    {"set": "pby editions", "maps": {"14": "ws_index_900 (a reserved book)"}},
]


@pytest.mark.parametrize("schema", ["heocr_eval_reservations.v5", "heocr_eval_reservations.v6", "heocr_eval_reservations.v7"])
def test_eval_schemas_v5_to_v7_read_ranges_withdrawn_works_and_editions(tmp_path, schema):
    reservations = Reservations.load([_eval_file(tmp_path / "eval.json", POINTED_SETS, schema=schema)])
    assert reservations.units["pby"] == {"11", "12", "13", "14"}
    assert reservations.units["tanakh_range"] == {"Ruth.2.3-Ruth.2.5", "Joel.1.19-Joel.2.2", "Obad.1.4-Obad.1.6"}
    # Book-level tanakh reservations are a different source; a range reserves no whole book.
    assert not reservations.reserved("tanakh", "Ruth")
    assert [row["units"] for row in reservations.card()] == [{"pby": 3, "tanakh_range": 3}, {"pby": 1}]


@pytest.mark.parametrize(
    "ref, reserved",
    [("Ruth.2.3", True), ("Ruth.2.5", True), ("Ruth.2.2", False), ("Ruth.2.6", False), ("Ruth.3.4", False),
     ("Joel.1.19", True), ("Joel.1.30", True), ("Joel.2.1", True), ("Joel.2.3", False), ("Obad.1.5", True), ("Gen.2.4", False)],
)
def test_verse_reserved(tmp_path, ref, reserved):
    reservations = Reservations.load([_eval_file(tmp_path / "eval.json", POINTED_SETS, schema="heocr_eval_reservations.v7")])
    assert reservations.verse_reserved(ref) is reserved


def test_verse_reserved_refuses_a_bad_ref(tmp_path):
    with pytest.raises(ValueError):
        Reservations().verse_reserved("Ruth 2:3")


def test_v8_documents_reserve_each_source_document(tmp_path):
    sets = [{"set": "ph1", "rule": "r", "documents": [
        {"canonical_document_id": "hewikinews:2094", "document_id": "hewikinews:2094", "page_id": "P-1", "unit_id": "u"},
        {"canonical_document_id": "doi:10.3389/abc", "document_id": "doi:10.3389/abc-he", "edition": "1"},
    ]}]
    path = _eval_file(tmp_path / "r.json", sets, schema="heocr_eval_reservations.v8")
    reservations = Reservations.load([path])
    assert reservations.reserved("hewikinews", "2094")
    assert reservations.reserved("doi", "10.3389/abc") and reservations.reserved("doi", "10.3389/abc-he")
    assert not reservations.reserved("hewikinews", "2095")


@pytest.mark.parametrize("document", [{"page_id": "P-1"}, {"canonical_document_id": "no-colon"}, {"document_id": ":x"}])
def test_v8_documents_fail_closed(tmp_path, document):
    path = _eval_file(tmp_path / "r.json", [{"set": "ph1", "documents": [document]}], schema="heocr_eval_reservations.v8")
    with pytest.raises(ValueError):
        Reservations.load([path])


def test_a_retired_set_reserves_nothing_and_is_listed(tmp_path):
    sets = [{"set": "held", "pby_work_ids": [7], "sefaria_works": ["Invented Held Work"]},
            {"set": "retired one", "item_ids": ["wikisource_he_proofread:ws_index_9__p0001"], "pby_work_ids": [8],
             "status": "retired_2026-11-26", "retired_note": "units are TRAIN-eligible with tags"}]
    reservations = Reservations.load([_eval_file(tmp_path / "r.json", sets, schema="heocr_eval_reservations.v8")])
    assert reservations.reserved("pby", "7") and reservations.reserved("sefaria", "Invented Held Work")
    assert not reservations.reserved("pby", "8") and not reservations.reserved("wikisource", "ws_index_9")
    retired = [row for row in reservations.card() if row.get("status")]
    assert [(r["set"], r["status"], r["reserves"]) for r in retired] == [("retired one", "retired_2026-11-26", "nothing (retired)")]
    # Every card row names its file by sha256, as the builders' cards require (the wikisource card failed without it).
    assert all(len(row["sha256"]) == 64 and row["schema"] == "heocr_eval_reservations.v8" for row in reservations.card())


@pytest.mark.parametrize("status", ["retired", "active", "retired_soon", ""])
def test_an_unknown_status_is_refused(tmp_path, status):
    path = _eval_file(tmp_path / "r.json", [{"set": "s", "pby_work_ids": [1], "status": status}], schema="heocr_eval_reservations.v8")
    with pytest.raises(ValueError, match="status"):
        Reservations.load([path])
