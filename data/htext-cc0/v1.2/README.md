---
language:
- he
license: cc0-1.0
tags:
- ocr
- hebrew
- htext
configs:
- config_name: default
  data_files:
  - split: train
    path: data/*.parquet
---

> **Withdrawn on 2026-12-23** after a rights re-check. Use [v1.3](../v1.3/README.md).

# htext-cc0: all CC0 1.0 htext text releases in one dataset

74,308,202 Hebrew (and some Aramaic) text lines for OCR training: every published htext release under
CC0 1.0, merged and de-duplicated. The per-source repositories stay as they are; this dataset is a convenience union.

## Changes in version 1.2

Version 1.2 is version 1.1 with 1,718 lines removed after a further rights re-check of the Project Ben-Yehuda lines: the lines came from `pby-v1.1`, a release that was withdrawn, and they belong to works that the current release `pby-v3.2` no longer carries. No other line changed. The removed lines are not listed.

## Changes in version 1.1

Version 1.1 is version 1 with 37,104 lines of 26 Project Ben-Yehuda works removed after a rights re-check. The recipe and component list below describe the version 1 build; the removed lines were filtered from its output.

### Works removed in this version

11 works were removed after a rights re-check. Ben-Yehuda's own pages for them are linked.

Ben-Yehuda publishes these works by permission of the rights holders, so they are not public domain and do not belong in a CC0 release.

- [3826: בביתו של הגביר](https://benyehuda.org/read/3826)
- [4145: חולשה](https://benyehuda.org/read/4145)
- [4469: חמץ](https://benyehuda.org/read/4469)
- [4793: הקבצן העיוור](https://benyehuda.org/read/4793)
- [5169: עונג שבת](https://benyehuda.org/read/5169)
- [5489: ברגע האחרון](https://benyehuda.org/read/5489)
- [5811: מבחר מכתבים](https://benyehuda.org/read/5811)
- [6133: ר' אייזיק גיחך](https://benyehuda.org/read/6133)
- [6525: מְגִלַּת הַגְּדוּד](https://benyehuda.org/read/6525)
- [61319: שירים של יעקב שטיינברג מן הארכיון](https://benyehuda.org/read/61319)
- [61511: הזכיה הגדולה: פרק ראשון מתוך 'טוביה החלבן'](https://benyehuda.org/read/61511)

Separately, 15 works were left out because their Ben-Yehuda pages could not be opened, so their rights status could not be confirmed:

- 466: מחברות עמנואל
- 4823: ר' משה חיים לוצטו
- 4913: יוסף קלוזנר
- 23747: הקדמה לכתבי מנחם מבש"ן
- 23748: עַל־חֶזְיוֹנוֹת
- 23749: יוֹבֵל שְׁנַת הַשִּׁבְעִים
- 23750: אֲגֻדַּת צִיּוֹן
- 23751: הַמִּכְלָלָה בְּאֶרֶץ יִשְׂרָאֵל
- 23752: נִצָּנֵי הַתְּחִיָּה בְּמִזְרַח אֵרָפָּה
- 41704: [אוֹר הַיְקָר עָטָה נְגִידִי כַּמְּעִיל] (שיר אל נכד הרמב"ם)
- 42097: [שִׁמְעִי כְּלִילַת הוֹד וְחֵן בִּמְאֹד]
- 58780: ספור תולדות המחברת [הקדמה לעוגב רחל]
- 58781: ספור תולדות המחברת [הקדמה לעוגב רחל]
- 58782: ספור תולדות המחברת [הקדמה לעוגב רחל]
- 59338: הַמֶּלֶךְ שְׁלֹמֹה וְהַצִּפּוֹר (משׁל, מאשכנזית)

## Columns

| Column | Meaning |
| --- | --- |
| `text` | the line |
| `variant` | `plain` or `niqqud` (pointed); for the Knesset plenary, `ocr` (the scans' text layer) or `transcription` |
| `lang` | `he`, or `arc` for Aramaic-heavy works (Talmud tractates, Targum, Zohar) |
| `source`, `source_release` | the component release the row was taken from |
| `sources` | every component release that has this exact line |
| `licence` | the source's own licence or rights basis for the line |
| `work_id`, `edition` | the work (and edition, where known) in the source's own ids |

Variants: niqqud 2,766,379, ocr 10,521,382, plain 40,225,327, transcription 20,796,832.

## Build

- Exact de-duplication on (`variant`, `text`) within this dataset. 90,431,834 input rows; 74,347,024 kept in version 1, 74,309,920 in version 1.1, 74,308,202 in version 1.2.
  The first row in the component order below is kept; the others are listed in `sources`. The Knesset plenary OCR and
  transcription lanes are separate variants, so a line in both is kept in both.
- Every component file was fetched from its pinned Hugging Face commit and checked against the SHA-256 on its htext
  card. Recipe: `recipe/` (fetch, build, stage); `build_manifest.json` lists every input file and hash.

## Components

| Release | Hugging Face | DOI | Rows kept here | CLEAN record (HeOCR, private) |
| --- | --- | --- | ---: | --- |
| `tanakh-v1.1` | [HeOCR/htext-tanakh@082a6bc4](https://huggingface.co/datasets/HeOCR/htext-tanakh/tree/082a6bc4640922cce77d640aaa4613b43a76e664) | 10.5281/zenodo.24398530 | 115,320 | #164 |
| `sefaria-v3.1-cc0` | [HeOCR/htext-sefaria@afcf93c2](https://huggingface.co/datasets/HeOCR/htext-sefaria/tree/afcf93c24cda1ccbc80f3fe8fa49599b0ea5708b) | 10.5281/zenodo.24583313 | 28,994,342 | #1873, #1893 |
| `sefaria-v2-cc0` | [HeOCR/htext-sefaria@a92766c9](https://huggingface.co/datasets/HeOCR/htext-sefaria/tree/a92766c9fb4955b1f9fcb3766430cd5522af7614) | 10.5281/zenodo.24521423 | 58,093 | #857 |
| `sefaria-v1` | [HeOCR/htext-sefaria@2572e399](https://huggingface.co/datasets/HeOCR/htext-sefaria/tree/2572e399c910cbfe6410830cc93360b192c14728) | 10.5281/zenodo.24516961 | 6,328 | #785 |
| `pby-v3.1` | pby-v3.1 of HeOCR/htext-pby, withdrawn and replaced by [pby-v3.2](https://huggingface.co/datasets/HeOCR/htext-pby/tree/pby-v3.2); the rows here lack the removed works | — | 13,491,362 | #164 |
| `pby-v2.1` | pby-v2.1 of HeOCR/htext-pby, withdrawn and replaced by [pby-v3.2](https://huggingface.co/datasets/HeOCR/htext-pby/tree/pby-v3.2); the rows here lack the removed works | — | 0 | #164 |
| `pby-v1.1` | pby-v1.1 of HeOCR/htext-pby, withdrawn and replaced by [pby-v3.2](https://huggingface.co/datasets/HeOCR/htext-pby/tree/pby-v3.2); the rows here lack the removed works | — | 96,964 | #164 |
| `tsel-haolam-v1` | [HeOCR/htext-tsel-haolam@c95c9a34](https://huggingface.co/datasets/HeOCR/htext-tsel-haolam/tree/c95c9a349a1f9a9d1972489c1b1d25b23fc24dbb) | 10.5281/zenodo.24521432 | 2,383 | #857 |
| `gutenberg-v1` | [HeOCR/htext-gutenberg@1f7432ee](https://huggingface.co/datasets/HeOCR/htext-gutenberg/tree/1f7432ee0240c0a23b44347cb1612c454fe78eed) | 10.5281/zenodo.24581353 | 5,292 | #1873 |
| `knesset-laws-v2` | [HeOCR/htext-knesset-laws@07019274](https://huggingface.co/datasets/HeOCR/htext-knesset-laws/tree/0701927460813ee6935c0e5811a65b731c3b248d) | 10.5281/zenodo.24384730 | 219,904 | #150 |
| `knesset-plenary-v1` | [HeOCR/htext-knesset-plenary@daf44afc](https://huggingface.co/datasets/HeOCR/htext-knesset-plenary/tree/daf44afc2737942acd57f77ea3299a6bc1b5e2e1) | — | 31,318,214 | #213 |

## Evaluation hygiene

No new CLEAN check was needed: every component is an already published release that passed HeOCR's independent
CLEAN check (records above), and this dataset as a whole passed a work-level screen against HeOCR's current
evaluation reservations (v14; record #1893). Lines that share text with material HeOCR uses for evaluation are tagged in private
sidecars of those checks, not dropped (contamination policy v2, amendment 1), and HeOCR evaluations report results
both with and without them. Works that an evaluation set holds out whole are not in any component.

## Rights and credit

Released under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). See NOTICE.md for the credit of every source.

Built by HeOCR (https://github.com/HeOCR) with htext (https://github.com/HeOCR/htext).
