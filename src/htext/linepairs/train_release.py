"""Apply the pinned training gate to line-pair rows with their physical lineage."""

from __future__ import annotations

import re
from collections import Counter
from urllib.parse import unquote, urlsplit

from htext.training_gate import PUBLIC_TAGS, GateResult, TrainingGate

RELEASE_TAGS = PUBLIC_TAGS | {
    "validated_page", "transclusion_resolved", "book_level", "pinned_sections", "print_form_rule",
    "ia_pby", "pby", "vilna", "rashi", "standard_square", "ops707", "ops708_709", "ops711_714",
    "ia_pby_editions", "ia_pby_editions_pointed", "vilna_romm_volumes", "historical_press",
    "source:pby", "source:sefaria", "source:wikisource", "columns_rtl2",
    "region:gemara", "region:rashi", "region:tosafot",
    "model:heb", "model:heb_rashi", "model:heb_rashi_fast", "model:heb_rivok",
}

# Narrow source fields: never forward images or OCR output as provenance.
SOURCE_FIELDS = (
    "source_id", "source_pdf_sha256", "scan_file", "scan_url", "scan_digest", "scan_sha1",
    "scan_page", "leaf_1based", "physical_page_id", "parent_page_id", "page_id",
    "parent_image_sha256", "source_image_sha256", "image_sha256", "wikisource_page",
    "wikisource_page_id", "wikisource_url", "wikisource_index", "transcription_id",
    "transcription_sha256", "pby_work_id", "ia_id",
)
SHA256 = re.compile(r"[0-9a-f]{64}")


def unit(row: dict) -> dict:
    source = {name: row[name] for name in SOURCE_FIELDS if row.get(name) is not None}
    url = urlsplit(source.get("scan_url", ""))
    segments = url.path.split("/")
    if url.hostname in ("archive.org", "www.archive.org") and len(segments) > 2 and segments[1] in ("download", "details"):
        source.setdefault("ia_id", unquote(segments[2]))
    if source.get("scan_file"):
        source.setdefault("source_id", source["scan_file"])
    if source.get("ia_id"):
        source.setdefault("source_id", source["ia_id"])
    if type(source.get("scan_page")) is int:
        source.setdefault("leaf_1based", source["scan_page"])
    if SHA256.fullmatch(source.get("scan_digest", "")):
        source.setdefault("source_pdf_sha256", source["scan_digest"])
    if "wikisource_page" in source:
        source.setdefault("page_id", source["wikisource_page"])
    digest = source.get("image_sha256", "")
    if not SHA256.fullmatch(digest) or not (source.get("source_id") or source.get("scan_url")):
        raise ValueError("line pair lacks a crop SHA-256 or source identity")
    return {"id": row["id"], "source": source, "pins": {"image_sha256": digest},
            "lines": [{"id": "label", "text": row["text"]}]}


def row_with_tags(row: dict, gate: GateResult, counts: Counter) -> dict | None:
    tags = gate.kept.get(row["id"])
    if tags is None:
        return None
    old = set(row.get("tags") or [])
    # Project tags are from an allowlist. Never copy private gate payloads or tag values.
    safe_old = old & (RELEASE_TAGS - PUBLIC_TAGS)
    counts["removed:nonpublic"] += len(old - RELEASE_TAGS)
    counts.update(f"added:{tag}" for tag in tags if tag not in old)
    return {**row, "tags": sorted(safe_old | set(tags))}


def apply(rows, gate: TrainingGate | None) -> tuple[list, dict | None]:
    if gate is None:
        return rows, None
    outcome = gate.run(unit(row) for row in rows)
    counts: Counter[str] = Counter()
    kept = [selected for row in rows if (selected := row_with_tags(row, outcome, counts)) is not None]
    return kept, outcome.summary | {"tag_diff": dict(sorted((tag, n) for tag, n in counts.items() if n))}
