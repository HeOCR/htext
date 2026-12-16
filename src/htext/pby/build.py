"""Build the PBY corpus variants, indexes, exclusion list and corpus card."""

from __future__ import annotations

import gzip
import hashlib
import json
import random
import statistics
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable, Sequence

from htext import __version__
from htext.hebrew import nfc, strip_marks
from htext.leakage import Protected, sha256_text
from htext import source_gate
from htext.release import Credit, ReleaseGuard, release_fields
from htext.reservations import Reservations
from htext import rights_hold
from htext.training_gate import TrainingGate, record_source_check
from htext.pby import PBY_ATTRIBUTION, PBY_CREDIT, PBY_DUMP_COMMIT, PBY_DUMP_VERSION, PBY_LICENCE, PBY_REPOSITORY, PBY_URL
from htext.pby import rulings
from htext.pby.catalogue import Work, read_catalogue
from htext.pby.rights import RIGHTS_SCHEMA, Creators, rights_record
from htext.pby.text import (
    DEFAULT_NIQQUD_THRESHOLD,
    MAX_LINE_CHARS,
    VERSE_GENRES,
    AlignmentError,
    LengthSampler,
    choose_segment,
    line_rejection,
    source_lines,
    word_spans,
)

# S15a §7.5: start with these genres; reference and lexicon entries are left
# out, and drama is not on the list.
V1_GENRES = ("prose", "article", "memoir", "letters", "fables", "poetry")
# v2 (sources plan): reference and drama were reviewed by sample and read as
# ordinary prose and dialogue; lexicon entries (2 works) stay out.
DEFAULT_GENRES = V1_GENRES + ("reference", "drama")
# Long works (the largest has tens of thousands of lines) would otherwise
# dominate; a cap keeps the corpus spread across works.
V1_MAX_LINES_PER_WORK = 200
# v2: no build-time cap. The cap dropped 7.7M v1 segments; a per-work share is
# a mix-time choice for hocrsyngen, and the line index keeps pby_work_id for it.
DEFAULT_MAX_LINES_PER_WORK: int | None = None
DEFAULT_CORPUS_VERSION = "v2"
VARIANTS = ("il", "il_us")
SUBSETS = ("plain", "niqqud")
LINE_INDEX_SCHEMA = "pby_line_index.v1"
EXCLUSION_SCHEMA = "pby_excluded_works.v1"
CARD_SCHEMA = "pby_corpus_card.v1"
LINE_INDEX_FILE = "pby_line_index.v1.jsonl.gz"
RIGHTS_INDEX_FILE = "pby_rights_index.v1.jsonl.gz"
# S10b length profile targets (S15a §7.3).
PROFILE_TARGETS = {
    "max_chars": MAX_LINE_CHARS,
    "share_31_55": (0.18, 0.35),
    "min_share_36_47": 0.10,
    "median": (18, 30),
}


@dataclass
class BuildConfig:
    dump: Path
    creators: Path
    leakage_fixtures: Sequence[Path]
    output: Path
    length_profile: Sequence[int]
    length_profile_source: str
    # Optional local exposure tags. An official build uses training_gate.
    reservations: Sequence[Path] = ()
    training_gate: TrainingGate | None = None
    # htext's copy of the current rights hold list (htext.rights_hold); None applies none (tests only).
    rights_hold: Path | None = rights_hold.DEFAULT_PATH
    # Owner rulings: works whose only bar was a later edition's year (htext.pby.rulings); None applies none.
    rulings: Path | None = rulings.DEFAULT_PATH
    # A delta build: only these catalogue works are read and gated; None reads them all.
    only_works: frozenset[int] | None = None
    # Lines files of earlier releases: a line whose plain form is in one of them is dropped.
    dedup_against: Sequence[Path] = ()
    as_of: int = 2026
    seed: int = 15
    niqqud_threshold: float = DEFAULT_NIQQUD_THRESHOLD
    genres: Sequence[str] = DEFAULT_GENRES
    max_lines_per_work: int | None = None
    # Names the corpus files (pby_lines_<variant>_<subset>_<version>.txt).
    corpus_version: str = "v1"
    screen_terms: Sequence[str] = ()
    screen_terms_source: str | None = None
    # A fit function returns a failure reason or None; None skips the check.
    fit: Callable[[str], str | None] | None = None
    allow_maqaf: bool = False
    fit_provenance: dict[str, Any] = field(default_factory=dict)


