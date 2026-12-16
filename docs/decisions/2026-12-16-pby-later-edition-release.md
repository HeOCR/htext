# 2026-12-16: PBY works held only by a later edition's year (pby-v3.5)

Decision: heocr-lead ruling of 2026-12-16, for Shay, following the Shay 2026-12-16 over-caution release
(`overcaution-1216.json`; see `2026-12-16-overcaution-release.md`). Release each of the 6 PBY works held only because
the edition PBY transcribed is dated after 1955, when all its authors and translators died before 1956. A later
edition's editorial or pointing layer creates no rights htext honours. Keep out any work where a living or post-1955
translator or editor contributed actual text: a translation, added prose, or notes that end up in the lines.

The rule was written before the build that applies it.

## Rule (`htext.pby.rights.israel_status`, `htext.pby.rulings`)

- The death-year rule still comes first: any author or translator who died after 1955 keeps the work out
  (`creator_in_term`).
- An anonymous or unknown-death work whose only bar is a later edition's year (`*_published_after:1955`, where the
  year is the edition's, not a sourced first publication) is released when it is listed in
  `data/pby/rights_rulings/later_edition_release_v1.json`, with its evidence. Its basis is
  `anonymous_later_edition_released` or `death_year_unknown_later_edition_released`, and its rights row carries
  `later_edition_released: true`. Line pairs apply the same flag.
- Footnotes never enter htext lines (`htext.pby.text.line_rejection` drops every footnote line), so an editor's or
  PBY's footnotes are not text that "ends up in the lines". Headnotes and prose in the body are.

## Per-work check (2026-12-16; dump 5e4277fe, benyehuda.org, Wikidata)

| Work | Title | Creators | Edition | Decision | Why |
| ---: | --- | --- | --- | --- | --- |
| 3803 | מן האדה האיסלנדית | anonymous Old Norse poets; tr. Shaul Tchernichovsky (d. 1943, Q521410) | Dvir 1968 | in | Translation and the translator's own preface; the same preface is in the independent Am Oved 1992 edition (5590), so it is not an editor's. 21 footnotes dropped by the builder. |
| 5590 | מן האדה האיסלנדית | as 3803 | Am Oved 1992 | in | Same translation and preface, spelling modernised (an editing layer). No footnotes, no editor text. |
| 6728 | טרובדור | anonymous Russian ballad; tr. Rachel Bluwstein (d. 1931, Q241180) | ed. Uri Milstein, Zmora-Bitan 1985 | in | The poem and its subtitle only; the editor selected and edited, and added no text to it. |
| 8062 | עלילות גלגמש | anonymous epic; tr. Shaul Tchernichovsky (d. 1943) | Am Oved 1990 | in | Translation plus a glossary of names that PBY notes the printed edition places after the epic; nothing credits the glossary to an editor. 5 footnotes dropped. 58 delta lines come from the glossary: if it is later shown to be the 1990 editors', drop them. |
| 5821 | האם אין בעולם | "אנרי בטי" = Henry Bataille (1872-1922, Q733257); tr. Rachel (d. 1931) | Zmora-Bitan 1985 | in | The poem only. PBY's author page (319) gives no dates; Bataille's death year is added to `data/pby/creators.json` (manual), so the work passes the ordinary rule `all_creators_died_by:1955`. |
| 33319 | אגיד חסדי האל | Yehosef HaEzovi (13th c., Q25493679) | in Hayim Schirmann, השירה העברית בספרד ובפרובאנס, 1956 | **out** | The text opens with Schirmann's prose headnote, which would end up in the lines; Schirmann died in 1981. |

## Release

pby-v3.5 is a delta release that adds to pby-v3.4 (it does not replace it). It was built with `--only-works` for the
6 works and `--dedup-against` the pby-v3.4 `il` plain and niqqud files, through the pinned training gate (kept 6,
dropped 0) and rights hold v12. Result: 5 works, `il` plain 110 lines, `il` niqqud 4,361 lines, `il_us` 0 (US status
unknown for every work). 70 lines already in pby-v3.4 were dropped. Works 3803 and 5590 are two editions of one
translation: exact repeats were dropped, spelling variants remain.
