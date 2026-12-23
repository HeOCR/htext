---
language:
- he
license: cc0-1.0
tags:
- ocr
- hebrew
- htext
---

# htext Sefaria v3.3 (cc0): public-domain and CC0 Hebrew training lines

Hebrew and Aramaic text lines for OCR training from 4,179 public-domain and CC0 editions in Sefaria (26,845,401 lines), cut to printed-line lengths. HeOCR normalized, segmented, filtered and de-duplicated the text, and removed lines already in other htext releases. **v3.3 replaces sefaria-v3.1-cc0.** We took out 2,148,941 lines (522 editions) that are not clearly CC0 or public domain: 744,187 under a non-commercial licence, 464,932 from sources whose terms are unclear or reserved, 299,348 with modern editors' work, 640,474 from Wikisource or its editions (CC BY-SA). No other line changed.

## Files

| Text file | Lines |
| --- | ---: |
| `sefaria_cc0_lines_plain_he_v3.txt` | 26,351,134 |
| `sefaria_cc0_lines_plain_arc_v3.txt` | 24,388 |
| `sefaria_cc0_lines_niqqud_he_v3.txt` | 469,879 |
| `sefaria_cc0_lines_niqqud_arc_v3.txt` | 0 |

`*_arc` files hold Aramaic-heavy works (Talmud tractates, Targum, Zohar); leave them out for a Hebrew-only fit.
The line index binds every line to its work, edition and segment; the rights index gives each edition's licence,
credit and source URL. SHA256SUMS covers the package files. CORPUS_CARD.md and corpus_card.json describe the build.

## Evaluation hygiene

HeOCR's independent CLEAN check (2026-11-27) kept every line. 19,073 lines of the Sefaria v3 and Gutenberg tranche share text with material HeOCR uses for evaluation; they are tagged in a private sidecar, not dropped (contamination policy v2, amendment 1), and HeOCR evaluations report results both with and without them. Works that an evaluation set holds out whole are not in this release. Works held out whole by an evaluation set are dropped from every lane, matched by title, by the part named in the edition, and by notes printed with them (HeOCR work-level screen against reservations v14, record #1893).

## Rights and credit

Released under [CC0 1.0 / public domain](https://creativecommons.org/publicdomain/zero/1.0/). Text from Sefaria (https://www.sefaria.org) and the editions it credits.

Built by HeOCR (https://github.com/HeOCR) with htext (https://github.com/HeOCR/htext).
