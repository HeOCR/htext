"""htext applies one rights hold list, the current version only (Shay 2026-12-16 over-caution release)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from htext import rights_hold

V12 = {6525, 40977, 57776, 60164, 60226, 61319, 61511}
LIFTED = {3826, 4145, 4469, 4793, 5169, 5489, 5811, 6133}


def test_the_committed_list_is_v14_with_exactly_seven_works_and_a_source():
    document = rights_hold.load()
    assert document["version"] == "v14"
    assert rights_hold.held_pby_works() == V12
    assert "v14" in document["source"] and "restricted-eval" in document["source"]
    assert not rights_hold.held_pby_works() & LIFTED


def test_only_one_hold_list_is_committed():
    folder = Path(rights_hold.DEFAULT_PATH).parent
    assert sorted(path.name for path in folder.iterdir()) == ["rights_hold_v14.json"]


@pytest.mark.parametrize("ids", [[1, 1], ["1"], None])
def test_a_malformed_list_is_refused(tmp_path, ids):
    path = tmp_path / "hold.json"
    path.write_text(json.dumps({"schema": "htext_rights_hold.v1", "version": "v1", "source": "x", "pby_work_ids": ids}))
    with pytest.raises(ValueError):
        rights_hold.load(path)
