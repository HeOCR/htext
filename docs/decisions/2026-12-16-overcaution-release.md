# 2026-12-16: over-caution release of TRAIN exclusions in htext

Decision: Shay 2026-12-16 over-caution release (`overcaution-1216.json`), relayed by heocr-lead. Each rule below was
written before the build that applies it.

## 1. PBY: anonymous and unknown-death works (`htext.pby.rights.israel_status`)

Before: a work failed as `anonymous_unresolved` (164 works) or `creator_death_year_unknown` (475 works).

New rule, as of 2026 (cutoff 1955):

1. Any author or translator with a known death year after the cutoff keeps the work out (`creator_in_term`). This is
   unchanged, and it is checked first.
2. If every creator is named and died by the cutoff, the work is public domain (`all_creators_died_by:1955`). This is
   unchanged.
3. Otherwise the work is anonymous or has a creator whose death year is unknown. The publication year is the sourced
   first-publication year, or else the year of the edition PBY transcribed.
   - If that year is after the cutoff, the work stays out (`anonymous_published_after:1955`,
     `death_year_unknown_published_after:1955`).
   - If not, the work is public domain when PBY's own `public_domain_dump` has it (`*_pby_public_domain`). Every
     catalogue row does.
   - It is also public domain when it was published by the cutoff (`*_published_by:1955`). For anonymous works the
     term is 70 years from publication.

Effect on the 2026-03 catalogue: 633 works are released (160 anonymous, 473 unknown death). 6 stay out because their
transcribed edition is dated after 1955 (3803, 5590, 5821, 6728, 8062, 33319). Four of them (3803, 5590, 6728, 8062)
are translations of anonymous ancient works whose translators died by 1955 (Tchernichovsky, Rachel), transcribed from
later collected editions. 5821 is Rachel's translation of a poem by a creator with no death year. 33319 is Yehosef
HaEzovi in Schirmann's 1956 anthology. They are listed for an owner decision, because the edition year is not their
first publication. 215 works stay out as `creator_in_term`.

Line pairs (`htext.linepairs.pby_rights`) apply the same rule from the committed rights index.

## 2. pby-v3.2 re-check

pby-v3.2 removed 26 works. Now:

- **Restored:** the 8 Midnik works that eval lifted in rights hold v12 (3826, 4145, 4469, 4793, 5169, 5489, 5811,
  6133). Eliyahu Midnik died in 1904.
- **Already back:** the 15 works whose Ben-Yehuda pages "could not be opened" (466, 4823, 4913, 23747-23752, 41704,
  42097, 58780-58782, 59338). pby-v3.3 had already restored them, and they stay in pby-v3.4.
  - Re-fetched 2026-12-16: all 15 pages now return HTTP 404 at benyehuda.org. Known works (6525, 3826, 61511) return
    200 from the same client.
  - They are in PBY's 2026-03 `public_domain_dump`, and every creator died by 1955: Immanuel of Rome 1336, Shalom
    Streit 1946, Menachem Ussishkin 1944, Shemaryah Ikriti 1352, Immanuel Frances 1710, Castiglioni 1911, Aharon
    Libushitzky 1942. They pass the normal rule.
- **Still out:** 3 works (6525, 61319, 61511), which rights hold v12 keeps.

## 3. Rights holds: v12 only

htext applies one hold list: [`data/rights_hold/rights_hold_v12.json`](../../data/rights_hold/rights_hold_v12.json).

- It has 7 PBY works: 6525, 40977, 57776, 60164, 60226, 61319, 61511.
- It was copied by id from the lead's brief, which quotes restricted-eval rights hold v12 (eval audit
  `records/rights_exclusions_audit_2026-12-16`, #3484). htext did not read restricted-eval's `rights_holds/`.
- No older version (v1-v11) is applied or unioned in.
- The PBY build skips held works (`works_skipped:rights_hold`), and line pairs refuse them (`rights_hold`).
- Official builds also run eval's training gate, which reads the current hold version itself.

