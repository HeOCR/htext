import json

import pytest

from htext.pby import rulings
from htext.pby.rights import Creators

# Lead ruling 2026-12-16: the six works kept out only by a post-1955 edition year were checked one by one.
RELEASED = {3803, 5590, 6728, 8062}
KEPT_OUT = {33319}
VIA_CREATORS = {5821}


def test_the_checked_in_ruling_lists_the_checked_works():
    document = rulings.load()
    assert "2026-12-16" in document["ruling"]
    assert rulings.later_edition_works() == RELEASED
    assert {row["pby_work_id"] for row in document["kept_out"]} == KEPT_OUT
    assert {row["pby_work_id"] for row in document["via_creators"]} == VIA_CREATORS
    assert not RELEASED & KEPT_OUT


def test_bataille_has_a_sourced_manual_death_year():
    creators = Creators(json.loads(rulings.DEFAULT_PATH.parents[1].joinpath("creators.json").read_text(encoding="utf-8")))
    row = creators.manual["אנרי בטי"]
    assert row["death_year"] == 1922 and "Q733257" in row["source"]


@pytest.mark.parametrize(
    "change, message",
    [
        (lambda d: d.update(schema="other"), "not an"),
        (lambda d: d.update(released=[]), "non-empty"),
        (lambda d: d["released"].append(dict(d["released"][0])), "unique"),
        (lambda d: d["released"][0].update(evidence=""), "evidence"),
    ],
)
def test_malformed_rulings_are_refused(tmp_path, change, message):
    document = json.loads(rulings.DEFAULT_PATH.read_text(encoding="utf-8"))
    change(document)
    path = tmp_path / "rulings.json"
    path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        rulings.load(path)
