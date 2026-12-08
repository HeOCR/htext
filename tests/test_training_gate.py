import hashlib
import json
import os
import runpy
import subprocess
import sys
from pathlib import Path

import pytest

from htext.linepairs.rebuild import rebuild_shard, sha
from htext.linepairs.train_release import row_with_tags, unit
from htext.pby.build import build
from htext.public_guard import FORBIDDEN_NAME
from htext import training_gate
from htext.training_gate import EVAL_COMMIT, GateResult, TrainingGate, TrainingGateError, _read_ledgers, current_rights_blob
from tests.test_build import _config


def _write_receipt(root, files, units_sha, rights_commit, rights_blob):
    sums = {}
    for key, rows in files.items():
        raw = "".join(json.dumps(row) + "\n" for row in rows).encode()
        (root / (key.replace("_", "-") + ".jsonl")).write_bytes(raw)
        sums[key] = hashlib.sha256(raw).hexdigest()
    dropped, retained = len(files["drop"]), len(files["keep"])
    record = {
        "schema": "heocr.clean.exact_clean.v1", "split": "train", "mode": "lines", "units_sha256": units_sha,
        "retained": retained, "dropped": dropped, "units": retained + dropped, "heldout_images_opened": 0,
        "verdict": "HOLD" if dropped else "TRAIN CLEAN",
        "rights_hold": {"restricted_eval_commit": rights_commit, "git_blob": rights_blob},
        "ordered_ledgers": sums,
    }
    (root / "clean.json").write_text(json.dumps(record))


def _receipt(root: Path):
    units = ["retained-a", "dropped-b"]
    files = {
        "keep": [{"id": units[0], "ordinal": 1}],
        "drop": [{"id": units[1], "ordinal": 2, "reservation_hits": ["rights_hold:invented"]}],
        "exposure_tags": [
            {"id": units[0], "ordinal": 1, "exposure_tags": ["eval_reservation:invented-item", "text_hit:invented-item/window"]},
            {"id": units[1], "ordinal": 2, "exposure_tags": ["eval_reservation:another-invented-item"]},
        ],
    }
    _write_receipt(root, files, "pin", "b" * 40, "a" * 40)
    return units


def test_only_verified_keep_ids_and_generic_tags_leave_the_gate(tmp_path):
    ids = _receipt(tmp_path)
    result = _read_ledgers(tmp_path, ids, "pin", "a" * 40)
    assert result.kept == {"retained-a": ("eval_reservation", "eval_text_overlap")}
    assert result.summary["dropped"] == 1
    assert "invented" not in json.dumps(result.summary)
    with pytest.raises(TrainingGateError, match="rights hold"):
        _read_ledgers(tmp_path, ids, "pin", "c" * 40)
    with pytest.raises(TrainingGateError, match="submitted"):
        _read_ledgers(tmp_path, list(reversed(ids)), "pin", "a" * 40)
    (tmp_path / "drop.jsonl").write_text("")
    with pytest.raises(TrainingGateError, match="digest"):
        _read_ledgers(tmp_path, ids, "pin", "a" * 40)


@pytest.fixture
def eval_repo(tmp_path):
    repo = tmp_path / "eval"
    repo.mkdir()

    def git(*args):
        return subprocess.check_output(
            ["git", "-C", str(repo), "-c", "user.name=Test", "-c", "user.email=test@example.org", *args],
            text=True,
        ).strip()

    git("init", "--quiet")
    (repo / "rights_holds").mkdir()
    return repo, git


def test_rights_blob_comes_from_the_latest_list_on_main(eval_repo, monkeypatch):
    repo, git = eval_repo
    directory = repo / "rights_holds"
    (directory / "rights_hold_v2.json").write_text("[]")
    (directory / "rights_hold_v10.json").write_text("[1]")
    git("add", "rights_holds")
    git("commit", "--quiet", "-m", "invented rights lists")
    monkeypatch.setattr(training_gate, "EVAL_COMMIT", git("rev-parse", "HEAD"))
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    expected = git("rev-parse", "HEAD:rights_holds/rights_hold_v10.json")
    (directory / "rights_hold_v20.json").write_text("[2]")
    git("add", "rights_holds")
    git("commit", "--quiet", "-m", "local list only")
    assert current_rights_blob(repo) == expected
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    assert current_rights_blob(repo) == git("rev-parse", "HEAD:rights_holds/rights_hold_v20.json")


