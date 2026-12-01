import pytest

from htext.linepairs import printing_date as pd


def test_record_date_alone_is_unverified():
    assert pd.status({"id": "a", "year": 1918}, as_of=2026) == pd.UNVERIFIED


@pytest.mark.parametrize("year,want", [(1930, pd.BEFORE), (1931, pd.AFTER), (1935, pd.AFTER)])
def test_printed_evidence_against_the_cutoff(year, want):
    pair = {"id": "a", "year": 1918, "printing": {"year": year, "evidence": "title_page"}}
    assert pd.status(pair, as_of=2026) == want


@pytest.mark.parametrize("evidence", ["ia_metadata", "catalogue", "", None])
def test_record_date_cannot_be_offered_as_evidence(evidence):
    with pytest.raises(pd.PrintingDateError):
        pd.status({"id": "a", "printing": {"year": 1918, "evidence": evidence}}, as_of=2026)


@pytest.mark.parametrize("year", ["1923", "1922/23", None, True, 23])
def test_year_must_be_a_whole_year(year):
    with pytest.raises(pd.PrintingDateError):
        pd.status({"id": "a", "printing": {"year": year, "evidence": "colophon"}}, as_of=2026)
