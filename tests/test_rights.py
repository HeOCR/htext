import pytest

from htext.pby.catalogue import Creator, Work
from htext.pby.rights import Creators, hebrew_years, israel_status, rights_record, source_edition_year, us_status


def _creators(manual=()):
    return Creators(
        {
            "schema": "pby_creators.v1",
            "creators": [
                {"qid": "Q1", "death_year": 1900, "death_year_precision": "day", "wikidata_revision": 7},
                {"qid": "Q2", "death_year": 1955, "death_year_precision": "century", "wikidata_revision": 8},
                {"qid": "Q3", "death_year": 1956, "death_year_precision": "day", "wikidata_revision": 9},
                {"qid": "Q4", "death_year": None, "death_year_precision": None, "wikidata_revision": 10},
            ],
            "manual": list(manual),
        }
    )


@pytest.mark.parametrize(
    "note, years",
    [
        ('ווארשא, תרנ"ג', [1893]),
        ("ירושלים: דקל, תר\"ף", [1920]),
        ("ה'תש\"ח", [1948]),
        ('תשל”ח-תשמ"ה', [1978, 1985]),
        ('ת"א: יזרעאל', []),  # Tel Aviv, not 5401
        ('ת"ש', [1940]),
        ("תרבות ושירה", []),
    ],
)
def test_hebrew_years(note, years):
    assert hebrew_years(note) == years


@pytest.mark.parametrize(
    "note, year",
    [
        # From the pd_us audit: Davar issue numbers, not years.
        ('מתוך: "דבר" גליונות 1262 – 64', None),
        ('מתוך "דבר" גילונות  1242 – 44', None),
        ("עמ' 1024", None),
        ("כרך 1600", None),
        ("מס' 1880", None),
        ("גליונות 13, 1890", None),
        ("vol. 1888, p. 1890", None),
        ("שנת 1320 לספירה", None),  # below the 1450 floor
        # Real dates next to other numbers still parse.
        ('"העולם", גליונות 36, 37, 11 בספטמבר 1908', 1908),
        ("מאזנים, 1929, Vol.א (ז), p.6-9", 1929),
        ("וילנה 1864.", 1864),
        ("ורשה: Druk H. J. Rundo, 1893", 1893),
    ],
)
def test_source_edition_year_ignores_page_volume_and_issue_numbers(note, year):
    assert source_edition_year(note, max_year=2026) == year


def test_source_edition_year_takes_the_latest_year():
    assert source_edition_year('תל אביב: דביר, תשי"ט 1959', max_year=2026) == 1959
    assert source_edition_year("1880; second edition 1925", max_year=2026) == 1925
    assert source_edition_year("עמוד 3000", max_year=2026) is None
    assert source_edition_year(None, max_year=2026) is None


def _rows(*years):
    return [{"death_year": year} for year in years]


def test_israel_status_rules():
    assert israel_status(_rows(1900, 1955), ["a", "b"], as_of=2026) == (True, "all_creators_died_by:1955")
    assert israel_status(_rows(1900, 1956), ["a", "b"], as_of=2026) == (False, "creator_in_term")
    assert israel_status(_rows(1900, None), ["a", "b"], as_of=2026) == (False, "creator_death_year_unknown")
    assert israel_status(_rows(None), ["אלמוני/ת"], as_of=2026) == (False, "anonymous_unresolved")
    # The term moves with as_of.
    assert israel_status(_rows(1956), ["a"], as_of=2027) == (True, "all_creators_died_by:1956")


# Shay 2026-12-16 over-caution release (overcaution-1216.json): anonymous and unknown-death works are public domain
# when PBY's public_domain_dump has them or they were published by the cutoff; a later publication keeps them out.
def test_anonymous_and_unknown_death_works_in_the_pby_dump_are_public_domain():
    assert israel_status(_rows(None), ["אלמוני/ת"], as_of=2026, pby_public_domain=True) == (True, "anonymous_pby_public_domain")
    assert israel_status([], [], as_of=2026, pby_public_domain=True) == (True, "anonymous_pby_public_domain")
    assert israel_status(_rows(1900, None), ["a", "b"], as_of=2026, pby_public_domain=True) == (
        True, "death_year_unknown_pby_public_domain")


