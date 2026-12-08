"""The source check: fail closed when required, marked and unpublishable when not. Everything here is made up."""

from __future__ import annotations

import gzip
import hashlib
import json

import pytest

from htext import source_gate
from htext.cli import main
from htext.public_guard import check_public_files

FAKE_MATCHER = """
def reserved_lines(listing, text):
    return [n for n, line in enumerate(text.split("\\n"), 1) if any(v in line for v in listing["bad"])]
"""
BAD_URL = "https://example.org/made-up-reserved.pdf"
GOOD_URL = "https://example.org/ok.pdf"
BAD_BYTES = b"made-up reserved document"


@pytest.fixture
def private(tmp_path, monkeypatch):
    root = tmp_path / "private"
    root.mkdir()
    contents = {
        "matcher": ("made_up_matcher.py", FAKE_MATCHER.encode()),
        "list": ("made_up_list.json", json.dumps({"bad": [BAD_URL, hashlib.sha256(BAD_BYTES).hexdigest()]}).encode()),
    }
    config = {"schema": source_gate.CONFIG_SCHEMA}
    for key, (name, data) in contents.items():
        (root / name).write_bytes(data)
        config[key] = {"path": name, "sha256": hashlib.sha256(data).hexdigest()}
    settings = tmp_path / "settings.json"
    settings.write_text(json.dumps(config), encoding="utf-8")
    monkeypatch.setenv(source_gate.CONFIG_ENV, str(settings))
    monkeypatch.setenv(source_gate.ROOT_ENV, str(root))
    return {"root": root, "settings": settings, "matcher": root / "made_up_matcher.py", "list": root / "made_up_list.json"}


def _manifest(tmp_path, url=GOOD_URL, name="m.json"):
    path = tmp_path / name
    data = (json.dumps({"url": url}) + "\n").encode()
    path.write_bytes(gzip.compress(data) if name.endswith(".gz") else data)
    return path


def test_clean_inputs_pass_and_leave_a_receipt_beside_the_output(private, tmp_path):
    receipt = source_gate.receipt_beside(tmp_path / "out")
    document = tmp_path / "ok.pdf"
    document.write_bytes(b"made-up ordinary document")
    source_gate.check([_manifest(tmp_path), None], [document], receipt=receipt)
    record = json.loads(receipt.read_text(encoding="utf-8"))
    assert receipt.parent == tmp_path and record["reservation_check"] == "checked" == source_gate.status()
    assert record["files_hashed"] == 1 and record["unmatchable"] == []


@pytest.mark.parametrize("name", ["m.json", "m.jsonl.gz"])
def test_a_reserved_address_stops_the_build(private, tmp_path, name):
    with pytest.raises(source_gate.SourceGateError, match="drop the whole document"):
        source_gate.check([_manifest(tmp_path, BAD_URL, name)])
    assert source_gate.status() == "not run"


def test_a_reserved_file_stops_the_build_and_removes_an_earlier_receipt(private, tmp_path):
    receipt = tmp_path / "r.json"
    source_gate.check([_manifest(tmp_path)], receipt=receipt)
    document = tmp_path / "renamed.pdf"
    document.write_bytes(BAD_BYTES)
    with pytest.raises(source_gate.SourceGateError, match="sha256 is reserved"):
        source_gate.check([_manifest(tmp_path)], [document], receipt=receipt)
    assert not receipt.exists() and source_gate.status() == "not run"


def test_inputs_it_cannot_match_are_recorded(private, tmp_path, capsys):
    titles = tmp_path / "titles.json"
    titles.write_text('["a made-up title"]\n', encoding="utf-8")
    record = source_gate.check([titles], unmatchable=["made-up works known by id only"])
    assert record["unmatchable"] == ["made-up works known by id only", "titles.json: no file sha256 or web address in it"]
    assert "cannot match" in capsys.readouterr().err


@pytest.mark.parametrize("which", ["matcher", "list", "settings"])
@pytest.mark.parametrize("damage", ["missing", "changed"])
def test_a_missing_or_changed_private_file_stops_the_build(private, tmp_path, which, damage):
    path = private[which]
    if damage == "missing":
        path.unlink()
    else:
        path.write_bytes(b"{}" if which == "settings" else path.read_bytes() + b"\n")
    with pytest.raises(source_gate.SourceGateError, match="build stopped"):
        source_gate.check([_manifest(tmp_path)])


@pytest.mark.parametrize("only", [source_gate.CONFIG_ENV, source_gate.ROOT_ENV, source_gate.OFFICIAL_ENV])
def test_any_one_setting_makes_the_check_required(tmp_path, monkeypatch, only):
    monkeypatch.setenv(only, str(tmp_path / "nowhere"))
    assert source_gate.required()
    with pytest.raises(source_gate.SourceGateError, match="build stopped"):
        source_gate.check([_manifest(tmp_path)])


