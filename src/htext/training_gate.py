"""Use eval's pinned release disposition, with only generic tags leaving the gate directory."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

# restricted-eval rewrote its history on 2026-12-12; 12d8b9ec (#3127) is no longer on main. Re-pinned 2026-12-16 to the
# commit that last changed scripts/decontam (rights hold v12, #3474). Re-pinned 2027-01-01 to the commit that added
# rights hold v14 (#4951), so no build can run against a restricted-eval that predates it.
EVAL_COMMIT = "c1e8afe52539e55f399768a16059a0f82fc7ae08"
PUBLIC_TAGS = frozenset({"eval_reservation", "reservation_retired", "eval_source_overlap", "eval_text_overlap"})
RIGHTS_HOLD = re.compile(r"rights_holds/rights_hold_v(\d+)\.json", re.ASCII)


class TrainingGateError(RuntimeError):
    """The release cannot proceed with missing or inconsistent eval evidence."""


def _sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _tags(values: list[str]) -> set[str]:
    tags = set()
    for value in values:
        kind, _, _ = value.partition(":")
        if kind in {"eval_reservation", "wiki_hold"}:
            tags.add("eval_reservation")
        elif kind == "reservation_retired":
            tags.add(kind)
        elif kind == "source_hit" or value.endswith(":address") or kind.startswith("ph2_test_"):
            tags.add("eval_source_overlap")
        elif kind == "text_hit":
            tags.add("eval_text_overlap")
    return tags


@dataclass
class GateResult:
    kept: dict[str, tuple[str, ...]]
    summary: dict


def _require_gate_ancestor(repo: Path, revision: str | None) -> None:
    if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise TrainingGateError("invalid restricted-eval revision in the training gate")
    if subprocess.run(
        ["git", "-C", str(repo), "merge-base", "--is-ancestor", EVAL_COMMIT, revision],
        capture_output=True,
    ).returncode:
        raise TrainingGateError("restricted-eval revision must be the pinned gate or a descendant")


def current_rights_blob(repo: Path) -> str:
    """Resolve the same latest version of the rights list that eval reads."""
    main = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "origin/main"], text=True).strip()
    _require_gate_ancestor(repo, main)
    entries = subprocess.check_output(
        ["git", "-C", str(repo), "ls-tree", "-z", main, "rights_holds/"], text=True,
    )
    versions = []
    for entry in entries.split("\0"):
        metadata, _, name = entry.partition("\t")
        if match := RIGHTS_HOLD.fullmatch(name):
            mode, kind, blob = metadata.split()
            versions.append((int(match[1]), kind, mode, blob))
    if not versions:
        raise TrainingGateError("current restricted-eval main has no rights hold list")
    _, kind, mode, blob = max(versions, key=lambda entry: entry[0])
    if kind != "blob" or mode not in {"100644", "100755"}:
        raise TrainingGateError("current rights hold list is not a regular file")
    return blob


def _read_ledgers(
    root: Path, ids: list[str], units_sha: str, rights_blob: str, *, repo: Path | None = None,
) -> GateResult:
    """Read the published command's output format. Never return private hit details."""
    receipt = root / "clean.json"
    report = json.loads(receipt.read_bytes())
    if (report.get("schema") != "heocr.clean.exact_clean.v1" or report.get("split") != "train"
            or report.get("mode") != "lines" or report.get("units_sha256") != units_sha
            or report.get("units") != len(ids) or report.get("heldout_images_opened") != 0
            or report.get("rights_hold", {}).get("git_blob") != rights_blob):
        raise TrainingGateError("invalid train gate receipt or rights hold pin")
    if repo is not None:
        _require_gate_ancestor(repo, report["rights_hold"].get("restricted_eval_commit"))

    def ledger(key: str, filename: str):
        path = root / filename
        if _sha(path) != report["ordered_ledgers"].get(key):
            raise TrainingGateError("train gate ledger digest mismatch")
        seen = set()
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                row = json.loads(line)
                ordinal = row.get("ordinal")
                if type(ordinal) is not int or not 1 <= ordinal <= len(ids) or ordinal in seen or row.get("id") != ids[ordinal - 1]:
                    raise TrainingGateError("train gate ledger does not match the submitted rows")
                seen.add(ordinal)
                yield row

    kept = {row["id"]: () for row in ledger("keep", "keep.jsonl")}
    drops = {row["id"] for row in ledger("drop", "drop.jsonl")}
    if (kept.keys() & drops or len(kept) + len(drops) != len(ids)
            or len(kept) != report.get("retained") or len(drops) != report.get("dropped")
            or report.get("verdict") != ("HOLD" if drops else "TRAIN CLEAN")):
        raise TrainingGateError("train gate decisions do not partition the submitted rows")
    counts: Counter[str] = Counter()
    tagged = 0
    for row in ledger("exposure_tags", "exposure-tags.jsonl"):
        tagged += 1
        if row["id"] in kept:
            tags = tuple(sorted(_tags(row["exposure_tags"])))
            kept[row["id"]] = tags
            counts.update(tags)
    if tagged != len(ids):
        raise TrainingGateError("train gate exposure ledger is incomplete")
    return GateResult(kept, {
        "commit": EVAL_COMMIT, "receipt_sha256": _sha(receipt), "rights_hold_git_blob": report["rights_hold"]["git_blob"],
        "input": len(ids), "kept": len(kept), "dropped": len(drops), "tags": dict(sorted(counts.items())),
    })