def test_descendant_gate_applies_a_new_rights_hold(eval_repo, tmp_path, monkeypatch):
    repo, git = eval_repo
    script = repo / "scripts/decontam/train_clean.py"
    script.parent.mkdir(parents=True)
    script.write_text("# invented gate revision\n")
    (repo / "rights_holds/rights_hold_v1.json").write_text('{"pby_work_ids": []}')
    git("add", ".")
    git("commit", "--quiet", "-m", "initial fixture")
    baseline = git("rev-parse", "HEAD")
    git("commit", "--allow-empty", "--quiet", "-m", "pin the gate")
    pin = git("rev-parse", "HEAD")
    monkeypatch.setattr(training_gate, "EVAL_COMMIT", pin)
    git("update-ref", "refs/remotes/origin/main", pin)

    run = subprocess.run
    reported_rights = None

    def run_clean(command, **kwargs):
        if command[:2] != [sys.executable, "-I"]:
            return run(command, **kwargs)
        options = dict(zip(command[4::2], command[5::2], strict=True))
        rights_commit = git("rev-parse", "origin/main")
        rights_file = git("ls-tree", "--name-only", rights_commit, "rights_holds/").splitlines()[-1]
        held = json.loads(git("show", f"{rights_commit}:{rights_file}"))["pby_work_ids"]
        submissions = Path(options["--units"]).read_text().splitlines()
        files = {"keep": [], "drop": [], "exposure_tags": []}
        for ordinal, record in enumerate(map(json.loads, submissions), 1):
            row = {"id": record["id"], "ordinal": ordinal}
            ledger = "drop" if record["source"]["pby_work_id"] in held else "keep"
            files[ledger].append(row)
            files["exposure_tags"].append({**row, "exposure_tags": []})
        output = Path(options["--out"]) / "train"
        output.mkdir(parents=True)
        _write_receipt(output, files, options["--units-sha"], reported_rights or rights_commit,
                       git("rev-parse", f"{rights_commit}:{rights_file}"))
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", run_clean)
    units = [
        {"id": f"pby:{work}", "source": {"pby_work_id": work}, "lines": []}
        for work in (2, 8)
    ]
    assert set(TrainingGate(repo, tmp_path / "at-pin").run(units).kept) == {"pby:2", "pby:8"}

    (repo / "rights_holds/rights_hold_v2.json").write_text('{"pby_work_ids": [8]}')
    script.write_text("# invented downstream gate revision\n")
    git("add", ".")
    git("commit", "--quiet", "-m", "extend holds and advance gate")
    newer = git("rev-parse", "HEAD")
    git("update-ref", "refs/remotes/origin/main", newer)
    result = TrainingGate(repo, tmp_path / "newer-gate").run(units)
    assert set(result.kept) == {"pby:2"}
    assert result.summary["dropped"] == 1
    assert result.summary["gate_revision"] == newer
    assert result.summary["commit"] == pin

    git("checkout", "--quiet", pin)
    result = TrainingGate(repo, tmp_path / "old-code-new-hold").run(units)
    assert set(result.kept) == {"pby:2"}
    assert result.summary["rights_hold_git_blob"] == git("rev-parse", f"{newer}:rights_holds/rights_hold_v2.json")

    reported_rights = baseline
    with pytest.raises(TrainingGateError, match="pinned gate or a descendant"):
        TrainingGate(repo, tmp_path / "stale-receipt").run(units)

    git("update-ref", "refs/remotes/origin/main", baseline)
    with pytest.raises(TrainingGateError, match="pinned gate or a descendant"):
        TrainingGate(repo, tmp_path / "stale-main").run(units)


