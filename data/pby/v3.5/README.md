---
language:
- he
license: cc0-1.0
tags:
- hebrew
- ocr
- htext
configs:
- config_name: il_plain
  default: true
  data_files:
  - releases/pby-v3.4/pby_lines_il_plain_v3.4.txt
  - releases/pby-v3.5/pby_lines_il_plain_v3.5.txt
- config_name: il_niqqud
  data_files:
  - releases/pby-v3.4/pby_lines_il_niqqud_v3.4.txt
  - releases/pby-v3.5/pby_lines_il_niqqud_v3.5.txt
- config_name: il_us_plain
  data_files: releases/pby-v3.4/pby_lines_il_us_plain_v3.4.txt
- config_name: il_us_niqqud
  data_files: releases/pby-v3.4/pby_lines_il_us_niqqud_v3.4.txt
---

# HText Ben-Yehuda v3.5

Hebrew text curated from [Project Ben-Yehuda](https://benyehuda.org/) for OCR
training. Credit to the Project Ben-Yehuda volunteers. The included source
texts are public domain and the HText release is CC0-1.0.

**pby-v3.5 adds to pby-v3.4; it does not replace it. Use both.** The
configurations below read both releases.

| Configuration | pby-v3.4 rows | pby-v3.5 rows | Total |
| --- | ---: | ---: | ---: |
| il_plain | 12,975,570 | 110 | 12,975,680 |
| il_niqqud | 1,771,464 | 4,361 | 1,775,825 |
| il_us_plain | 425,374 | 0 | 425,374 |
| il_us_niqqud | 19,253 | 0 | 19,253 |

The IL–US configurations are subsets of the corresponding Israel files.
pby-v3.5 holds 5 works that pby-v3.4 kept out only because the edition Project
Ben-Yehuda transcribed is dated after 1955: translations by Shaul
Tchernichovsky and Rachel Bluwstein of anonymous works and of Henry Bataille.
Every author and translator died before 1956, and a later edition's editorial
or pointing layer creates no rights HText honours (HeOCR ruling, 2026-12-16).
A sixth work stays out because its lines would carry a post-1955 editor's
headnote. Lines already in pby-v3.4 were removed. See the corpus card, line
index and rights index in `releases/pby-v3.5/`.

Approved `SHA256SUMS` SHA-256
`eb280b4ecbfc5789e1c7a0d915fca44d9f3e0c90543da0c05b005bf960dfe7b0`.