@dataclass(frozen=True)
class TrainingGate:
    repo: Path
    private_dir: Path

    def run(self, units: Iterable[dict]) -> GateResult:
        repo = self.repo.resolve()
        revision = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
        _require_gate_ancestor(repo, revision)
        unchanged = subprocess.run(["git", "-C", str(repo), "diff", "--quiet", revision, "--", "scripts/decontam"])
        if unchanged.returncode:
            raise TrainingGateError("modified train gate scripts")
        current_rights_blob(repo)
        work = self.private_dir.resolve()
        work.mkdir(parents=True, mode=0o700)
        path = work / "units.jsonl"
        ids = []
        with path.open("x", encoding="utf-8") as stream:
            path.chmod(0o600)
            for unit in units:
                ids.append(unit["id"])
                stream.write(json.dumps(unit, ensure_ascii=False, separators=(",", ":")) + "\n")
        if any(not isinstance(id_, str) or not id_ for id_ in ids) or len(set(ids)) != len(ids):
            raise TrainingGateError("train gate units require unique nonempty string ids")
        units_sha = _sha(path)
        results = work / "output"
        command = [sys.executable, "-I", str(repo / "scripts/decontam/train_clean.py"), "lines",
                   "--units", str(path), "--units-sha", units_sha, "--split", "train", "--out", str(results)]
        with (work / "gate.log").open("xb") as log:
            run = subprocess.run(command, env={**os.environ, "HEOCR_RESTRICTED_EVAL": str(repo)}, stdout=log, stderr=log)
        if run.returncode:
            raise TrainingGateError("eval's train gate stopped; inspect its private log")
        result = _read_ledgers(results / "train", ids, units_sha, current_rights_blob(repo), repo=repo)
        if revision != EVAL_COMMIT:
            result.summary["gate_revision"] = revision
        return result


def record_source_check(output: Path, summary: dict) -> str:
    """Record the verified training disposition in the existing staging check format."""
    from htext import source_gate

    if summary.get("commit") != EVAL_COMMIT or summary.get("kept", 0) + summary.get("dropped", 0) != summary.get("input"):
        raise TrainingGateError("cannot record an unverified training disposition")
    receipt = source_gate.receipt_beside(output)
    receipt.write_text(json.dumps({source_gate.FIELD: source_gate.CHECKED, "training_gate": summary}, indent=2) + "\n",
                       encoding="utf-8")
    return source_gate.CHECKED


def cli_options(parser) -> None:
    parser.add_argument("--train-gate-repo", type=Path,
                        help="restricted-eval checkout at the pinned gate or newer, with current origin/main")
    parser.add_argument("--train-gate-private", type=Path, help="new private gate directory outside release output")


def from_args(args, output: Path, *, required: bool = False) -> TrainingGate | None:
    repo, private_dir = args.train_gate_repo, args.train_gate_private
    if (repo is None) != (private_dir is None) or (required and repo is None):
        raise TrainingGateError("supply both --train-gate-repo and --train-gate-private for an official build")
    if repo is None:
        return None
    out, private = output.resolve(), private_dir.resolve()
    if private.is_relative_to(out) or out.is_relative_to(private):
        raise TrainingGateError("train gate custody and release output must be separate directories")
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise TrainingGateError("use a fresh release output directory for the training gate")
    return TrainingGate(repo, private)