def test_release_guards_refuse_private_ledgers():
    for name in ("keep.jsonl", "drop.jsonl", "exposure-tags.jsonl", "private-tags.jsonl.gz"):
        assert FORBIDDEN_NAME.search(name)


def test_pby_uses_gate_for_admission_and_keeps_only_generic_tags(mini_dump, mini_creators, mini_leakage, tmp_path):
    class Gate:
        def run(self, units):
            units = {row["id"]: row for row in units}
            assert units["pby:2"]["source"]["pby_work_id"] == 2
            assert units["pby:2"]["pins"]["txt_sha256"]
            kept = {item: () for item in units if item != "pby:8"}
            kept["pby:2"] = ("eval_reservation",)
            return GateResult(kept, {"commit": EVAL_COMMIT, "input": len(units), "kept": len(kept), "dropped": 1})

    out = tmp_path / "candidate"
    card = build(_config(mini_dump, mini_creators, mini_leakage, out, training_gate=Gate()))
    assert card["training_gate"]["dropped"] == 1
    assert card["reservation_check"] == "checked"
    assert card["pipeline"]["works_skipped:train_gate"] == 1
    assert not (out / "pby_excluded_works.v1.json").exists()
    import gzip

    with gzip.open(out / "pby_line_index.v1.jsonl.gz", "rt") as stream:
        rows = list(map(json.loads, stream))
    assert rows and all(row["pby_work_id"] != 8 for row in rows)
    assert {tuple(row["tags"]) for row in rows if row["pby_work_id"] == 2} == {("eval_reservation",)}


def test_line_pair_carries_identity_without_exporting_private_tags():
    from collections import Counter

    row = {"id": "invented-1", "text": "דוגמה", "scan_url": "https://archive.org/download/example/file.pdf",
           "scan_page": 8, "scan_digest": "a" * 64, "image_sha256": "b" * 64, "transcription_id": "pby:123",
           "tags": ["book_level", "region:rashi", "model:heb_rashi", "eval_reservation:pby:private",
                    "eval_source_overlap"]}
    item = unit(row)
    assert item["source"]["source_id"] == "example"
    assert item["source"]["scan_id"] == "example"
    assert item["source"]["source_pdf_sha256"] == "a" * 64
    assert item["source"]["scan_page"] == 8
    assert "leaf_1based" not in item["source"]
    assert item["pins"]["image_sha256"] == "b" * 64
    result = GateResult({"invented-1": ("eval_reservation",)}, {})
    counts = Counter()
    retained = row_with_tags(row, result, counts)
    assert retained["tags"] == ["book_level", "eval_reservation", "model:heb_rashi", "region:rashi"]
    assert counts == {"removed:nonpublic": 1, "added:eval_reservation": 1}
    assert row_with_tags(row, GateResult({}, {}), counts) is None


def test_rebuild_writes_only_kept_rows_and_preserves_public_tags(tmp_path):
    pa = pytest.importorskip("pyarrow")
    pq = pytest.importorskip("pyarrow.parquet")
    src, dst = tmp_path / "before.parquet", tmp_path / "after.parquet"
    first = {"id": "printed-line-a", "text": "שורה", "image_sha256": "a" * 64,
             "scan_file": "invented.pdf", "scan_page": 1, "tags": ["region:gemara", "eval_reservation:private"]}
    second = {**first, "id": "printed-line-b", "scan_page": 2, "tags": ["book_level"]}
    pq.write_table(pa.Table.from_pylist([first, second]), src)

    class Gate:
        def run(self, units):
            assert [u["source"]["scan_page"] for u in units] == [1, 2]
            return GateResult({"printed-line-a": ("eval_reservation",)}, {"kept": 1})

    summary = rebuild_shard(src, dst, sha(src), Gate())
    assert pq.read_table(dst).to_pylist() == [{**first, "tags": ["eval_reservation", "region:gemara"]}]
    assert summary["before"] == 2
    assert summary["after"] == 1
    assert summary["sha256"] == sha(dst)
    assert summary["tag_diff"] == {"book_level": -1, "eval_reservation": 1}
    assert summary["nonpublic_tags_removed"] == 1