def test_anonymous_and_unknown_death_works_published_by_the_cutoff_are_public_domain():
    assert israel_status(_rows(None), ["אלמוני/ת"], as_of=2026, publication_year=1955) == (True, "anonymous_published_by:1955")
    assert israel_status(_rows(None), ["a"], as_of=2026, publication_year=1893) == (True, "death_year_unknown_published_by:1955")


def test_a_publication_after_the_cutoff_keeps_the_work_out_even_in_the_pby_dump():
    assert israel_status(_rows(None), ["אלמוני/ת"], as_of=2026, publication_year=1956, pby_public_domain=True) == (
        False, "anonymous_published_after:1955")
    assert israel_status(_rows(1900, None), ["a", "b"], as_of=2026, publication_year=1961, pby_public_domain=True) == (
        False, "death_year_unknown_published_after:1955")


def test_a_creator_in_term_always_keeps_the_work_out():
    # A translator (or any creator) with a known death year after the cutoff, whatever else is known.
    for kwargs in ({}, {"pby_public_domain": True}, {"publication_year": 1900, "pby_public_domain": True}):
        assert israel_status(_rows(1900, 1956), ["a", "t"], as_of=2026, **kwargs) == (False, "creator_in_term")
        assert israel_status(_rows(None, 1973), ["אלמוני/ת", "t"], as_of=2026, **kwargs) == (False, "creator_in_term")
    # A known publication year alone never clears named creators whose death years are all known and in term.
    assert israel_status(_rows(1960), ["a"], as_of=2026, publication_year=1900) == (False, "creator_in_term")


def test_us_status_rules():
    assert us_status(first_publication_year=None, edition_year=1930, creators=_rows(1900), as_of=2026) == (True, "published_before:1931")
    assert us_status(first_publication_year=None, edition_year=1931, creators=_rows(1900), as_of=2026) == ("unknown", "unknown")
    assert us_status(first_publication_year=1935, edition_year=1959, creators=_rows(1900), as_of=2026) == ("unknown", "uraa_candidate")
    assert us_status(first_publication_year=1935, edition_year=None, creators=_rows(1950), as_of=2026) == (False, "published_in_term")


def _work(authors, translators=(), edition=None):
    return Work(1, "/p1/m1", "t", "prose", tuple(authors), tuple(translators), "de" if translators else None, edition)


def test_translation_needs_author_and_translator_out_of_term():
    creators = _creators()
    record = rights_record(_work([Creator("a", "Q1")], [Creator("t", "Q3")]), creators, as_of=2026)
    assert (record["pd_israel"], record["pd_israel_basis"]) == (False, "creator_in_term")
    record = rights_record(_work([Creator("a", "Q1")], [Creator("t", "Q1")]), creators, as_of=2026)
    assert record["pd_israel"] is True


def test_rights_record_sources_and_flags():
    record = rights_record(_work([Creator("a", "Q2")], edition="1925"), _creators(), as_of=2026)
    assert record["authors"][0]["death_year_source"] == "wikidata:Q2@8 (precision century; latest year used)"
    assert record["pd_us"] is True and record["pd_us_basis"] == "published_before:1931"
    assert record["pby_public_domain"] is True and record["first_publication_year"] is None
    assert record["as_of"] == 2026


