# Sefaria open-licence Hebrew texts (cc0)

- **Release:** `cc0` (CC0-1.0). Source tag `sefaria`.
- **Credit:** Sefaria (https://www.sefaria.org); each version's own credit is in the rights index.
- **Works / versions:** 321 / 323.
- **Version 3.2.1:** v3.2 without 2,642 lines (1 edition): 2,642 from Wikisource or its editions (CC BY-SA).
- **Aramaic-heavy works** (Talmud tractates, Targum, Zohar) are in the `*_arc` files; leave them out for a Hebrew-only fit.
- **Contamination:** v2 amendment 1: matches are tags (line index), not drops.

## Files

| File | Lines | sha256 |
| --- | ---: | --- |
| `sefaria_cc0_lines_plain_he_v3.2.txt` | 1,542,879 | `d9555235b1efce3c84192605afa3e3269a78db2271ed8f726521ccbbf61293cc` |
| `sefaria_cc0_lines_plain_arc_v3.2.txt` | 7,124 | `6b0046c7399d048ed2558358afc26f58b44024004c30c672c2fa035acbf567dc` |
| `sefaria_cc0_lines_niqqud_he_v3.2.txt` | 29,949 | `b43f0308a870e00adf2f91cc06446b43a36cfe1be7e6f709464c0f4600245cfd` |
| `sefaria_cc0_lines_niqqud_arc_v3.2.txt` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |

## Left out (1)

| Work | Version | Reason |
| --- | --- | --- |
| Leket Yosher | Berlin, 1903 | `eval_reserved_work` |

## Release rule (sefaria-v3.2-cc0)

Shay 2026-12-16 over-caution release (`overcaution-1216.json`); see htext `docs/decisions/2026-12-16-overcaution-release.md`.
This release adds to sefaria-v3.1-cc0 and does not replace it. It holds only the versions that v3 left out:

- 186 versions left out for `anonymous_date_unknown_or_late` and 136 for `author_death_unknown` are released, all
  labelled Public Domain by Sefaria. Two stay out because their edition is dated after 1955: Ruth Rabbah (Lerner,
  1971) and Yosher Divrei Emet (Monsey, 1993).
- The 7 licence-field mismatches, labelled CC0 or Public Domain, are released.
- The 2 versions whose author died after 1955 stay out: Otzar Midrashim (Eisenstein, d. 1956) and Haggahot Kevod
  Melakhim (Leiter, d. 1974).
- 2 versions could not be fetched because the API timed out: Siddur Edot HaMizrach (Torat Emet 357) and Jastrow's
  Dictionary of the Talmud.
- Eval reservations v18 dropped one more: Leket Yosher (Berlin, 1903).
- Lines already in sefaria-v3.1-cc0 or pby-v3.4 are removed (`in_other_htext_release`).