@dataclass
class CorpusLine:
    text: str
    subset: str
    work_id: int
    genre: str
    period: int | None
    pd_us: bool
    density: float


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _period(record: dict[str, Any]) -> int | None:
    years = [row["death_year"] for row in (*record["authors"], *record["translators"]) if row["death_year"] is not None]
    return max(years) // 10 * 10 if years else None


def length_profile(lengths: Sequence[int]) -> dict[str, Any]:
    if not lengths:
        return {"lines": 0}
    count = len(lengths)
    return {
        "lines": count,
        "max_chars": max(lengths),
        "median": statistics.median(lengths),
        "share_31_55": round(sum(31 <= n <= 55 for n in lengths) / count, 4),
        "share_36_47": round(sum(36 <= n <= 47 for n in lengths) / count, 4),
    }


def profile_passes(profile: dict[str, Any]) -> dict[str, bool]:
    if not profile.get("lines"):
        return {}
    low, high = PROFILE_TARGETS["share_31_55"]
    median_low, median_high = PROFILE_TARGETS["median"]
    return {
        "max_chars": profile["max_chars"] <= PROFILE_TARGETS["max_chars"],
        "share_31_55": low <= profile["share_31_55"] <= high,
        "share_36_47": profile["share_36_47"] >= PROFILE_TARGETS["min_share_36_47"],
        "median": median_low <= profile["median"] <= median_high,
    }


# A lone token PBY uses for a verse break inside a running line.
VERSE_BREAK_MARKS = frozenset({"/", "//"})


def _work_lines(
    work: Work,
    record: dict[str, Any],
    config: BuildConfig,
    protected: Protected,
    seen: set[str],
    stats: Counter,
) -> list[CorpusLine]:
    stem = work.stem
    try:
        pointed_text = (config.dump / "txt" / f"{stem}.txt").read_text(encoding="utf-8")
        plain_text = (config.dump / "txt_stripped" / f"{stem}.txt").read_text(encoding="utf-8")
    except FileNotFoundError:
        stats["works_dropped:missing_file"] += 1
        return []
    try:
        lines = source_lines(pointed_text, plain_text)
    except AlignmentError as error:
        stats["works_dropped:" + ("misaligned" if "lines vs" in str(error) else "footnote_gap")] += 1
        return []
    sampler = LengthSampler(config.length_profile, seed=f"{config.seed}:{work.work_id}")
    verse = work.genre in VERSE_GENRES
    period = _period(record)
    out: list[CorpusLine] = []
    for line in lines:
        stats["source_lines"] += 1
        reason = line_rejection(line)
        if reason:
            stats[f"source_lines_dropped:{reason}"] += 1
            continue
        plain_words = line.plain.split()
        pointed_words = line.pointed.split()
        if len(pointed_words) != len(plain_words):
            stats["source_lines_plain_only:word_mismatch"] += 1
            pointed_words = []
        # PBY marks a verse break inside a running line with a lone "/"; print never shows it, so it ends a line.
        breaks = [index for index, word in enumerate(plain_words) if word in VERSE_BREAK_MARKS]
        if breaks:
            stats["source_lines_split:verse_break_mark"] += 1
            if pointed_words and any(pointed_words[index] not in VERSE_BREAK_MARKS for index in breaks):
                stats["source_lines_plain_only:word_mismatch"] += 1
                pointed_words = []
        bounds = [-1, *breaks, len(plain_words)]
        for chunk_start, chunk_end in ((left + 1, right) for left, right in zip(bounds, bounds[1:])):
            chunk_plain = plain_words[chunk_start:chunk_end]
            chunk_pointed = pointed_words[chunk_start:chunk_end] if pointed_words else []
            out.extend(_segments(chunk_plain, chunk_pointed, work, record, config, protected, seen, stats, sampler, verse, period))
    return _cap_and_fit(out, work, config, stats)


