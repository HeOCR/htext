# Copy sheets for an adult handwriting drive, v1 (22 December 2026)

300 prompts of 6 to 12 words for adults to copy by hand: `adult_drive_v1.pdf` (38 A4 sheets, 8 prompts each, two ruled lines under each prompt, a field for the writer's code) and `adult_drive_v1.jsonl` (one line per prompt: `id` ad1-001 to ad1-300, `text`, `kind`, `source`, `work_id`, `words`). CC0.

All prompts are real text from `htext-cc0` v1.2 (Hugging Face commit e7aee627), from sources that may be used commercially: Knesset plenary transcriptions and laws (Israel Copyright Act, section 6) and Project Ben-Yehuda prose (public domain). None is invented.

| `kind` | Prompts | What |
|---|---:|---|
| `speech` | 130 | everyday sentences from Knesset speeches, without procedure |
| `date` | 35 | with a year or a date |
| `digits` | 40 | with other numbers, percentages or amounts |
| `list` | 30 | numbered clauses of laws, `(1)`, `(ב)` |
| `law` | 20 | other sentences of laws |
| `prose` | 45 | Ben-Yehuda prose, 1880s onward |

- **Letters:** every Hebrew letter and final form appears at least 12 times (the rarest are ץ 12, ף 29, ך 42).
- **Not in this set:** Latin words. The commercial-OK text releases contain none.
- **Overlap:** no prompt shares a run of 6 words with the handwriting sentence pool v1 (`data/hw_sentence_pool/v1`); 1,844 candidates were dropped for that. Earlier rounds' texts are checked as they become available; `pick_prompts.py` takes them as extra files.
- **Reservations:** works and sessions named in eval's reservations are left out, as in the sentence pool.
- **Rebuild:** `cands.py cands.jsonl 4242`, then `pick_prompts.py cands.jsonl [excluded texts …]`, then `make_pdf.py` (Chrome, headless).

The Knesset sentences come from speeches and can carry their politics. A writer may skip a prompt; the id says which one was written.
