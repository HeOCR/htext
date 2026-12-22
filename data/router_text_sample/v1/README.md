# Text sample for a print-kind signal, v1 (22 December 2026)

40,000 printed lines with a label, for building and checking a signal that tells Bible and rabbinic text from modern Hebrew (for example, the old-print router) on DEV. CC0, from `htext-cc0` v1.2 (Hugging Face commit e7aee627).

| `label` | Lines | From | Variant |
|---|---:|---|---|
| `bible` | 10,000 | Tanakh, Westminster Leningrad Codex (8,078 verses) | plain 4,933, pointed 5,067 |
| `rabbinic` | 10,000 | Sefaria public-domain editions (308 works) | plain |
| `modern_prose` | 10,000 | Project Ben-Yehuda (677 works) | plain |
| `modern_speech` | 10,000 | Knesset plenary transcriptions (112 sessions) | plain |

- **Lines, not sentences:** each row is one line as the component release has it, at least 4 words and 10 Hebrew letters. At most 2% of a class comes from one work.
- **Fields:** `text`, `label`, `source`, `variant`, `work_id`, `edition`, and the shard and row group it came from.
- **Reservations:** left out are the Sefaria works, Ben-Yehuda works and plenary sessions named in eval's reservations (restricted-eval main bb13a817), and Ezekiel 40, Ezra 2, Nehemiah 3 and 7 whole. This is a text sample: it says nothing about which scans or pages are reserved.
- **Rebuild:** `python3 build_router_sample.py OUT.jsonl 10000` with the reservation lists beside it (from restricted-eval, not published here). The row groups are drawn with a fixed seed, so the same pins give the same file.
- Only the rabbinic label mixes Hebrew and Aramaic (Targum, Zohar). Old modern prose (Ben-Yehuda, 1880s onward) is close to rabbinic style in places: that is on purpose, as a hard case.