def _segments(
    plain_words: list[str],
    pointed_words: list[str],
    work: Work,
    record: dict[str, Any],
    config: BuildConfig,
    protected: Protected,
    seen: set[str],
    stats: Counter,
    sampler: LengthSampler,
    verse: bool,
    period: int | None,
) -> list[CorpusLine]:
    out: list[CorpusLine] = []
    if not plain_words:
        return out
    for start, end in word_spans(plain_words, verse=verse, targets=sampler):
        stats["segments"] += 1
        pointed = " ".join(pointed_words[start:end]) if pointed_words else None
        segment, why = choose_segment(
            pointed, " ".join(plain_words[start:end]), threshold=config.niqqud_threshold, allow_maqaf=config.allow_maqaf
        )
        if segment is None:
            stats[f"segments_dropped:{why}"] += 1
            continue
        if pointed is not None:
            stats[f"density_bin:{min(int(segment.density * 10), 9)}"] += 1
        leak = protected.leak(segment.text, segment.plain_form) if config.training_gate is None else None
        if leak:
            stats[f"segments_dropped:leak_{leak}"] += 1
            continue
        if config.screen_terms and any(term in segment.plain_form for term in config.screen_terms):
            stats["segments_dropped:content_screen"] += 1
            continue
        key = nfc(segment.plain_form)
        if key in seen:
            stats["segments_dropped:duplicate"] += 1
            continue
        seen.add(key)
        out.append(
            CorpusLine(
                text=segment.text,
                subset=segment.subset,
                work_id=work.work_id,
                genre=work.genre,
                period=period,
                pd_us=record["pd_us"] is True,
                density=segment.density,
            )
        )
    return out


def _cap_and_fit(out: list[CorpusLine], work: Work, config: BuildConfig, stats: Counter) -> list[CorpusLine]:
    if config.max_lines_per_work is not None and len(out) > config.max_lines_per_work:
        stats["segments_dropped:per_work_cap"] += len(out) - config.max_lines_per_work
        keep = sorted(random.Random(f"{config.seed}:cap:{work.work_id}").sample(range(len(out)), config.max_lines_per_work))
        out = [out[index] for index in keep]
    if config.fit is not None:
        fitted = []
        for corpus_line in out:
            failure = config.fit(corpus_line.text)
            if failure:
                stats[f"segments_dropped:fit:{failure}"] += 1
            else:
                fitted.append(corpus_line)
        out = fitted
    return out


def _write_lines(path: Path, lines: Iterable[str]) -> int:
    count = 0
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for line in lines:
            handle.write(line + "\n")
            count += 1
    return count