def test_missing_qid_and_manual_rows():
    # Every catalogue row is in PBY's public_domain_dump, so an unknown death year alone no longer keeps a work out.
    assert rights_record(_work([Creator("x", None)]), _creators(), as_of=2026)["pd_israel_basis"] == "death_year_unknown_pby_public_domain"
    assert rights_record(_work([Creator("y", "Q4")]), _creators(), as_of=2026)["pd_israel_basis"] == "death_year_unknown_pby_public_domain"
    # ...unless its edition was published after the cutoff.
    record = rights_record(_work([Creator("y", "Q4")], edition='תל אביב: דביר, תשי"ט'), _creators(), as_of=2026)
    assert (record["pd_israel"], record["pd_israel_basis"]) == (False, "death_year_unknown_published_after:1955")
    record = rights_record(_work([Creator("אלמוני/ת", None)], edition="ווארשא 1899"), _creators(), as_of=2026)
    assert (record["pd_israel"], record["pd_israel_basis"]) == (True, "anonymous_pby_public_domain")
    manual = [{"name": "x", "death_year": 1890, "source": "a cited biography"}]
    record = rights_record(_work([Creator("x", None)]), _creators(manual), as_of=2026)
    assert record["pd_israel"] is True
    assert record["authors"][0]["death_year_source"] == "manual:a cited biography"


def test_manual_rows_need_a_source():
    with pytest.raises(ValueError):
        _creators([{"name": "x", "death_year": 1890}])


def test_manual_row_fills_a_wikidata_item_without_a_death_year():
    manual = {"name": "סופר", "death_year": 1700, "source": "https://benyehuda.org/author/1"}
    creators = _creators([manual])
    # Q4 has no death year in Wikidata: the manual row for the same name applies.
    resolved = creators.resolve(Creator("סופר", "Q4"))
    assert resolved["death_year"] == 1700 and resolved["death_year_source"].startswith("manual:")
    # A Wikidata death year always wins over a manual row.
    assert creators.resolve(Creator("סופר", "Q3"))["death_year"] == 1956
    # Without a manual row, Q4 stays unknown.
    assert _creators().resolve(Creator("סופר", "Q4"))["death_year"] is None


def test_a_later_edition_ruling_releases_only_a_later_edition_year():
    # heocr-lead 2026-12-16 (Shay): a later edition's editorial or pointing layer creates no rights htext honours.
    assert israel_status(_rows(None, 1943), ["אלמוני/ת", "t"], as_of=2026, publication_year=1968,
                         pby_public_domain=True, later_edition_released=True) == (True, "anonymous_later_edition_released")
    assert israel_status(_rows(None), ["x"], as_of=2026, publication_year=1956, later_edition_released=True) == (
        True, "death_year_unknown_later_edition_released")
    # The death-year rule still comes first: a creator in term keeps the work out whatever the ruling says.
    assert israel_status(_rows(None, 1956), ["אלמוני/ת", "t"], as_of=2026, publication_year=1968,
                         later_edition_released=True) == (False, "creator_in_term")
    # A work not under the ruling is unchanged.
    assert israel_status(_rows(None), ["אלמוני/ת"], as_of=2026, publication_year=1968, pby_public_domain=True) == (
        False, "anonymous_published_after:1955")


def test_rights_record_applies_the_ruling_to_listed_works_only():
    work = _work([Creator("אלמוני/ת", None)], [Creator("t", "Q1")], edition='תל אביב: דביר, תשכ"ח')
    record = rights_record(work, _creators(), as_of=2026)
    assert (record["pd_israel"], record["pd_israel_basis"]) == (False, "anonymous_published_after:1955")
    assert "later_edition_released" not in record
    record = rights_record(work, _creators(), as_of=2026, later_edition_released=frozenset({1}))
    assert (record["pd_israel"], record["pd_israel_basis"]) == (True, "anonymous_later_edition_released")
    assert record["later_edition_released"] is True
    assert rights_record(work, _creators(), as_of=2026, later_edition_released=frozenset({2}))["pd_israel"] is False
    # A translator in term is never released by the ruling.
    in_term = _work([Creator("אלמוני/ת", None)], [Creator("t", "Q3")], edition='תשכ"ח')
    record = rights_record(in_term, _creators(), as_of=2026, later_edition_released=frozenset({1}))
    assert (record["pd_israel"], record["pd_israel_basis"]) == (False, "creator_in_term")