def test_required_mode_stops_on_no_inputs_and_unreadable_input(private, tmp_path):
    with pytest.raises(source_gate.SourceGateError, match="no inputs"):
        source_gate.check()
    with pytest.raises(source_gate.SourceGateError, match="could not check"):
        source_gate.check([tmp_path / "absent.json"])


def test_without_settings_it_records_not_run(tmp_path, capsys):
    receipt = tmp_path / "out.source_check.json"
    assert source_gate.check([_manifest(tmp_path, BAD_URL)], receipt=receipt) == {"reservation_check": "not run"}
    assert json.loads(receipt.read_text(encoding="utf-8")) == {"reservation_check": "not run"}
    assert source_gate.status() == "not run" and "cannot be published" in capsys.readouterr().err


def test_packaging_needs_a_checked_input_when_required(private, tmp_path):
    source_gate.check([_manifest(tmp_path)])
    report = tmp_path / "report.json"
    for content in ({}, {"reservation_check": "not run"}):
        report.write_text(json.dumps(content), encoding="utf-8")
        with pytest.raises(source_gate.SourceGateError, match="not marked checked"):
            source_gate.inherit(report)
    report.write_text('{"reservation_check": "checked"}', encoding="utf-8")
    assert source_gate.inherit(report) == "checked"


def _output(tmp_path, card_mark, receipt_mark):
    out = tmp_path / "out"
    out.mkdir(exist_ok=True)
    (out / "corpus_card.json").write_text(json.dumps({} if card_mark is None else {"reservation_check": card_mark}), encoding="utf-8")
    source_gate.receipt_beside(out).write_text(json.dumps({"reservation_check": receipt_mark}), encoding="utf-8")
    return out


@pytest.mark.parametrize("card, receipt, code", [
    ("checked", "checked", 0), ("not run", "checked", 1), (None, "checked", 1), ("checked", "not run", 1),
])
def test_verify_refuses_anything_not_marked_checked_in_both_places(tmp_path, card, receipt, code):
    assert source_gate.main(["verify", str(_output(tmp_path, card, receipt))]) == code


def test_verify_refuses_an_output_with_nothing_to_read(tmp_path):
    (tmp_path / "empty").mkdir()
    assert len(source_gate.unchecked_outputs([tmp_path / "empty"])) == 2


def test_the_public_guard_refuses_an_unchecked_card(tmp_path):
    card = _output(tmp_path, "not run", "not run") / "corpus_card.json"
    assert any("without the source check" in finding for finding in check_public_files([card], tokens=set()))
    card.write_text('{"reservation_check": "checked"}', encoding="utf-8")
    assert check_public_files([card], tokens=set()) == []


def _gutenberg(tmp_path, sources, out):
    return ["gutenberg", "build", "--sources", str(sources), "--inputs", str(tmp_path), "--output", str(out),
            "--reserved", str(sources), "--no-fit-check"]


def test_a_build_command_stops_before_writing_output(private, tmp_path):
    out = tmp_path / "out"
    with pytest.raises(source_gate.SourceGateError):
        main(_gutenberg(tmp_path, _manifest(tmp_path, BAD_URL), out))
    assert not out.exists()


@pytest.mark.parametrize("mode", ["unchecked", "checked"])
def test_a_built_card_carries_the_mode(mode, mini_dump, mini_creators, mini_leakage, tmp_path, request, monkeypatch):
    from htext.training_gate import EVAL_COMMIT, GateResult, TrainingGate

    options = []
    if mode == "checked":
        request.getfixturevalue("private")
        options = ["--train-gate-repo", str(tmp_path / "eval"), "--train-gate-private", str(tmp_path / "custody")]

        def keep(_self, units):
            ids = [row["id"] for row in units]
            return GateResult({id_: () for id_ in ids}, {"commit": EVAL_COMMIT, "input": len(ids), "kept": len(ids), "dropped": 0})

        monkeypatch.setattr(TrainingGate, "run", keep)
    out = tmp_path / "corpus"
    assert main(["pby", "build", "--dump", str(mini_dump), "--creators", str(mini_creators), "--leakage", str(mini_leakage),
                 "--output", str(out), "--no-reservations", "--no-fit-check", "--length-profile", str(mini_leakage), *options]) == 0
    expected = "checked" if mode == "checked" else "not run"
    assert json.loads((out / "corpus_card.json").read_text(encoding="utf-8"))["reservation_check"] == expected
    assert (source_gate.main(["verify", str(out)]) == 0) is (mode == "checked")
