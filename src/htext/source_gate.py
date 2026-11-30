"""Check a build's sources against a list of reserved files.

The list and its matcher are private and are not part of htext. A settings file names both and their expected sha256:

    {"schema": "htext_source_check_config.v1",
     "matcher": {"path": "...", "sha256": "..."},
     "list": {"path": "...", "sha256": "..."}}

``$HTEXT_SOURCE_CHECK`` is the settings file. Relative paths in it are read under ``$HTEXT_RESTRICTED_EVAL``. The
matcher is a Python file defining ``reserved_lines(list_dict, text)``, which returns the matching line numbers.

Two modes:

- **required**, when any of ``$HTEXT_SOURCE_CHECK``, ``$HTEXT_RESTRICTED_EVAL`` or ``$HTEXT_OFFICIAL`` is set. It fails
  closed: a missing or incomplete setting, a missing or changed file, no inputs, an input that cannot be read, a matcher
  error or any match stops the build. Everything HeOCR runs and publishes uses this mode.
- **unchecked**, when none is set, so that anyone can build htext. Every output is marked
  ``"reservation_check": "not run"``, and publishing refuses it.

The matcher sees only file sha256 values and web addresses. Inputs known only by a work id or title cannot match, and
neither can the same text taken from another copy, so each run writes a receipt that names what it could not match.
The receipt goes beside the output directory, never inside it.

``python -m htext.source_gate verify OUTPUT_DIR [OUTPUT_DIR ...]`` exits 1 unless every output is marked checked in
both its receipt and its card or manifest. Run it before publishing a build.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import os
import re
import sys
import types
from collections.abc import Iterable, Sequence
from pathlib import Path

CONFIG_ENV = "HTEXT_SOURCE_CHECK"
ROOT_ENV = "HTEXT_RESTRICTED_EVAL"
OFFICIAL_ENV = "HTEXT_OFFICIAL"
CONFIG_SCHEMA = "htext_source_check_config.v1"
FIELD = "reservation_check"
CHECKED, NOT_RUN = "checked", "not run"
#: The card or manifest each kind of build output carries.
OUTPUT_RECORDS = ("corpus_card.json", "manifest.json", "summary.json", "report.json")
_MATCHABLE = re.compile(r"(?<![0-9a-fA-F])[0-9a-fA-F]{64}(?![0-9a-fA-F])|https?:(?://|\\/\\/)")
_status = NOT_RUN


class SourceGateError(SystemExit):
    """The build or publication must stop."""


def required() -> bool:
    return any(os.environ.get(name) for name in (CONFIG_ENV, ROOT_ENV, OFFICIAL_ENV))


def status() -> str:
    """What builders write into their card or manifest: ``checked`` only after the last :func:`check` passed."""
    return _status


def reset() -> None:
    global _status
    _status = NOT_RUN


def _settings() -> dict[str, tuple[Path, str]]:
    value = os.environ.get(CONFIG_ENV, "")
    if not value:
        raise SourceGateError(f"source check: required, but ${CONFIG_ENV} (the settings file) is not set; build stopped")
    try:
        config = json.loads(Path(value).read_text(encoding="utf-8"))
        if config["schema"] != CONFIG_SCHEMA:
            raise ValueError("unknown schema")
        out = {}
        for key in ("matcher", "list"):
            path, digest = Path(config[key]["path"]), config[key]["sha256"]
            if not path.is_absolute():
                path = Path(os.environ[ROOT_ENV]) / path
            out[key] = (path, digest)
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise SourceGateError(f"source check: the settings file is unusable ({type(error).__name__}: {error}); build stopped") from error
    return out


def _pinned(path: Path, digest: str, what: str) -> bytes:
    if not path.is_file():
        raise SourceGateError(f"source check: the {what} file named in the settings is missing; build stopped")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise SourceGateError(f"source check: the {what} file does not have its expected sha256; build stopped")
    return data


def _load():
    settings = _settings()
    code = _pinned(*settings["matcher"], "matcher")
    listing = _pinned(*settings["list"], "list")
    module = types.ModuleType("htext_source_matcher")
    exec(compile(code, str(settings["matcher"][0]), "exec"), module.__dict__)  # the bytes whose sha256 was checked
    pins = {key: digest for key, (_, digest) in settings.items()}
    return module.reserved_lines, json.loads(listing), pins


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write(receipt: Path | None, record: dict) -> None:
    if receipt is not None:
        receipt.parent.mkdir(parents=True, exist_ok=True)
        receipt.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def check(
    manifests: Iterable[Path] = (),
    files: Iterable[Path] = (),
    *,
    receipt: Path | None = None,
    unmatchable: Sequence[str] = (),
) -> dict:
    """Check source lists (``manifests``, read as text; ``.gz`` is unpacked) and source ``files`` (by their sha256).

    ``unmatchable`` names inputs known only by an id or title. A manifest with no sha256 and no address is recorded
    as unmatchable too. In required mode it raises :class:`SourceGateError` unless everything given is clean. In
    unchecked mode it checks nothing and records ``not run``.
    """
    global _status
    _status = NOT_RUN
    manifests, files = [Path(p) for p in manifests if p], [Path(p) for p in files if p]
    if receipt is not None:
        receipt.unlink(missing_ok=True)  # never leave an earlier run's verdict beside this output
    if not required():
        record = {FIELD: NOT_RUN}
        _write(receipt, record)
        print("source check: not run; outputs are marked unchecked and cannot be published", file=sys.stderr)
        return record
    if not manifests and not files and not unmatchable:
        raise SourceGateError("source check: no inputs given; build stopped")
    reserved_lines, listing, pins = _load()
    record = {FIELD: CHECKED, "pins": pins, "manifests": [], "files_hashed": len(files), "unmatchable": list(unmatchable)}
    hits: list[str] = []
    try:
        for path in manifests:
            data = path.read_bytes()
            text = (gzip.decompress(data) if path.suffix == ".gz" else data).decode("utf-8")
            found = reserved_lines(listing, text)
            if found:
                hits.append(f"{path.name}: lines {found[:20]}")
            if not _MATCHABLE.search(text):
                record["unmatchable"].append(f"{path.name}: no file sha256 or web address in it")
            record["manifests"].append({"name": path.name, "sha256": hashlib.sha256(data).hexdigest()})
        for path in files:
            if reserved_lines(listing, _file_sha256(path)):
                hits.append(f"{path.name}: its sha256 is reserved")
    except SourceGateError:
        raise
    except Exception as error:
        raise SourceGateError(f"source check: could not check every input ({type(error).__name__}: {error}); build stopped") from error
    if hits:
        raise SourceGateError("source check: reserved source; drop the whole document. " + "; ".join(hits))
    _write(receipt, record)
    _status = CHECKED
    for note in record["unmatchable"]:
        print(f"source check: cannot match {note}", file=sys.stderr)
    return record


def _field(path: Path) -> str | None:
    try:
        return json.loads(path.read_text(encoding="utf-8")).get(FIELD)
    except (OSError, ValueError, AttributeError):
        return None


def inherit(input_record: Path) -> str:
    """For a step that packages an earlier step's output: that output must be checked too.

    In required mode an unchecked or unmarked input stops the step. Otherwise it makes this output ``not run``.
    """
    global _status
    if _field(input_record) != CHECKED:
        if required():
            raise SourceGateError(f"source check: {input_record} is not marked checked; rebuild it with the check; stopped")
        _status = NOT_RUN
    return _status


def receipt_beside(output: Path) -> Path:
    output = Path(output)
    return output.parent / f"{output.name}.source_check.json"


def unchecked_outputs(outputs: Iterable[Path]) -> list[str]:
    """One finding per output that is not marked checked in its receipt and in every card or manifest it carries."""
    findings = []
    for output in map(Path, outputs):
        records = [output / name for name in OUTPUT_RECORDS if (output / name).is_file()]
        if _field(receipt_beside(output)) != CHECKED:
            findings.append(f"{output}: no receipt marked checked beside it")
        if not records:
            findings.append(f"{output}: no card or manifest in it")
        findings += [f"{path}: not marked checked" for path in records if _field(path) != CHECKED]
    return findings


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) < 2 or argv[0] != "verify":
        print("usage: python -m htext.source_gate verify OUTPUT_DIR [OUTPUT_DIR ...]", file=sys.stderr)
        return 2
    findings = unchecked_outputs(map(Path, argv[1:]))
    for finding in findings:
        print(finding, file=sys.stderr)
    print(f"{len(argv) - 1} output(s) verified, {len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
