# Sentence pool for handwriting rounds, v1 (22 December 2026)

10,000 real Hebrew sentences of 6 to 14 words, for people to copy by hand in HeOCR's handwriting rounds. CC0.

- **Sources:** `htext-cc0` (built from v1.2, whose old files are withdrawn; the Ben-Yehuda and Knesset files are byte-identical in v1.3, so the script now reads the `v1.3` tag): 6,000 sentences from the Knesset plenary transcriptions, 4,000 from Project Ben-Yehuda prose (plain). Both are public domain or unprotected by law (Israel Copyright Act, section 6, for the plenary).
- **How:** random row groups of the two components; the lines of one work joined in order and split into sentences. Kept: sentences that start with a Hebrew letter and end in `.`, `?` or `!`; Hebrew letters and plain punctuation only (no Latin, digits, niqqud or maqaf); balanced quotes and brackets; no very long words. Left out: verse (works whose lines mostly end in punctuation), Knesset procedure (`חבר הכנסת`, `היושב-ראש`, `סעיף` …) and a few biblical forms (`ויהי`, `לאמר` …). Exact duplicates removed. At most 3 sentences from one Ben-Yehuda work and 60 from one plenary session.
- **Reservations:** every Ben-Yehuda work and plenary session named in eval's reservations (all `reservations/*.json` at restricted-eval main bb13a817) is left out: 126 works and 138 sessions, 2,849 sentences.
- **Fields:** `text`, `source`, `work_id`, `words`, and the shard and row group it came from.
- **Rebuild:** `python3 build_pool.py OUT.jsonl`, with `reserved_pby.json` and `reserved_plenary.json` beside it. Those two lists come from restricted-eval and are not published.

The plenary sentences come from speeches in the Knesset and can carry their politics. A writer who would rather not copy a sentence can skip it.