def _write_jsonl_gz(path: Path, rows: Iterable[dict[str, Any]], *, compact: bool = False) -> None:
    """Write gzipped JSONL with a fixed header (no name, mtime 0), so equal rows give equal bytes."""

    separators = (",", ":") if compact else (", ", ": ")
    with path.open("wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, compresslevel=9, mtime=0) as handle:
        for row in rows:
            handle.write((json.dumps(row, ensure_ascii=False, sort_keys=True, separators=separators) + "\n").encode("utf-8"))


def _line_key(text: str) -> str:
    return nfc(strip_marks(text))


def _drop_released(corpus: list["CorpusLine"], paths: Sequence[Path], stats: Counter) -> list["CorpusLine"]:
    """Drop lines already released: the files are streamed against this build's (small) set of keys."""
    keys = {_line_key(line.text) for line in corpus}
    found: set[str] = set()
    for path in paths:
        with Path(path).open(encoding="utf-8") as stream:
            for raw in stream:
                key = _line_key(raw.rstrip("\n"))
                if key in keys:
                    found.add(key)
    kept = [line for line in corpus if _line_key(line.text) not in found]
    stats["segments_dropped:in_other_htext_release"] += len(corpus) - len(kept)
    return kept


def corpus_file_name(variant: str, subset: str, version: str = "v1") -> str:
    return f"pby_lines_{variant}_{subset}_{version}.txt"


def training_units(dump: Path, works: Iterable[Work]) -> Iterable[dict]:
    for work in works:
        yield {
            "id": f"pby:{work.work_id}",
            "lines": [],
            "source": {"pby_work_id": work.work_id, "source_address": f"{PBY_URL}/read/{work.work_id}"},
            "pins": {f"{folder}_sha256": _sha256_file(path)
                     for folder in ("txt", "txt_stripped")
                     if (path := dump / folder / f"{work.stem}.txt").is_file()},
        }


def build(config: BuildConfig, *, progress: Callable[[str], None] | None = None) -> dict[str, Any]:
    config.output.mkdir(parents=True, exist_ok=True)
    works = read_catalogue(config.dump / "pseudocatalogue.csv")
    if config.only_works is not None:
        missing = config.only_works - {work.work_id for work in works}
        if missing:
            raise ValueError(f"only_works not in the catalogue: {sorted(missing)}")
        works = [work for work in works if work.work_id in config.only_works]
    creators = Creators.load(config.creators)
    released = rulings.later_edition_works(config.rulings) if config.rulings is not None else frozenset()
    protected = Protected.load(config.leakage_fixtures) if config.training_gate is None else Protected()
    reservations = Reservations.load(config.reservations)
    records = {work.work_id: rights_record(work, creators, as_of=config.as_of, later_edition_released=released)
               for work in works}
    # Decision 0022: every entry carries its licence, release and credit; the
    # guard admits only htext-cc0 entries into this build.
    fields = release_fields(source_licence=PBY_LICENCE, credit=Credit(PBY_CREDIT, PBY_URL))
    for record in records.values():
        record.update(fields)
    guard = ReleaseGuard(fields["htext_release"])
    stats: Counter = Counter()
    if config.training_gate is not None:
        source_gate.receipt_beside(config.output).unlink(missing_ok=True)
    seen: set[str] = set()
    corpus: list[CorpusLine] = []
    genres = set(config.genres)
    gate = config.training_gate.run(training_units(config.dump, works)) if config.training_gate else None
    held = rights_hold.held_pby_works(config.rights_hold) if config.rights_hold is not None else frozenset()
    tags_by_work: dict[int, tuple[str, ...]] = {}
    for number, work in enumerate(works, 1):
        record = records[work.work_id]
        if gate is not None and f"pby:{work.work_id}" not in gate.kept:
            stats["works_skipped:train_gate"] += 1
            continue
        if work.work_id in held:
            stats["works_skipped:rights_hold"] += 1
            continue
        tags = set(reservations.tags("pby", work.work_id))
        if gate is not None:
            tags.update(gate.kept[f"pby:{work.work_id}"])
        tags_by_work[work.work_id] = tuple(sorted(tags))
        record["tags"] = list(tags_by_work[work.work_id])
        if work.genre not in genres:
            stats["works_skipped:genre"] += 1
            continue
        if not record["pd_israel"]:
            stats["works_skipped:not_pd_israel"] += 1
            continue
        stats["works_read"] += 1
        lines = _work_lines(work, record, config, protected, seen, stats)
        if lines:
            stats["works_with_lines"] += 1
        corpus.extend(lines)
        if progress and number % 2000 == 0:
            progress(f"{number}/{len(works)} works, {len(corpus)} lines")

    if config.dedup_against:
        corpus = _drop_released(corpus, config.dedup_against, stats)

    output = config.output
    files: dict[str, dict[str, Any]] = {}
    for variant in VARIANTS:
        for subset in SUBSETS:
            selected = [line for line in corpus if line.subset == subset and (variant == "il" or line.pd_us)]
            name = corpus_file_name(variant, subset, config.corpus_version)
            _write_lines(output / name, (line.text for line in selected))
            tags = Counter(tag for line in selected for tag in tags_by_work[line.work_id])
            lengths = [len(line.text) if subset == "plain" else len(strip_marks(line.text)) for line in selected]
            profile = length_profile(lengths)
            files[name] = {
                "variant": variant,
                "subset": subset,
                "lines": len(selected),
                "works": len({line.work_id for line in selected}),
                "sha256": _sha256_file(output / name),
                "bytes": (output / name).stat().st_size,
                "length_profile": profile,
                "length_profile_passes": profile_passes(profile),
                "genres": dict(sorted(Counter(line.genre for line in selected).items())),
                "tags": dict(sorted(tags.items())),
            }

    _write_jsonl_gz(
        output / LINE_INDEX_FILE,
        (
            {
                "sha256": sha256_text(line.text),
                "pby_work_id": line.work_id,
                "subset": line.subset,
                "genre": line.genre,
                "period": line.period,
                "il_us": line.pd_us,
                "tags": list(tags_by_work[line.work_id]),
            }
            for line in corpus
        ),
        compact=True,
    )
    corpus_work_ids = sorted({line.work_id for line in corpus})
    guard.admit_all(records[work_id] for work_id in corpus_work_ids)
    # A work's release says where its lines are. A work with no line in this
    # build (not public domain in Israel, reserved, another genre, or every
    # line dropped) is in no release, whatever its source licence.
    in_corpus = set(corpus_work_ids)
    for work_id, record in records.items():
        if work_id not in in_corpus:
            record["htext_release"] = None
    _write_jsonl_gz(output / RIGHTS_INDEX_FILE, (records[work.work_id] for work in works if work.work_id in tags_by_work))
    if gate is None:  # historical local output only; never place a list in a gate-built release
        exclusion = {
            "schema": EXCLUSION_SCHEMA,
            "note": "Every PBY work with at least one line in any variant of this build. Exclude these works from real-scan evaluation sets.",
            "as_of": config.as_of,
            "pby_dump_commit": PBY_DUMP_COMMIT,
            "corpus_sha256": {name: info["sha256"] for name, info in files.items()},
            "works": [
                {
                    "pby_work_id": work_id,
                    "title": records[work_id]["title"],
                    "author_qids": [row["wikidata_qid"] for row in records[work_id]["authors"]],
                    "translator_qids": [row["wikidata_qid"] for row in records[work_id]["translators"]],
                }
                for work_id in corpus_work_ids
            ],
        }
        (output / "pby_excluded_works.v1.json").write_text(json.dumps(exclusion, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    card = _card(config, records, files, stats, corpus_work_ids, guard)
    card[source_gate.FIELD] = source_gate.status()
    if gate is not None:
        card["training_gate"] = gate.summary
        card[source_gate.FIELD] = record_source_check(output, gate.summary)
        card["schemas"].pop("excluded_works")
        card["inputs"]["leakage_fixtures"] = []
    (output / "corpus_card.json").write_text(json.dumps(card, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output / "CORPUS_CARD.md").write_text(render_card(card), encoding="utf-8")

    names = sorted(path.name for path in output.iterdir() if path.is_file() and path.name != "SHA256SUMS")
    (output / "SHA256SUMS").write_text("".join(f"{_sha256_file(output / name)}  {name}\n" for name in names), encoding="utf-8")
    return card


def _card(
    config: BuildConfig,
    records: dict[int, dict[str, Any]],
    files: dict[str, dict[str, Any]],
    stats: Counter,
    corpus_work_ids: list[int],
    guard: ReleaseGuard,
) -> dict[str, Any]:
    rights = list(records.values())
    density_bins = {f"{bin_ / 10:.1f}-{(bin_ + 1) / 10:.1f}": stats.get(f"density_bin:{bin_}", 0) for bin_ in range(10)}
    return {
        "schema": CARD_SCHEMA,
        "name": "PBY public-domain Hebrew lines",
        "builder": {"package": "htext", "version": __version__},
        "attribution": PBY_ATTRIBUTION,
        "credit": {"text": PBY_CREDIT, "url": PBY_URL},
        "licence": {
            "outputs": "CC0-1.0",
            "source": "Public domain (public_domain_dump LICENSE); PBY requests credit, which this card gives",
        },
        "text_rights": "third_party_public_domain",
        "htext_release": guard.release,
        "release": guard.summary(),
        "text_quality": "transcription",
        "schemas": {
            "rights_index": RIGHTS_SCHEMA,
            "line_index": LINE_INDEX_SCHEMA,
            "excluded_works": EXCLUSION_SCHEMA,
        },
        "source": {
            "repository": PBY_REPOSITORY,
            "commit": PBY_DUMP_COMMIT,
            "version": PBY_DUMP_VERSION,
            "catalogue_rows": len(rights),
        },
        "inputs": {
            "creators_json_sha256": _sha256_file(config.creators),
            "leakage_fixtures": Protected.load(config.leakage_fixtures).sources if config.training_gate is None else [],
            "eval_reservations": Reservations.load(config.reservations).card(),
            "length_profile_source": config.length_profile_source,
            "rights_hold": (
                {"version": rights_hold.version(config.rights_hold), "sha256": _sha256_file(config.rights_hold),
                 "works": len(rights_hold.held_pby_works(config.rights_hold))}
                if config.rights_hold is not None else None
            ),
            "rulings": (
                {"file": config.rulings.name, "sha256": _sha256_file(config.rulings),
                 "later_edition_released": sorted(rulings.later_edition_works(config.rulings))}
                if config.rulings is not None else None
            ),
            "only_works": sorted(config.only_works) if config.only_works is not None else None,
            "dedup_against": [{"file": Path(path).name, "sha256": _sha256_file(Path(path))} for path in config.dedup_against],
            "fit_check": config.fit_provenance if config.fit is not None else {"ran": False},
        },
        "corpus_version": config.corpus_version,
        "parameters": {
            "as_of": config.as_of,
            "seed": config.seed,
            "niqqud_threshold": config.niqqud_threshold,
            "genres": list(config.genres),
            "max_lines_per_work": config.max_lines_per_work,
            "max_line_chars": MAX_LINE_CHARS,
            "maqaf_allowed": config.allow_maqaf,
            "content_screen": {
                "terms": len(config.screen_terms),
                "source": config.screen_terms_source,
            },
        },
        "rights": {
            "pd_israel": dict(sorted(Counter(row["pd_israel_basis"] for row in rights).items())),
            "pd_us": dict(sorted(Counter(row["pd_us_basis"] for row in rights).items())),
            "source_edition_year_parsed": sum(row["source_edition_year"] is not None for row in rights),
            "works_in_corpus": len(corpus_work_ids),
            "works_in_il_us": len({work_id for work_id in corpus_work_ids if records[work_id]["pd_us"] is True}),
            "creators_in_term": _creators_in_term(rights, config.as_of, set(corpus_work_ids)),
        },
        "files": files,
        "pipeline": dict(sorted(stats.items())),
        "niqqud_density_histogram": density_bins,
        "length_profile_targets": {key: list(value) if isinstance(value, tuple) else value for key, value in PROFILE_TARGETS.items()},
    }


def _creators_in_term(rights: list[dict[str, Any]], as_of: int, in_corpus: set[int]) -> list[dict[str, Any]]:
    """Creators whose death year keeps their works out: died after ``as_of - 71``."""
    cutoff = as_of - 71
    found: dict[tuple[str, str | None], dict[str, Any]] = {}
    for row in rights:
        for creator in (*row["authors"], *row["translators"]):
            year = creator["death_year"]
            if year is None or year <= cutoff:
                continue
            key = (creator["name"], creator["wikidata_qid"])
            entry = found.setdefault(
                key,
                {
                    "name": creator["name"],
                    "wikidata_qid": creator["wikidata_qid"],
                    "death_year": year,
                    "death_year_source": creator["death_year_source"],
                    "works": set(),
                },
            )
            entry["works"].add(row["pby_work_id"])
    return [
        {**entry, "works": len(entry["works"]), "works_in_corpus": len(entry["works"] & in_corpus)}
        for entry in sorted(found.values(), key=lambda entry: (-len(entry["works"]), entry["name"]))
    ]


def render_card(card: dict[str, Any]) -> str:
    source = card["source"]
    parameters = card["parameters"]
    rights = card["rights"]
    lines = [
        f"# {card['name']}",
        "",
        f"{card['attribution']}.",
        "",
        f"Credit: [{card['credit']['text']}]({card['credit']['url']}).",
        "",
        f"- Source: `{source['repository']}` at `{source['commit']}` (VERSION `{source['version']}`), "
        f"{source['catalogue_rows']} catalogue rows.",
        f"- Rights computed for `as_of` {parameters['as_of']}. `pd_israel` and `pd_us` are this build's reading "
        "of the law, not legal advice; see `pby_rights_index.v1.jsonl.gz`.",
        f"- Outputs are {card['licence']['outputs']}. Source text: {card['licence']['source']}.",
        f"- Release: `{card['release']['release_name']}` ({card['release']['release_licence']}); source licences: "
        + ", ".join(f"`{label}` ({count} works)" for label, count in card["release"]["source_licences"].items())
        + f". Text quality: `{card['text_quality']}`.",
        f"- Builder: `htext` {card['builder']['version']}.",
        "",
        "## Files",
        "",
        "| File | Variant | Subset | Lines | Works | Bytes | sha256 |",
        "| --- | --- | --- | ---: | ---: | ---: | --- |",
    ]
    for name, info in card["files"].items():
        lines.append(
            f"| `{name}` | {info['variant']} | {info['subset']} | {info['lines']} | {info['works']} | {info['bytes']} | `{info['sha256']}` |"
        )
    lines += [
        "",
        "`il`: every line is from a work that is public domain in Israel. `il_us`: also public domain in the US.",
        "`niqqud` lines are pointed (density at or above the threshold); `plain` lines carry no points.",
        "",
        "## Length profile",
        "",
        "Characters per line; niqqud lines are measured without their points.",
        "",
        "| File | Max | Median | 31-55 | 36-47 | Passes |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for name, info in card["files"].items():
        profile = info["length_profile"]
        if not profile.get("lines"):
            continue
        passes = ", ".join(key for key, ok in info["length_profile_passes"].items() if not ok) or "all"
        if passes != "all":
            passes = "fails: " + passes
        lines.append(
            f"| `{name}` | {profile['max_chars']} | {profile['median']} | {profile['share_31_55']:.1%} | {profile['share_36_47']:.1%} | {passes} |"
        )
    targets = card["length_profile_targets"]
    lines += [
        "",
        f"Targets (S10b): at most {targets['max_chars']} characters; {targets['share_31_55'][0]:.0%}-{targets['share_31_55'][1]:.0%} "
        f"of lines at 31-55; at least {targets['min_share_36_47']:.0%} at 36-47; median {targets['median'][0]}-{targets['median'][1]}.",
        "",
        "## Rights",
        "",
        "| `pd_israel_basis` | Works |",
        "| --- | ---: |",
        *(f"| `{basis}` | {count} |" for basis, count in rights["pd_israel"].items()),
        "",
        "| `pd_us_basis` | Works |",
        "| --- | ---: |",
        *(f"| `{basis}` | {count} |" for basis, count in rights["pd_us"].items()),
        "",
        f"Works with lines in this build: {rights['works_in_corpus']} (`il`), {rights['works_in_il_us']} (`il_us`). "
        "Every other work has `htext_release: null` in the rights index: it is in no release.",
        "",
        f"### Creators in term (died after {parameters['as_of'] - 71})",
        "",
        "Their works are `pd_israel: false` (`creator_in_term`) and contribute no line.",
        "",
        "| Creator | Wikidata | Died | Source | Works | Works with lines |",
        "| --- | --- | ---: | --- | ---: | ---: |",
        *(
            f"| {row['name']} | {row['wikidata_qid'] or ''} | {row['death_year']} | `{row['death_year_source'].split(':', 1)[0]}` "
            f"| {row['works']} | {row['works_in_corpus']} |"
            for row in rights.get("creators_in_term", [])
        ),
        "",
        "## Build parameters and checks",
        "",
        f"- Genres: {', '.join(parameters['genres'])}.",
        f"- Niqqud threshold: {parameters['niqqud_threshold']}. Seed: {parameters['seed']}. "
        f"Max lines per work: {parameters['max_lines_per_work']}.",
        f"- Maqaf allowed: {parameters['maqaf_allowed']}.",
        (
            f"- Content screen: {parameters['content_screen']['terms']} terms from `{parameters['content_screen']['source']}`."
            if parameters["content_screen"]["source"]
            else "- Content screen: none applied. No words are filtered by default: HeOCR has to read real historical "
            "text as written. `--screen-terms` exists for builds that need a screen."
        ),
        f"- No-loss wrap check: {json.dumps(card['inputs']['fit_check'], ensure_ascii=False)}.",
        f"- Length profile source: {card['inputs']['length_profile_source']}.",
        ("- Eval disposition uses work and source identities from the pinned training gate."
         if "training_gate" in card else
         "- Leakage: no line, and no word 3-gram, is shared with these protected texts (pointed and stripped forms):"),
        *(
            f"  - `{fixture['repository']}` `{fixture['path']}` @ `{fixture['commit'][:12]}`"
            + (f", file sha256 `{fixture['sha256'][:12]}`" if fixture.get("sha256") else "")
            for fixture in card["inputs"]["leakage_fixtures"]
        ),
        "- Evaluation exposure is recorded as generic row tags.",
        *([f"- The pinned training gate kept {card['training_gate']['kept']:,} catalogue works and dropped "
           f"{card['training_gate']['dropped']:,} by test identity or rights hold."]
          if "training_gate" in card else ["- The training gate did not run. This build is local only."]),
        "",
        "## Pipeline counts",
        "",
        "| Step | Count |",
        "| --- | ---: |",
        *(f"| `{key}` | {value} |" for key, value in card["pipeline"].items() if not key.startswith("density_bin:")),
        "",
        "## Niqqud density histogram",
        "",
        "Segments that had a pointed form, by the share of Hebrew letters carrying a point.",
        "",
        "| Density | Segments |",
        "| --- | ---: |",
        *(f"| {bin_} | {count} |" for bin_, count in card["niqqud_density_histogram"].items()),
        "",
    ]
    return "\n".join(lines)
