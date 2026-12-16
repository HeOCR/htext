# PBY public-domain Hebrew lines

Text from Project Ben-Yehuda (https://benyehuda.org), prepared by Project Ben-Yehuda volunteers.

Credit: [Project Ben-Yehuda volunteers](https://benyehuda.org).

- Source: `projectbenyehuda/public_domain_dump` at `5e4277fead7b565f32cc4b352abd3565023a77d8` (VERSION `2026-03`), 6 catalogue rows.
- Rights computed for `as_of` 2026. `pd_israel` and `pd_us` are this build's reading of the law, not legal advice; see `pby_rights_index.v1.jsonl.gz`.
- Outputs are CC0-1.0. Source text: Public domain (public_domain_dump LICENSE); PBY requests credit, which this card gives.
- Release: `htext-cc0` (CC0-1.0); source licences: `Public Domain` (5 works). Text quality: `transcription`.
- Builder: `htext` 0.1.0.

## Files

| File | Variant | Subset | Lines | Works | Bytes | sha256 |
| --- | --- | --- | ---: | ---: | ---: | --- |
| `pby_lines_il_plain_v3.5.txt` | il | plain | 110 | 4 | 6168 | `516dce06dcee35bf7e3fff850469a54c3edb2b0b0b45ab319440705a5dc576de` |
| `pby_lines_il_niqqud_v3.5.txt` | il | niqqud | 4361 | 5 | 267854 | `c804bf3ad6c7bcd5fa2b0790ce707513f1afe338fc00002c1ed4c10f0237f7c1` |
| `pby_lines_il_us_plain_v3.5.txt` | il_us | plain | 0 | 0 | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `pby_lines_il_us_niqqud_v3.5.txt` | il_us | niqqud | 0 | 0 | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |

`il`: every line is from a work that is public domain in Israel. `il_us`: also public domain in the US.
`niqqud` lines are pointed (density at or above the threshold); `plain` lines carry no points.

## Length profile

Characters per line; niqqud lines are measured without their points.

| File | Max | Median | 31-55 | 36-47 | Passes |
| --- | ---: | ---: | ---: | ---: | --- |
| `pby_lines_il_plain_v3.5.txt` | 55 | 31.0 | 51.8% | 30.0% | fails: share_31_55, median |
| `pby_lines_il_niqqud_v3.5.txt` | 52 | 18 | 9.8% | 2.8% | fails: share_31_55, share_36_47 |

Targets (S10b): at most 55 characters; 18%-35% of lines at 31-55; at least 10% at 36-47; median 18-30.

## Rights

| `pd_israel_basis` | Works |
| --- | ---: |
| `all_creators_died_by:1955` | 1 |
| `anonymous_later_edition_released` | 4 |
| `death_year_unknown_published_after:1955` | 1 |

| `pd_us_basis` | Works |
| --- | ---: |
| `unknown` | 6 |

Works with lines in this build: 5 (`il`), 0 (`il_us`). Every other work has `htext_release: null` in the rights index: it is in no release.

### Creators in term (died after 1955)

Their works are `pd_israel: false` (`creator_in_term`) and contribute no line.

| Creator | Wikidata | Died | Source | Works | Works with lines |
| --- | --- | ---: | --- | ---: | ---: |

## Build parameters and checks

- Genres: prose, article, memoir, letters, fables, poetry, reference, drama.
- Niqqud threshold: 0.5. Seed: 15. Max lines per work: None.
- Maqaf allowed: True.
- Content screen: none applied. No words are filtered by default: HeOCR has to read real historical text as written. `--screen-terms` exists for builds that need a screen.
- No-loss wrap check: {"ran": true, "hocrsyngen_version": null, "hocrsyngen_commit": "88c61af4c12cc4a462fc1f57a1c4027b3459366d", "bodies": [{"template_id": "printed_letter", "font_file": "Alef-Regular.ttf", "size": 42, "width": 968, "rows_per_line": null}, {"template_id": "handwritten_note", "font_file": "GveretLevin-Regular.ttf", "size": 46, "width": 968, "rows_per_line": null}, {"template_id": "archive_card", "font_file": "Alef-Regular.ttf", "size": 38, "width": 498, "rows_per_line": 2}, {"template_id": "ledger", "font_file": "Alef-Regular.ttf", "size": 30, "width": 206, "rows_per_line": 10}], "maqaf_glyph_check": true}.
- Length profile source: hocrsyngen texts/hebrew_lines_train_v1.txt.
- Eval disposition uses work and source identities from the pinned training gate.
- Evaluation exposure is recorded as generic row tags.
- The pinned training gate kept 6 catalogue works and dropped 0 by test identity or rights hold.

## Pipeline counts

| Step | Count |
| --- | ---: |
| `segments` | 5144 |
| `segments_dropped:charset` | 14 |
| `segments_dropped:duplicate` | 559 |
| `segments_dropped:fit:archive_card:too_many_rows` | 2 |
| `segments_dropped:fit:ledger:word_too_wide` | 12 |
| `segments_dropped:in_other_htext_release` | 70 |
| `segments_dropped:too_few_letters` | 16 |
| `source_lines` | 4025 |
| `source_lines_dropped:latin` | 10 |
| `source_lines_split:verse_break_mark` | 1097 |
| `works_read` | 5 |
| `works_skipped:not_pd_israel` | 1 |
| `works_with_lines` | 5 |

## Niqqud density histogram

Segments that had a pointed form, by the share of Hebrew letters carrying a point.

| Density | Segments |
| --- | ---: |
| 0.0-0.1 | 50 |
| 0.1-0.2 | 21 |
| 0.2-0.3 | 22 |
| 0.3-0.4 | 53 |
| 0.4-0.5 | 33 |
| 0.5-0.6 | 705 |
| 0.6-0.7 | 2201 |
| 0.7-0.8 | 1668 |
| 0.8-0.9 | 328 |
| 0.9-1.0 | 33 |

## Changes from pby-v3.4 (delta release)

pby-v3.5 **adds to pby-v3.4; it does not replace it. Use both.** It holds only the lines of the works released by
heocr-lead's 2026-12-16 ruling (Shay): a later edition's editorial or pointing layer creates no rights htext honours.
pby-v3.4 kept out 6 works only because the edition PBY transcribed is dated after 1955. Each was checked by hand
(evidence in htext `data/pby/rights_rulings/later_edition_release_v1.json`; decision note
`docs/decisions/2026-12-16-pby-later-edition-release.md`):

| Work | Title | Creators (died) | Edition | Result |
| ---: | --- | --- | --- | --- |
| 3803 | מן האדה האיסלנדית | anonymous; tr. Tchernichovsky (1943) | Dvir 1968 | in (`anonymous_later_edition_released`) |
| 5590 | מן האדה האיסלנדית | anonymous; tr. Tchernichovsky (1943) | Am Oved 1992 | in (`anonymous_later_edition_released`) |
| 6728 | טרובדור | anonymous; tr. Rachel (1931) | Zmora-Bitan 1985 | in (`anonymous_later_edition_released`) |
| 8062 | עלילות גלגמש | anonymous; tr. Tchernichovsky (1943) | Am Oved 1990 | in (`anonymous_later_edition_released`) |
| 5821 | האם אין בעולם | Henry Bataille (1922); tr. Rachel (1931) | Zmora-Bitan 1985 | in (`all_creators_died_by:1955`; Bataille's death year added to `creators.json`) |
| 33319 | אגיד חסדי האל | Yehosef HaEzovi (13th c.) | Schirmann 1956 | **out**: the lines would carry Schirmann's (d. 1981) prose headnote |

- Footnotes never enter htext lines (the builder drops every footnote line), so editors' and PBY's notes are absent.
- Works 3803 and 5590 are two editions of the same translation; lines repeated between them were dropped, but lines
  that differ only in spelling remain.
- 58 lines of work 8062 come from the glossary of names printed with the epic; nothing credits it to the 1990
  editors, and it is kept as part of Tchernichovsky's work.
- Lines already in pby-v3.4 (plain or pointed, compared without points) were dropped: 70.
- The training gate (restricted-eval pinned gate, rights hold v12) kept all 6 works.
- **Counts:** 5 works; `il` plain 110 lines, `il` niqqud 4,361 lines; `il_us` 0 (the US status of every work is unknown).
  pby-v3.4 + pby-v3.5: 25,928 works; `il` plain 12,975,680; `il` niqqud 1,775,825.
