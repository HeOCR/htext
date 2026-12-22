---
language:
- he
license: cc0-1.0
tags:
- ocr
- hebrew
- htext
---

# htext Sefaria v3.2.1 (cc0): more public-domain Hebrew training lines

Hebrew and Aramaic text lines for OCR training from 323 public-domain and CC0 editions in Sefaria (1,579,952 lines), cut to printed-line lengths. **v3.2.1 replaces sefaria-v3.2-cc0 and adds to sefaria-v3.3-cc0. Use both.** We took out 2,642 lines (1 edition) that are not clearly CC0 or public domain: 2,642 from Wikisource or its editions (CC BY-SA). No other line changed. It holds the editions v3 left out only because the editor was anonymous or their death year unknown, or because a licence field disagreed (Shay 2026-12-16 over-caution release). Editions dated after 1955 and editors who died after 1955 stay out. Lines already in sefaria-v3.1-cc0 (which v3.3 replaced) or pby-v3.4 are removed.

## Files

| Text file | Lines |
| --- | ---: |
| `sefaria_cc0_lines_plain_he_v3.2.txt` | 1,542,879 |
| `sefaria_cc0_lines_plain_arc_v3.2.txt` | 7,124 |
| `sefaria_cc0_lines_niqqud_he_v3.2.txt` | 29,949 |
| `sefaria_cc0_lines_niqqud_arc_v3.2.txt` | 0 |

`*_arc` files hold Aramaic-heavy works (Talmud tractates, Targum, Zohar); leave them out for a Hebrew-only fit.
The line index binds every line to its work, edition and segment; the rights index gives each edition's licence,
credit and source URL. SHA256SUMS covers the package files. CORPUS_CARD.md and corpus_card.json describe the build.

## Evaluation hygiene

HeOCR's independent CLEAN check (2026-11-27) kept every line. 19,073 lines of the Sefaria v3 and Gutenberg tranche share text with material HeOCR uses for evaluation; they are tagged in a private sidecar, not dropped (contamination policy v2, amendment 1), and HeOCR evaluations report results both with and without them. Works that an evaluation set holds out whole are not in this release. Works held out whole by an evaluation set are dropped (reservations v18: Leket Yosher).

## Rights and credit

Released under [CC0 1.0 / public domain](https://creativecommons.org/publicdomain/zero/1.0/). Text from Sefaria (https://www.sefaria.org) and the editions it credits.

Built by HeOCR (https://github.com/HeOCR) with htext (https://github.com/HeOCR/htext).