Training gate pin: restricted-eval rewrote its history on 2026-12-12, and the old pin 12d8b9ec is no longer on main.
The pin moved to e4db8d87, the commit that last changed `scripts/decontam` (rights hold v12, #3474).

Owner-review notes on held works (they stay held until eval lifts them):

- **60226** (Yitzhak Dov Berkowitz): died 1967 (Wikidata Q2909488; his PBY author page gives 1885-1967). In term
  until the end of 2037. It is also `creator_in_term` under htext's own rule.
- **6525** (Jabotinsky, Megillat HaGedud): the whole text on the page is Bezalel Elitzedek's Hebrew translation from
  Russian. He died in 1973, and PBY marks the page "by permission". It stays out.
- **40977** ("The Golem"): the catalogue credits H. Leivick (d. 1962) as author and Menachem Ribalow (d. 1953) as
  translator. The text is in fact Ribalow's Hebrew critical essay on Leivick's Golem (New York: Ogen, 1928), with
  about 30 quoted verse lines of Leivick's (about 6%). Ribalow's prose is public domain; the Leivick quotations are
  in term. htext's rule keeps it out on the catalogue credit regardless of the hold.

## 4. Sefaria v3 (cc0)

- **Released:** 320 versions. These were left out of v3 only for `anonymous_date_unknown_or_late` (186) or
  `author_death_unknown` (136), and Sefaria labels every one Public Domain. Two of the 322 stay out because their own
  edition is dated after 1955: Ruth Rabbah (Lerner, 1971) and Yosher Divrei Emet (Monsey, 1993).
- **Still out:** the 2 `author_died_after_1955` versions (Otzar Midrashim, Eisenstein d. 1956; Haggahot Kevod
  Melakhim, Leiter d. 1974).
- **Still out:** works that eval reserves, dropped by the builder's reservation check.
- **Released:** the 7 licence-field mismatches in `sources.v3.json`. The audit counted 8. Their labels are CC0 or
  Public Domain, and the 2026-12-16 export files carry them.
- **Not fetched:** 2 versions, Siddur Edot HaMizrach "Torat Emet 357" and Jastrow's Dictionary of the Talmud
  (London 1927). The API timed out repeatedly, so they are not in this release.

## 5. Line pairs: niqqud-marked rows (quality, not rights)

These rules are fixed before any run; see the corpus card when staged.

- **Tier A:** the pointed reader agrees exactly with the reference marks.
- **Tier B v2:** at most 2 disagreeing marks per line. At each one, the reader's top-2 includes the reference mark, or
  its confidence there is below the fixed threshold. A reference that drops a mark the reader writes is never
  accepted, and a holam versus shin/sin-dot disagreement rejects the line.
- **Everything else** leaves the pointed set.
- **QA:** 30 random lines per tier, fresh seed, by eye against the image, passing at no more than 1 wrong in 30. If B
  fails, only A ships. Every row gets a `label_tier`.
- **Parked:** outputs stay staged and unmerged until Shay reviews them.

Result, 2026-12-16 (reader v1.0, 2,522 marked rows from p1, p3 and p4):

- **Tiers:** A has 122 rows (113 rafe/meteg-only rows plus 9 pointed ones), B v2 has 13, and 2,387 were dropped. Most
  drops are omissions: on sparsely pointed lines the reader writes no marks at all, so 1,942 reference marks could be
  neither confirmed nor refuted.
- **QA, tier A** (seed f973f9b15ab97612): fails. At least 5 of 30 rows lack marks that the print has, mostly Yiddish
  komets- and pasekh-alef and one pointed word. The reader's agreement on "no mark" is no evidence.
- **QA, tier B v2** (all 13): fails. One row lacks a patah the print has, and two are too blurred to confirm.
- **Original by-eye check** (30 random rows with marks, seed 453df939bef8fb4e, pass at no more than 1 wrong in 30):
  fails, with at least 5 rows carrying marks the print lacks. The causes:
  - The PBY label follows a more fully pointed edition, adding dagesh, holam and shuruk.
  - The label's wording or spelling differs from the scanned printing.
  - Some marks the print has are missing from the label.
- **Outcome:** no pointed line-pair release is staged, and these rows stay out of the pointed set.
- **p5:** its 1,320 held rows were not checked. Their crops were never kept, and R2 holds boxes and texts only.

## Other findings

- Gutenberg (report only): #5139 "Tales" is David Wiskott's 1997/98 translation. He is living, and PG marks it
  copyrighted, so it stays out. #18291 "Hunger" is Elhanan Segal's translation (1876-1903), Warsaw: Tushiya, 1899;
  Hamsun died 1952. Both creators died by 1955.
