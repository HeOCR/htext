# htext pby-v3.2

Public-domain Hebrew literature from Project Ben-Yehuda, cut into plain and pointed lines. This revision ships the Israel variants only.

pby-v3.2 is pby-v3.1 with the lines of 26 works removed after a rights re-check (16,191 plain lines and 20,878 pointed lines). No other line was changed.

The pby-v3.1 text files are filtered derivatives of [the original pby-v3 build](https://github.com/HeOCR/htext/blob/main/data/pby/v3/corpus_card.json).
HeOCR's corrected independent check found zero shared 6-grams across 16 evaluation pools for the pby-v3.1 files; pby-v3.2 only removes lines from them.
This check describes text overlap, not OCR performance.

| Text file | Lines | Bytes |
| --- | ---: | ---: |
| `pby_lines_il_plain_v3.txt` | 11,921,307 | 542,611,049 |
| `pby_lines_il_niqqud_v3.txt` | 1,651,833 | 117,638,407 |

## Works removed in this version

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

Each text file has a matching line index. [SHA256SUMS](SHA256SUMS) pins both.
Download the tagged revision on [Hugging Face](https://huggingface.co/datasets/HeOCR/htext-pby/tree/pby-v3.2).
Credit [Project Ben-Yehuda volunteers](https://benyehuda.org). The release is CC0 1.0.
