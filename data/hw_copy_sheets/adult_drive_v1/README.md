# Copy sheets for an adult handwriting drive, v1.2 (22 December 2026)

**Print `adult_drive_v1.2.pdf` (with `adult_drive_v1.2.jsonl`).** v1 and v1.1 stay beside it as the record of the earlier drafts.

## v1.2

- The 300 prompts and their ids are exactly those of v1.1 (`adult_drive_v1.2.jsonl` is byte-identical to `adult_drive_v1.1.jsonl`), so the overlap and reservation checks of v1.1 stand.
- Each writer is now asked for one free page of their own: sheet 1 carries the request ("ובנוסף, דף חופשי משלכם: פתק, מכתב או רשימה, על נייר רגיל, בכתב ידכם") and a new last sheet (39 pages in all) explains it: a separate ordinary unruled page, any pen, at least ten lines, scanned or photographed, with the writer's code on it; nothing sensitive or personal. The free page has no prompt text, so it is read as free-form handwriting in the modern adult DEV (at least a third of its pages).
- `make_pdf.py` builds the free-page sheet whenever the version is 1.2 or later.

## v1.1

- 10 speech prompts (ad1-277, 282, 284, 290-292, 294-296, 299) give way to sentences with Latin words from Hebrew Wikinews (`kind` `latin`, from the Wikimedia dump of 1 December 2026, sha1 7d97cc27; each row names its article and revision). Wikinews is CC BY 2.5: those prompts carry a `*` beside their id, and the sheets that have one say so in the credit line. Articles named in eval's reservations are left out. Built by `wikinews_latin.py` and `make_v11.py`.
- 2 prompts are swapped for unused ones of the same kind: ad1-278 and ad1-143 were fragments cut at their start ("2019, …", "1.האם …").
- Overlap checked against the hw sentence pool and the texts of the earlier handwriting rounds (r05-r07 generation rounds, gen3's plan and clean units, the public pool v2, rounds 8 and 9: 28,240 texts): no prompt shares a run of 6 words with any of them. Also checked: notebook catalog v1 (both source files whole: Tsel HaOlam and Gutenberg plain, pins 2466941c and 7f91ae47), the pages writers sent back (the owner's TRAIN set, 461 returned-line hashes, the 107,165 label hashes of the v16 handwriting build) and the contribute kits of 5 December. None overlaps. Not checked, by lead's decision of 22 December: the copy-shop order of 15 December, which held no handwriting prompts (tables, blank forms, a diagnostic sheet and wide print), and notebook v2's catalog, of which every returned page is checked above. **Cleared for print.**
- Ids are unchanged, so a written sheet of either version maps to its text by id and version.

## v1

300 prompts of 6 to 12 words for adults to copy by hand: `adult_drive_v1.pdf` (38 A4 sheets, 8 prompts each, two ruled lines under each prompt, a field for the writer's code) and `adult_drive_v1.jsonl` (one line per prompt: `id` ad1-001 to ad1-300, `text`, `kind`, `source`, `work_id`, `words`). CC0.

All prompts are real text from `htext-cc0` (built from v1.2, whose old files are withdrawn; the Ben-Yehuda and Knesset files are byte-identical in v1.3, so the script now reads the `v1.3` tag), from sources that may be used commercially: Knesset plenary transcriptions and laws (Israel Copyright Act, section 6) and Project Ben-Yehuda prose (public domain). None is invented.

| `kind` | Prompts | What |
|---|---:|---|
| `speech` | 130 | everyday sentences from Knesset speeches, without procedure |
| `date` | 35 | with a year or a date |
| `digits` | 40 | with other numbers, percentages or amounts |
| `list` | 30 | numbered clauses of laws, `(1)`, `(ב)` |
| `law` | 20 | other sentences of laws |
| `prose` | 45 | Ben-Yehuda prose, 1880s onward |

- **Letters:** every Hebrew letter and final form appears at least 12 times (the rarest are ץ 12, ף 29, ך 42).
- **Latin words:** none in v1, since the commercial-OK text releases contain none. v1.1 adds 10 from Hebrew Wikinews.
- **Overlap:** no prompt shares a run of 6 words with the handwriting sentence pool v1 (`data/hw_sentence_pool/v1`); 1,844 candidates were dropped for that. Earlier rounds' texts are checked as they become available; `pick_prompts.py` takes them as extra files.
- **Reservations:** works and sessions named in eval's reservations are left out, as in the sentence pool.
- **Rebuild:** `cands.py cands.jsonl 4242`, then `pick_prompts.py cands.jsonl [excluded texts …]`, then `make_pdf.py` (Chrome, headless).

The Knesset sentences come from speeches and can carry their politics. A writer may skip a prompt; the id says which one was written.
