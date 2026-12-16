"""Stage sefaria-v3.2-cc0 (delta to sefaria-v3.1-cc0) for HF and Zenodo with the v3.1 staging code: README.md,
NOTICE.md, SHA256SUMS and a deterministic ZIP. Usage: stage_v32.py BUILD_DIR OUT_DIR"""
import sys
from pathlib import Path
src = (Path(__file__).parents[2] / "v3/recipe/stage_v31.py").read_text()
src = src[:src.index('S = "Text from Sefaria')]
build, out = Path(sys.argv[1]), Path(sys.argv[2])
g = {"__name__": "stage_v31"}; sys.argv = [sys.argv[0], str(build.parent), str(out)]; exec(compile(src, "stage_v31.py", "exec"), g)
S = "Text from Sefaria (https://www.sefaria.org) and the editions it credits."
g["package"]("sefaria-v3.2-cc0", build, "cc0", "htext Sefaria v3.2 (cc0): more public-domain Hebrew training lines",
    "Hebrew and Aramaic text lines for OCR training from 324 public-domain and CC0 editions in Sefaria (1,582,594 lines), "
    "cut to printed-line lengths. **v3.2 adds to sefaria-v3.1-cc0; it does not replace it. Use both.** It holds the "
    "editions v3 left out only because the editor was anonymous or their death year unknown, or because a licence "
    "field disagreed (Shay 2026-12-16 over-caution release). Editions dated after 1955 and editors who died after "
    "1955 stay out. Lines already in sefaria-v3.1-cc0 or pby-v3.4 are removed.",
    "sefaria_rights_index.v3.jsonl.gz", S,
    extra=" Works held out whole by an evaluation set are dropped (reservations v18: Leket Yosher).")
