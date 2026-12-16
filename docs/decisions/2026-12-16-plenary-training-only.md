# 2026-12-16: Knesset plenary private-name lines go to TRAIN, training only; language-data guardrail lifted

Decision: Shay 2026-12-16 over-caution release (`overcaution-1216.json`, items 22 and 23), relayed by heocr-lead.

## What changes

1. **Plenary private-name lines (item 23).** The `plenary_private_names_v1` gate dropped 848,303 distinct lines from
   `knesset-plenary-v1` (2026-11-13 privacy choice). They now go INTO TRAIN as a separate **training-only** part:
   never public, never in any released dataset, on Hugging Face, Zenodo, GitHub or anywhere else.
   - `htext knesset-plenary build --training-only-output DIR` writes them to `DIR`, which must lie outside the
     release output. The same eval-overlap, reservation, leakage, duplicate and fit filters apply (K1-8 also the
     lexicon rules). Lines already in the public files are not repeated.
   - Strict flags: every file name there contains `training_only`; the text file's first line is
     `htext.public_guard.TRAINING_ONLY_MARKER`; `TRAINING_ONLY.json` and every line-index row carry
     `"training_only": true` (and the summary `"never_publish": true`).
   - `htext.public_guard` refuses any staged file that has any one of the three, so a publishing script that calls
     `assert_public_safe` cannot ship them, even renamed.
   - The public card records the count only, under `privacy.withheld_part`, with `"published": false`.
   - Downstream: hocrgen's intake guard `refuse_ungated_plenary_lines` refuses plenary rows without the gate stamp.
     A trainer that reads this part must use it as training-only input; that side is with the hocrgen helper.
2. **No language data from training-only text (item 22).** Lifted: training-only text may feed training-time
   language data (word lists, lexicons, LM data), still never published. htext encoded no such guardrail in code;
   `htext.release.lexicon_eligible` (OCR-layer text never feeds a lexicon, a quality rule that stays) now says so.

## Not yet done

The public `knesset-plenary-v1` files are unchanged. The training-only part needs a rebuild from the plenary fetch
(the v1 work directory and candidate files were cleaned after the release): fetch, extract, candidates, tagger, then
`build --training-only-output`. Its counts go in the next plenary card.
