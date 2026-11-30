# Source check

Some documents are reserved and must not enter a corpus. Every build and packaging command can check its sources
against a private list of reserved file sha256 values and web addresses (`src/htext/source_gate.py`). The list and its
matcher are not part of htext.

## Modes

- **Required:** set when any of `HTEXT_SOURCE_CHECK`, `HTEXT_RESTRICTED_EVAL` or `HTEXT_OFFICIAL` is set. The check
  fails closed. Everything HeOCR runs and publishes is built this way. Packaging also refuses a line-pair build that is
  not marked checked.
- **Unchecked:** none is set. Anyone can build htext this way. Nothing is checked, and the outputs are marked
  `"reservation_check": "not run"`.

## Settings

`HTEXT_SOURCE_CHECK` names a JSON file; relative paths in it are read under `HTEXT_RESTRICTED_EVAL`:

```json
{"schema": "htext_source_check_config.v1",
 "matcher": {"path": "<matcher.py>", "sha256": "<expected sha256>"},
 "list": {"path": "<list.json>", "sha256": "<expected sha256>"}}
```

The matcher defines `reserved_lines(list_dict, text)` and returns the numbers of the matching lines.

## Marks and publishing

Cards and manifests carry `reservation_check`, and `<output>.source_check.json` beside the output directory records
the same. A checked receipt also names the manifests read and what could not be matched; keep it local.

Before publishing a build, run:

```
python -m htext.source_gate verify OUTPUT_DIR [OUTPUT_DIR ...]
```

It exits 1 unless each output is marked `checked` in its receipt and its card or manifest. `htext.public_guard` also
refuses a staged JSON file marked anything but `checked`. Files published before the mark existed carry none.

## Limits

The check matches file sha256 values and web addresses only. It cannot match a work known only by id or title, or the
same text taken from another copy. It is called by the CLI build commands and the line-pair modules; calling a
builder's Python function directly does not run it, and such an output is marked `not run`.
