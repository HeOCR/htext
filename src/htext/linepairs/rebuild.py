"""Build local line-pair candidates from pinned public or recovered Parquet shards."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from htext.linepairs.train_release import RELEASE_TAGS, SOURCE_FIELDS, row_with_tags, unit
from htext.training_gate import TrainingGate, cli_options, from_args


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def training_units(source):
    fields = [name for name in ("id", "text", *SOURCE_FIELDS) if name in source.schema_arrow.names]
    for batch in source.iter_batches(batch_size=1024, columns=fields):
        yield from (unit(row) for row in batch.to_pylist())


def rebuild_shard(src: Path, dst: Path, pin: str, gate: TrainingGate) -> dict:
    import pyarrow as pa
    import pyarrow.parquet as pq

    if sha(src) != pin:
        raise ValueError("line-pair source shard digest mismatch")
    source = pq.ParquetFile(src)
    result = gate.run(training_units(source))
    before: Counter[str] = Counter()
    after: Counter[str] = Counter()
    changes: Counter[str] = Counter()
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".pending")
    fields_out = [field for field in source.schema_arrow if field.name != "tags"]
    tag_field = source.schema_arrow.get_field_index("tags")
    tag_type = pa.list_(pa.string())
    if tag_field < 0:
        fields_out.append(pa.field("tags", tag_type))
    else:
        fields_out.insert(tag_field, pa.field("tags", tag_type))
    schema = pa.schema(fields_out, metadata=source.schema_arrow.metadata)
    with pq.ParquetWriter(tmp, schema, compression="zstd") as out:
        for batch in source.iter_batches(batch_size=1024):
            id_col = batch.column(batch.schema.get_field_index("id")).to_pylist()
            tag_col = batch.schema.get_field_index("tags")
            old_tags = batch.column(tag_col).to_pylist() if tag_col >= 0 else [None] * len(id_col)
            keep, tags = [], []
            for pos, (id_, old) in enumerate(zip(id_col, old_tags, strict=True)):
                before.update(set(old or []) & RELEASE_TAGS)
                row = row_with_tags({"id": id_, "tags": old}, result, changes)
                if row is not None:
                    keep.append(pos)
                    tags.append(row["tags"])
                    after.update(row["tags"])
            if keep:
                selected = pa.Table.from_batches([batch]).take(keep)
                if tag_col >= 0:
                    selected = selected.set_column(tag_col, schema.field(tag_col), pa.array(tags, type=tag_type))
                else:
                    selected = selected.append_column(schema.field("tags"), pa.array(tags, type=tag_type))
                out.write_table(selected.cast(schema))
    if pq.ParquetFile(tmp).metadata.num_rows != result.summary["kept"]:
        raise ValueError("line-pair output row count does not match the gate")
    tmp.replace(dst)
    return {"before": source.metadata.num_rows, "after": result.summary["kept"], "before_sha256": pin, "sha256": sha(dst),
            "before_tags": dict(sorted(before.items())), "after_tags": dict(sorted(after.items())),
            "tag_diff": {tag: after[tag] - before[tag] for tag in sorted(before.keys() | after.keys()) if after[tag] != before[tag]},
            "nonpublic_tags_removed": changes["removed:nonpublic"], "training_gate": result.summary}


def _public_shards(path: Path) -> dict[str, str]:
    """Read the pinned Hub tree inventory. The rebuild only handles public shards."""
    rows = json.loads(path.read_bytes())
    pins = {}
    for row in rows:
        name = row["path"]
        if not re.fullmatch(r"(?:data|v2/[a-z0-9.-]+/public)/train-\d{5}\.parquet", name):
            continue
        digest = row["lfs"]["oid"]
        if name in pins or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError("invalid public shard inventory")
        pins[name] = digest
    if not pins:
        raise ValueError("no public line-pair shards in inventory")
    return pins


def write_manifest(output: Path, version: str, tree: Path, shards: dict) -> None:
    before, after = Counter(), Counter()
    for result in shards.values():
        before.update(result["before_tags"])
        after.update(result["after_tags"])
    manifest = {"version": version, "source_inventory_sha256": sha(tree), "shards": shards,
                "before": sum(s["before"] for s in shards.values()), "after": sum(s["after"] for s in shards.values()),
                "tag_diff": {tag: after[tag] - before[tag] for tag in sorted(before.keys() | after.keys()) if after[tag] != before[tag]}}
    pending = output / "manifest.pending"
    pending.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    pending.replace(output / "manifest.json")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--tree", type=Path, required=True, help="pinned Hugging Face public tree inventory")
    parser.add_argument("--output", type=Path, required=True, help="new local staging directory")
    parser.add_argument("--version", required=True)
    cli_options(parser)
    args = parser.parse_args(argv)
    gate = from_args(args, args.output, required=True)
    pins = _public_shards(args.tree)
    if not all((args.input / name).is_file() for name in pins):
        parser.error("the pinned inventory has missing input shards")
    args.output.mkdir(parents=True)
    gate.private_dir.mkdir(parents=True, exist_ok=False, mode=0o700)
    shards = {}
    for name, pin in sorted(pins.items()):
        result = rebuild_shard(args.input / name, args.output / name, pin,
                               TrainingGate(gate.repo, gate.private_dir / name.replace("/", "_")))
        shards[name] = result
        print(json.dumps({"shard": name, **result}, sort_keys=True), flush=True)
    write_manifest(args.output, args.version, args.tree, shards)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