@pytest.mark.parametrize("page", [{"scan_page": 6}, {"scan_page": "7"}, {"source_pdf_ordinal": 6}, {"page": "7"}])
def test_line_pair_preserves_page_fields_without_guessing_their_base(page):
    row = {"id": "invented", "text": "דוגמה", "scan_id": "scanx",
           "source_file_digest": "d" * 64, "image_sha256": "c" * 64, **page}
    source = unit(row)["source"]
    assert source["scan_id"] == "scanx"
    assert source["source_pdf_sha256"] == "d" * 64
    assert {k: source[k] for k in page} == page
    assert "leaf_1based" not in source


@pytest.fixture(scope="module")
def eval_gate_code():
    """Restrict integration tests to the pinned code and invented input rows."""
    root = os.environ.get("HTEXT_EVAL_GATE_SCRIPTS")
    if not root:
        pytest.skip("HTEXT_EVAL_GATE_SCRIPTS requires the pinned eval gate scripts")
    script = Path(root) / "train_clean.py"
    assert sha(script) == "b660e53d1132484df372ced70687f3f015368a09172498d309a2c566960468eb"
    return runpy.run_path(str(script))


def read_gate_unit(eval_gate_code, path, row):
    path.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
    _, rows = eval_gate_code["read_units"](path, sha(path), "train")["train"]
    result, = rows
    return result


@pytest.mark.parametrize(("identity", "match"), [
    ({"page_id": "invented-page"}, "registered_item"),
    ({"image_sha256": "c" * 64}, "image_sha256"),
    ({"source_id": "scanx", "leaf_1based": 7}, "physical_page"),
])
def test_raw_unit_top_level_identities_reach_the_pinned_gate(eval_gate_code, tmp_path, identity, match):
    protected = eval_gate_code["ProtectedSources"](items=["invented-page"], images=["c" * 64], pages=[("scanx", 7)])
    raw = {"id": "invented", "lines": [{"id": "label", "text": "דוגמה"}], **identity}
    assert protected.pixel_hits(read_gate_unit(eval_gate_code, tmp_path / "units.jsonl", raw)) == [match]


@pytest.mark.parametrize(("identity", "match"), [
    ({"page_id": "invented-page", "scan_id": "other"}, "registered_item"),
    ({"scan_id": "other", "parent_raster_sha256": "b" * 64}, "image_sha256"),
    ({"scan_id": "scanx", "scan_page": 6}, "physical_page"),
    ({"scan_id": "scanx:section", "scan_page": "7"}, "physical_page"),
    ({"scan_digest": "d" * 64, "scan_page": "7"}, "physical_page"),
    ({"source_file_digest": "d" * 64, "page": "7"}, "physical_page"),
    ({"source_pdf_sha256": "d" * 64, "source_pdf_ordinal": 6}, "physical_page"),
    ({"scan_id": "scanx", "leaf_1based": "7", "scan_page": 8}, "physical_page"),
    ({"scan_id": "scanx", "scan_page": 8}, None),
    ({"scan_id": "scanx", "leaf_1based": 6, "scan_page": "7"}, None),
    ({"scan_id": "other", "scan_page": "7"}, None),
    ({"scan_id": "other", "scan_page": "7", "parent_pdf_sha256": "d" * 64}, "physical_page"),
])
def test_line_pair_adapter_reaches_the_pinned_gate(eval_gate_code, tmp_path, identity, match):
    protected = eval_gate_code["ProtectedSources"](items=["invented-page"], images=["b" * 64],
                                                    pages=[("scanx", 7), ("d" * 64, 7)])
    packer_row = {"id": "invented", "text": "דוגמה", "image_sha256": "a" * 64, **identity}
    assert protected.pixel_hits(read_gate_unit(eval_gate_code, tmp_path / "units.jsonl", unit(packer_row))) == (
        [match] if match else []
    )
