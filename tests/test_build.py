"""End-to-end build on the synthetic mini dump (no hocrsyngen needed)."""

from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path

import pytest

from htext.hebrew import NIQQUD, PLAIN_CHARSET, strip_marks
from htext.pby.build import BuildConfig, build, corpus_file_name
from tests.conftest import PROTECTED_LINE

PROFILE = list(range(12, 48))


def _config(mini_dump, mini_creators, mini_leakage, output, **overrides):
    values = dict(
        dump=mini_dump,
        creators=mini_creators,
        leakage_fixtures=[mini_leakage],
        output=output,
        length_profile=PROFILE,
        length_profile_source="test profile",
    )
    values.update(overrides)
    return BuildConfig(**values)


def _gz_text(path: Path) -> str:
    return gzip.decompress(path.read_bytes()).decode("utf-8")


def _lines(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    assert text == "" or (text.endswith("\n") and not text.endswith("\n\n"))
    return text.split("\n")[:-1]


@pytest.fixture
def built(mini_dump, mini_creators, mini_leakage, tmp_path):
    output = tmp_path / "out"
    card = build(_config(mini_dump, mini_creators, mini_leakage, output))
    return output, card


def test_outputs_exist_and_checksums_match(built):
    output, _card = built
    expected = {
        *(corpus_file_name(variant, subset) for variant in ("il", "il_us") for subset in ("plain", "niqqud")),
        "pby_line_index.v1.jsonl.gz",
        "pby_rights_index.v1.jsonl.gz",
        "pby_excluded_works.v1.json",
        "corpus_card.json",
        "CORPUS_CARD.md",
        "SHA256SUMS",
    }
    assert {path.name for path in output.iterdir()} == expected
    for row in (output / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, name = row.split("  ")
        assert hashlib.sha256((output / name).read_bytes()).hexdigest() == digest


def test_build_is_deterministic(mini_dump, mini_creators, mini_leakage, tmp_path):
    first = tmp_path / "a"
    second = tmp_path / "b"
    build(_config(mini_dump, mini_creators, mini_leakage, first))
    build(_config(mini_dump, mini_creators, mini_leakage, second))
    assert (first / "SHA256SUMS").read_text() == (second / "SHA256SUMS").read_text()


def test_only_pd_israel_allowlisted_works_contribute(built):
    output, card = built
    index = [json.loads(row) for row in _gz_text(output / "pby_line_index.v1.jsonl.gz").splitlines()]
    # 1 (prose, PD), 2 (poetry, PD and pre-1931 edition), 8 (poetry, PD).
    # 4 (anonymous) and 5 (no QID) are in PBY's public_domain_dump (Shay 2026-12-16 over-caution release).
    # 3: translator in term; 6: lexicon genre; 7: misaligned files.
    assert {row["pby_work_id"] for row in index} == {1, 2, 4, 5, 8}
    assert card["pipeline"]["works_skipped:genre"] == 1
    assert card["pipeline"]["works_skipped:not_pd_israel"] == 1
    assert card["pipeline"]["works_dropped:misaligned"] == 1


def test_il_us_is_the_pre_1931_subset(built):
    output, _card = built
    il = set(_lines(output / corpus_file_name("il", "niqqud"))) | set(_lines(output / corpus_file_name("il", "plain")))
    il_us = set(_lines(output / corpus_file_name("il_us", "niqqud"))) | set(_lines(output / corpus_file_name("il_us", "plain")))
    assert il_us and il_us < il
    rights = {row["pby_work_id"]: row for row in map(json.loads, _gz_text(output / "pby_rights_index.v1.jsonl.gz").splitlines())}
    assert rights[2]["source_edition_year"] == 1912 and rights[2]["pd_us"] is True
    assert rights[1]["pd_us"] == "unknown"


def test_rights_index_covers_the_whole_catalogue(built):
    output, _card = built
    rows = [json.loads(row) for row in _gz_text(output / "pby_rights_index.v1.jsonl.gz").splitlines()]
    assert [row["pby_work_id"] for row in rows] == list(range(1, 9))
    by_id = {row["pby_work_id"]: row for row in rows}
    assert by_id[3]["pd_israel_basis"] == "creator_in_term"
    assert by_id[4]["pd_israel_basis"] == "anonymous_pby_public_domain"
    assert by_id[5]["pd_israel_basis"] == "death_year_unknown_pby_public_domain"
    assert by_id[1]["pd_israel_basis"] == "all_creators_died_by:1955"


def test_footnotes_footer_title_and_rejected_lines_are_gone(built):
    output, _card = built
    text = "\n".join(_lines(output / corpus_file_name("il", "plain")) + _lines(output / corpus_file_name("il", "niqqud")))
    for absent in ("הערה ארוכה", "ממשיכה", "פרויקט", "Latin", "ישות", "בוקר\n", "שִׁיר", "︎", "↩"):
        assert absent not in text
    # The footnote reference digit is removed; the sentence stays.
    assert "העתיקה ועל" in text.replace("\n", " ")


def test_niqqud_and_plain_subsets(built):
    output, _card = built
    niqqud = _lines(output / corpus_file_name("il", "niqqud"))
    plain = _lines(output / corpus_file_name("il", "plain"))
    assert niqqud and all(any(char in NIQQUD for char in line) for line in niqqud)
    assert all(char in PLAIN_CHARSET for line in plain for char in line)
    # The cantillated verse is in the plain subset only.
    assert "המים זורמים בנחל" in plain
    assert all(len(line) <= 55 for line in plain)


def test_protected_text_is_dropped(built):
    output, card = built
    text = (output / corpus_file_name("il", "plain")).read_text(encoding="utf-8")
    assert PROTECTED_LINE not in text
    assert card["pipeline"]["segments_dropped:leak_line"] == 1


def test_exclusion_list_and_card(built):
    output, card = built
    exclusion = json.loads((output / "pby_excluded_works.v1.json").read_text(encoding="utf-8"))
    assert [work["pby_work_id"] for work in exclusion["works"]] == [1, 2, 4, 5, 8]
    assert exclusion["corpus_sha256"] == {name: info["sha256"] for name, info in card["files"].items()}
    assert card["attribution"].startswith("Text from Project Ben-Yehuda")
    assert card["licence"]["outputs"] == "CC0-1.0"
    assert card["inputs"]["fit_check"] == {"ran": False}
    markdown = (output / "CORPUS_CARD.md").read_text(encoding="utf-8")
    assert card["credit"] == {"text": "Project Ben-Yehuda volunteers", "url": "https://benyehuda.org"}
    # Decision 0022: a PBY build is htext-cc0, and every entry says so.
    assert card["htext_release"] == "cc0" and card["text_quality"] == "transcription"
    assert card["release"]["release_name"] == "htext-cc0"
    assert set(card["release"]["source_licences"]) == {"Public Domain"}
    assert "Release: `htext-cc0` (CC0-1.0)" in (output / "CORPUS_CARD.md").read_text(encoding="utf-8")
    assert "Credit: [Project Ben-Yehuda volunteers](https://benyehuda.org)." in markdown
    assert "test/protected" in markdown
    assert "No words are filtered by default" in markdown


def test_fit_failures_and_cap_drop_lines(mini_dump, mini_creators, mini_leakage, tmp_path):
    card = build(
        _config(
            mini_dump,
            mini_creators,
            mini_leakage,
            tmp_path / "fit",
            fit=lambda line: "printed_letter:word_too_wide" if "הגשר" in line else None,
            fit_provenance={"ran": True},
            max_lines_per_work=2,
        )
    )
    text = (tmp_path / "fit" / corpus_file_name("il", "plain")).read_text(encoding="utf-8")
    assert "הגשר" not in text
    assert card["pipeline"]["segments_dropped:per_work_cap"] > 0
    index = [json.loads(row) for row in _gz_text(tmp_path / "fit" / "pby_line_index.v1.jsonl.gz").splitlines()]
    assert max(sum(row["pby_work_id"] == work for row in index) for work in (1, 2, 8)) <= 2


def test_rights_index_entries_carry_their_release(built):
    output, _ = built
    rows = [json.loads(line) for line in _gz_text(output / "pby_rights_index.v1.jsonl.gz").splitlines()]
    assert rows and all(row["source_licence"] == "Public Domain" and row["text_quality"] == "transcription" for row in rows)
    assert all(row["credit"] == {"text": "Project Ben-Yehuda volunteers", "url": "https://benyehuda.org"} for row in rows)
    with_lines = {row["pby_work_id"] for row in _line_index(output)}
    for row in rows:
        assert row["htext_release"] == ("cc0" if row["pby_work_id"] in with_lines else None), row["pby_work_id"]
    # A work whose creator is still in term is in no release.
    by_id = {row["pby_work_id"]: row for row in rows}
    assert by_id[3]["pd_israel"] is False and by_id[3]["htext_release"] is None


def test_card_lists_creators_in_term_with_no_lines(built):
    output, card = built
    in_term = card["rights"]["creators_in_term"]
    assert in_term and all(row["death_year"] > card["parameters"]["as_of"] - 71 for row in in_term)
    assert all(row["works_in_corpus"] == 0 for row in in_term)
    assert {row["wikidata_qid"] for row in in_term} == {"Q3"}
    rendered = (output / "CORPUS_CARD.md").read_text(encoding="utf-8")
    assert "### Creators in term (died after 1955)" in rendered and "| Q3 | 1980 |" in rendered


def _line_index(output):
    return [json.loads(line) for line in _gz_text(output / "pby_line_index.v1.jsonl.gz").splitlines()]


def test_v2_defaults_add_reference_and_drama_and_drop_the_cap():
    from htext.pby.build import DEFAULT_CORPUS_VERSION, DEFAULT_GENRES, DEFAULT_MAX_LINES_PER_WORK, V1_GENRES

    assert set(DEFAULT_GENRES) == set(V1_GENRES) | {"reference", "drama"}
    assert "lexicon" not in DEFAULT_GENRES
    assert DEFAULT_MAX_LINES_PER_WORK is None and DEFAULT_CORPUS_VERSION == "v2"


def test_corpus_version_names_the_files(mini_dump, mini_creators, mini_leakage, tmp_path):
    output = tmp_path / "out"
    card = build(_config(mini_dump, mini_creators, mini_leakage, output, corpus_version="v2"))
    assert card["corpus_version"] == "v2"
    assert set(card["files"]) == {corpus_file_name(v, s, "v2") for v in ("il", "il_us") for s in ("plain", "niqqud")}
    assert all((output / name).exists() for name in card["files"])


def test_a_verse_break_mark_ends_a_line(built):
    output, card = built
    lines = (output / corpus_file_name("il", "niqqud")).read_text(encoding="utf-8").splitlines()
    lines += (output / corpus_file_name("il", "plain")).read_text(encoding="utf-8").splitlines()
    assert not any("/" in line.split() for line in lines)
    assert "הַכּוֹכָבִים זוֹרְחִים בַּלַּיְלָה" in lines and "וְהַיָּרֵחַ עוֹלֶה מֵעַל הֶהָרִים" in lines
    assert card["pipeline"]["source_lines_split:verse_break_mark"] == 1


def test_the_rights_hold_list_keeps_works_out(mini_dump, mini_creators, mini_leakage, tmp_path):
    hold = tmp_path / "rights_hold_v99.json"
    hold.write_text(json.dumps({"schema": "htext_rights_hold.v1", "version": "v99", "pby_work_ids": [1, 8],
                                "source": "test"}), encoding="utf-8")
    output = tmp_path / "held"
    card = build(_config(mini_dump, mini_creators, mini_leakage, output, rights_hold=hold))
    index = [json.loads(row) for row in _gz_text(output / "pby_line_index.v1.jsonl.gz").splitlines()]
    assert {row["pby_work_id"] for row in index} == {2, 4, 5}
    assert card["pipeline"]["works_skipped:rights_hold"] == 2
    assert card["inputs"]["rights_hold"]["version"] == "v99" and card["inputs"]["rights_hold"]["works"] == 2


def test_the_default_build_applies_the_committed_v12_hold_list_only(built):
    _output, card = built
    assert card["inputs"]["rights_hold"]["version"] == "v12"
    assert card["inputs"]["rights_hold"]["works"] == 7


def test_a_delta_build_reads_only_the_named_works(mini_dump, mini_creators, mini_leakage, tmp_path):
    output = tmp_path / "delta"
    card = build(_config(mini_dump, mini_creators, mini_leakage, output, only_works=frozenset({2, 8})))
    index = [json.loads(row) for row in _gz_text(output / "pby_line_index.v1.jsonl.gz").splitlines()]
    assert {row["pby_work_id"] for row in index} == {2, 8}
    assert card["inputs"]["only_works"] == [2, 8]
    with pytest.raises(ValueError, match="not in the catalogue"):
        build(_config(mini_dump, mini_creators, mini_leakage, tmp_path / "bad", only_works=frozenset({2, 99})))


def test_lines_in_an_earlier_release_are_dropped(mini_dump, mini_creators, mini_leakage, tmp_path):
    full_dir = tmp_path / "full"
    build(_config(mini_dump, mini_creators, mini_leakage, full_dir, only_works=frozenset({2})))
    earlier = _lines(full_dir / corpus_file_name("il", "niqqud"))
    assert len(earlier) >= 2
    # An earlier release keeps one of these lines in its plain file (marks stripped): it still matches.
    released = tmp_path / "earlier_plain.txt"
    released.write_text(strip_marks(earlier[0]) + "\n", encoding="utf-8")
    output = tmp_path / "delta"
    card = build(_config(mini_dump, mini_creators, mini_leakage, output, only_works=frozenset({2}),
                         dedup_against=[released]))
    kept = _lines(output / corpus_file_name("il", "niqqud"))
    assert kept == earlier[1:]
    assert card["pipeline"]["segments_dropped:in_other_htext_release"] == 1
    assert card["inputs"]["dedup_against"][0]["file"] == "earlier_plain.txt"
