"""Fetch the Sefaria versions released by the Shay 2026-12-16 over-caution decision and write a sources file.

Usage: python -I fetch_sefaria_add.py SOURCES_V3 OUT_DIR SOURCES_OUT
"""
import hashlib, json, sys, time, urllib.parse as u, urllib.request, urllib.error

src, out_dir, sources_out = sys.argv[1], sys.argv[2], sys.argv[3]
UA = {"User-Agent": "research-crawler/1.0"}
LATE = {("Ruth Rabbah (Lerner)", "Midrash Ruth Rabbah, edited by Prof. Meron Bialik Lerner, 1971"),
        ("Yosher Divrei Emet", "Monsey, New York, 1993")}
OK_LABELS = {"CC0", "Public Domain", "CC-BY", "CC-BY-SA"}


CACHE = {}


def get(url):
    import os
    cached = f"{out_dir}/versions/" + hashlib.sha1(url.encode()).hexdigest() + ".json"
    if os.path.exists(cached) and "storage.googleapis" in url:
        return open(cached, "rb").read()
    for attempt in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                return None
            time.sleep(2 ** attempt)
        except Exception:
            time.sleep(2 ** attempt)
    print(f"fetch failed: {url}", flush=True)
    return None


d = json.load(open(src, encoding="utf-8"))
works, ledger, report = [], [], {"released": [], "kept_out": []}
for w in d["works"]:
    new = []
    for v in w["versions"]:
        basis = v["rights"].get("basis", "")
        if v["rights"].get("pass"):
            continue
        kind = basis.split(":")[0]
        if kind in ("anonymous_date_unknown_or_late", "author_death_unknown"):
            if (w["title"], v["versionTitle"]) in LATE:
                report["kept_out"].append([w["title"], v["versionTitle"], "edition_published_after_1955"]); continue
        elif kind == "licence_mismatch":
            api, filelab = basis.split(":api=")[1].split(":file=")
            if api not in OK_LABELS or filelab not in OK_LABELS | {"unknown", "None"} or (filelab in OK_LABELS and filelab != api and not {api, filelab} <= {"CC0", "Public Domain"}):
                report["kept_out"].append([w["title"], v["versionTitle"], basis]); continue
        else:
            report["kept_out"].append([w["title"], v["versionTitle"], basis]); continue
        export = "https://storage.googleapis.com/sefaria-export/json/" + "/".join(
            u.quote(x) for x in w["categories"] + [w["title"], "Hebrew", v["versionTitle"] + ".json"])
        raw = get(export)
        via, url = "export", export
        doc = json.loads(raw) if raw else None
        if doc is not None and (doc.get("versionTitle") != v["versionTitle"] or doc.get("license") not in OK_LABELS):
            doc = None  # label missing or different in the export file: use the live API label
        if doc is None:
            url = ("https://www.sefaria.org/api/v3/texts/" + u.quote(w["title"].replace(" ", "_")) + "?version="
                   + u.quote("hebrew|" + v["versionTitle"]) + "&fill_in_missing_segments=0&return_format=text_only")
            api = get(url)
            if api is None:
                report["kept_out"].append([w["title"], v["versionTitle"], "not_fetchable"]); continue
            got = [x for x in json.loads(api).get("versions", []) if x.get("versionTitle") == v["versionTitle"]]
            if len(got) != 1:
                report["kept_out"].append([w["title"], v["versionTitle"], "api_version_not_found"]); continue
            doc = {"title": w["title"], "versionTitle": v["versionTitle"], "license": got[0].get("license") or v["license"],
                   "language": "he", "text": got[0].get("text"), "_converted_from": "sefaria api v3 text_only"}
            raw = json.dumps(doc, ensure_ascii=False).encode("utf-8")
            via = "api"
        if doc["license"] not in OK_LABELS:
            report["kept_out"].append([w["title"], v["versionTitle"], f"licence:{doc['license']}"]); continue
        name = "versions/" + hashlib.sha1(url.encode()).hexdigest() + ".json"
        open(f"{out_dir}/{name}", "wb").write(raw)
        sha = hashlib.sha256(raw).hexdigest()
        lane = {"CC0": "cc0", "Public Domain": "cc0", "CC-BY": "by", "CC-BY-SA": "by-sa"}[doc["license"]]
        new.append({"versionTitle": v["versionTitle"], "license": doc["license"], "lane": lane, "versionSource": v.get("versionSource"),
                    "role": "main", "file": name, "sha256": sha, "url": url, "fetched_via": via,
                    "rights": {"pass": True, "basis": f"released_overcaution_1216:{basis}"}})
        report["released"].append([w["title"], v["versionTitle"], basis, via])
        time.sleep(0.3)
    if new:
        for i, x in enumerate(new):
            x["role"] = "main" if i == 0 else "additional"
        works.append({k: w[k] for k in ("title", "heTitle", "categories", "tags", "aramaic_heavy") if k in w} | {"versions": new})
out = {"schema": d["schema"], "export": d["export"], "derived_from": {"file": "data/sefaria/v3/sources.v3.json",
       "sha256": hashlib.sha256(open(src, "rb").read()).hexdigest()},
       "rights_rule": "Shay 2026-12-16 over-caution release (overcaution-1216.json): versions left out of v3 only for anonymous or unknown-death creators, and licence-field mismatches whose labels are CC0/PD/CC-BY/CC-BY-SA, are released; editions dated after 1955 and creators who died after 1955 stay out",
       "works": works, "report": report}
json.dump(out, open(sources_out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(report["released"]), "released;", len(report["kept_out"]), "kept out")
