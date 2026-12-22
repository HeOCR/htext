# htext

Open Hebrew text corpora for HeOCR recognizer training. Each corpus entry
carries its own rights record: `pd_israel` and `pd_us`, each with the
basis it was computed from and the `as_of` year.

The corpora feed the HeOCR synthetic page generator,
[`hocrsyngen`](https://github.com/HeOCR/hocrsyngen), through its
`--text-corpus` option. The generator records each corpus as
`external:sha256:<hex>`, so it needs no change to use one.

## Status

The first corpus is public-domain text from
[Project Ben-Yehuda](https://benyehuda.org) (PBY). The `htext pby build`
command builds it offline, from a pinned checkout of PBY's
`public_domain_dump`. How to build it, what a build writes, and the rights and
line rules are in [`docs/pby_corpus.md`](docs/pby_corpus.md). The design is the
`hocrsyngen` plan
[`docs/pby_public_domain_text_intake_plan.md`](https://github.com/HeOCR/hocrsyngen/blob/main/docs/pby_public_domain_text_intake_plan.md)
(`S15a`), and the maintainer decisions are in
[ADR 0007](https://github.com/HeOCR/hocrsyngen/blob/main/docs/decisions/0007-third-party-public-domain-training-text.md):

1. Outside public-domain text is allowed for training.
2. Public domain in Israel is enough. US status is recorded per entry, so a
   corpus that is also public domain in the US can be built.
3. The share of outside text in a training mix is a hyperparameter.
4. A translation is public domain only if both its author and its translator
   are.

The second corpus is the enacted laws of the first eight Knessets, as
published in Reshumot (section 6 of the Copyright Act, `htext-cc0`). Its text is
the scans' OCR layer, filtered against a lexicon and checked by eye. The current version is `v2`, which also leaves out every line that overlaps HeOCR's evaluation text. How it is
fetched and built, and the published `v1`, are in
[`docs/knesset_laws.md`](docs/knesset_laws.md). The `htext tanakh build` command
builds the Hebrew Bible from the public-domain Westminster Leningrad Codex,
pointed and plain; see [`docs/tanakh.md`](docs/tanakh.md).
The [Knesset plenary v1 card](data/knesset_plenary/v1/CORPUS_CARD.md) covers
K1–8 through 1975 and K13–25. The fetch, privacy gate and build are described in
[`docs/knesset_plenary.md`](docs/knesset_plenary.md).
`htext wikisource build` prepares Hebrew Wikisource text for `htext-by-sa`.
Wikisource v1 contains unproofread transcriptions of three reviewed historical
works, with attribution by page revision. See the [corpus card](data/wikisource/v1/CORPUS_CARD.md),
[attribution notice](data/wikisource/v1/NOTICE.md) and [builder documentation](docs/wikisource.md).

## Downloads

| Corpus | GitHub release | Hugging Face | Zenodo |
| --- | --- | --- | --- |
| Knesset laws | `knesset-laws-v2` | [`HeOCR/htext-knesset-laws`](https://huggingface.co/datasets/HeOCR/htext-knesset-laws) | [10.5281/zenodo.24384730](https://doi.org/10.5281/zenodo.24384730) |
| Knesset plenary | [`knesset-plenary-v1`](https://github.com/HeOCR/htext/releases/tag/knesset-plenary-v1) | [v1](https://huggingface.co/datasets/HeOCR/htext-knesset-plenary/tree/daf44afc2737942acd57f77ea3299a6bc1b5e2e1) | [10.5281/zenodo.24415187](https://doi.org/10.5281/zenodo.24415187) |
| Project Ben-Yehuda | [`pby-v3.3`](https://github.com/HeOCR/htext/releases/tag/pby-v3.3) | [pby-v3.3](https://huggingface.co/datasets/HeOCR/htext-pby/tree/pby-v3.3) | [10.5281/zenodo.24981932](https://doi.org/10.5281/zenodo.24981932) |
| Merged CC0 releases | — | [v1.2](https://huggingface.co/datasets/HeOCR/htext-cc0/tree/v1.2) | [10.5281/zenodo.24888533](https://doi.org/10.5281/zenodo.24888533) |
| Hebrew print line pairs (images and text) | [`hebrew-print-line-pairs-v2-p7.2`](https://github.com/HeOCR/htext/releases/tag/hebrew-print-line-pairs-v2-p7.2) | [v2-p7.2, CC BY-SA 4.0](https://huggingface.co/datasets/HeOCR/hebrew-print-line-pairs/tree/v2-p7.2) | [10.5281/zenodo.24981992](https://doi.org/10.5281/zenodo.24981992) |
| Tanakh | historical build withdrawn | [v1.1](https://huggingface.co/datasets/HeOCR/htext-tanakh/tree/tanakh-v1.1) | [10.5281/zenodo.24398530](https://doi.org/10.5281/zenodo.24398530) |
| Hebrew Wikisource | [`wikisource-v1`](https://github.com/HeOCR/htext/releases/tag/wikisource-v1) | [v1](https://huggingface.co/datasets/HeOCR/htext-wikisource/tree/c2f4310c16d194224458fc9efb17cf9342c875ed) | [10.5281/zenodo.24415189](https://doi.org/10.5281/zenodo.24415189) |
| Hebrew Wikisource B v2 | — | [v2, CC BY-SA 4.0](https://huggingface.co/datasets/HeOCR/htext-wikisource/tree/efcf3e55bedd7a17e6eef7db02afd4c5f6447144/releases/wikisource-v2) | [10.5281/zenodo.24516892](https://doi.org/10.5281/zenodo.24516892) |
| Sefaria historical texts | — | [v1, Public Domain](https://huggingface.co/datasets/HeOCR/htext-sefaria/tree/2572e399c910cbfe6410830cc93360b192c14728) | [10.5281/zenodo.24516961](https://doi.org/10.5281/zenodo.24516961) |
| Hebrew Wikisource B v3 | — | [CC BY-SA 4.0](https://huggingface.co/datasets/HeOCR/htext-wikisource/tree/b7766502d9d297176925da620b01e357ad0f4ec6/releases/wikisource-v3) | [10.5281/zenodo.24521419](https://doi.org/10.5281/zenodo.24521419) |
| Sefaria v2 PD/CC0 | — | [Public Domain or CC0 per edition](https://huggingface.co/datasets/HeOCR/htext-sefaria/tree/a92766c9fb4955b1f9fcb3766430cd5522af7614/releases/sefaria-v2-cc0) | [10.5281/zenodo.24521423](https://doi.org/10.5281/zenodo.24521423) |
| Sefaria v2 CC BY | — | [CC BY 4.0](https://huggingface.co/datasets/HeOCR/htext-sefaria-by/tree/e28fae17d635f72ad6c9a628734252c1ea219e24) | [10.5281/zenodo.24521430](https://doi.org/10.5281/zenodo.24521430) |
| Tsel HaOlam v1 | — | [Public Domain](https://huggingface.co/datasets/HeOCR/htext-tsel-haolam/tree/c95c9a349a1f9a9d1972489c1b1d25b23fc24dbb) | [10.5281/zenodo.24521432](https://doi.org/10.5281/zenodo.24521432) |

PBY v3.3 ships 12,358,292 plain and 1,684,351 pointed Israel rows, plus
the corresponding Israel–United States subsets. The training gate kept
26,427 works. Line pairs v2-p7.2 has 578,674 rows across 34 shards.
Whole-work evaluation reservations are recorded as generic exposure tags.

Corpus cards with counts and checksums are available for
[PBY v3.3](data/pby/v3.3/corpus_card.json),
[line pairs v2-p7.2](data/hebrew-print-line-pairs/v2-p7.2/corpus_card.json),
and [Tanakh v1.1](data/tanakh/v1.1/CORPUS_CARD.md).

**Historical withdrawal, 2026-11-20.** A corrected check found remaining
overlap in the old PBY and Tanakh files. Their GitHub assets were removed and
their GitHub release pages, cards and checksums remain as historical records.
The old Zenodo records [PBY v3](https://doi.org/10.5281/zenodo.24384745) and
[Tanakh v1](https://doi.org/10.5281/zenodo.24384726) remain tombstones.
HeOCR keeps a private, checksum-verified backup.

**Withdrawal after a rights re-check, 2026-12-03.** A few works from Project
Ben-Yehuda did not belong in an open release, or their rights could not be shown.
PBY v1.1, v2.1 and v3.1, the merged CC0 release v1 and the line pairs v2-p1 to
v2-p7 were withdrawn. Their Zenodo records are tombstones, and their cards stay
here as a historical record. The downloads above link to the current releases.

**Line-pair withdrawal, 2026-12-08.** Hebrew print line pairs v2-p7.1 was
withdrawn after the training gate found 859 matching test inputs. Hugging
Face removed the old tag and its data objects. Zenodo restricted the files
and retained the citation. Use
[v2-p7.2 on Hugging Face](https://huggingface.co/datasets/HeOCR/hebrew-print-line-pairs/tree/v2-p7.2)
or [Zenodo](https://doi.org/10.5281/zenodo.24981992).

## Plan

[`docs/sources_plan.md`](docs/sources_plan.md) lists the sources htext will add, their rights basis, estimated
sizes and build order. htext ships three releases split by licence (heocr-engine decision 0022): `htext-cc0`
(public domain, CC0 and §6 official texts; the default), `htext-by` (CC BY) and `htext-by-sa` (CC BY-SA). NC and
ND text is in none of them, and no line crosses releases.

## Rules for this repository

- **No source dumps in git.** Builders read pinned local inputs. Only the
  outputs a corpus card lists are published.
- **No network in tests.** Tests use small synthetic fixtures. Lookups that
  need the network (for example creator death years) run once, offline from
  the build, and their results are committed as pinned, reviewed files.
- **Leakage checks.** Corpus lines must not overlap HeOCR evaluation text.
  Each corpus card says which checks ran.
- **One release per licence** (decision 0022). Every entry records its
  `source_licence` (the source's exact label), the `htext_release` that label
  maps to (`cc0`, `by` or `by-sa`), its `credit` and its `text_quality`
  (`transcription` or `ocr_layer`). `htext.release` holds the label map and
  the guard every corpus writer calls; NC, ND, unknown and unlisted labels are
  refused, and a build admits only entries of its own release.
  [`data/releases.json`](data/releases.json) lists each published corpus
  version and its release. Lines with `text_quality: ocr_layer` never feed
  word lists, lexicons or dawgs.
- **Rights are per entry.** A corpus variant includes an entry only if its
  rights record passes that variant's rule. The rights fields are the
  project's reading of the law, not legal advice.

## Licensing

This repository has two licence scopes:

| Scope | What it covers | Licence |
| --- | --- | --- |
| Code | `src/`, `tests/`, `scripts/`, `.github/`, and build configuration | MIT, see [`LICENSE`](LICENSE) |
| Data | `htext-cc0` processed text, rights and line indexes, exclusion lists, corpus cards and checksums | CC0-1.0, see [`LICENSE-DATA`](LICENSE-DATA) |
| Processed Wikisource text | text for `htext-by-sa`, with NOTICE and per-page attribution in the rights index | CC BY-SA 4.0, see [`docs/wikisource.md`](docs/wikisource.md) |
| Sefaria CC BY text | text for `htext-by`, with source attribution in NOTICE and the edition record | CC BY 4.0 |

The `htext-cc0` source texts are in the public domain or unprotected by law. PBY's own dump licence says
"Public domain". HeOCR's processing, selections and indexes are dedicated to
the public domain under CC0-1.0 too, so the data can be used without
conditions.

**Attribution.** PBY asks for credit but does not require it. HeOCR gives it
anyway, in the form PBY's dump README asks for:

> Credit: [Project Ben-Yehuda volunteers](https://benyehuda.org)

Every PBY corpus card carries this credit with the link, and so should any
dataset or model card that uses a PBY corpus.

## Development

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[test]"
python -m pytest
```

The fit tests (`tests/test_fit.py`) also need `hocrsyngen` and Pillow built
with libraqm. They skip without them. CI runs them in its `fit` job, against
`hocrsyngen` at the pinned commit.
