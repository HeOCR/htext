"""Fetch the Sefaria versions held out of htext v3 only because a creator died in 1956 (free as of 2027, rights hold v14)
and write a sources add-file. Based on data/sefaria/v3.2-cc0/recipe/fetch_sefaria_add.py.
Usage: python -I fetch_sefaria_1956.py SOURCES_V3 OUT_DIR SOURCES_OUT"""
import hashlib, json, os, sys, time, urllib.parse as u, urllib.request, urllib.error
src, out_dir, sources_out = sys.argv[1], sys.argv[2], sys.argv[3]
UA = {"User-Agent": "research-crawler/1.0"}
OK = {"CC0", "Public Domain"}
def get(url):
    for attempt in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404): return None
            time.sleep(2 ** attempt)
        except Exception: time.sleep(2 ** attempt)
    return None
os.makedirs(f"{out_dir}/versions", exist_ok=True)
d = json.load(open(src, encoding="utf-8")); works, report = [], {"released": [], "kept_out": []}
for w in d["works"]:
    new = []
    for v in w["versions"]:
        b = v["rights"].get("basis", "")
        if v["rights"].get("pass") or not b.startswith("author_died_after_1955:") or not b.endswith(":1956"): continue
        export = "https://storage.googleapis.com/sefaria-export/json/" + "/".join(u.quote(x) for x in w["categories"] + [w["title"], "Hebrew", v["versionTitle"] + ".json"])
        raw = get(export); url, via = export, "export"
        doc = json.loads(raw) if raw else None
        if doc is not None and (doc.get("versionTitle") != v["versionTitle"] or doc.get("license") not in OK): doc = None
        if doc is None:
            url = ("https://www.sefaria.org/api/v3/texts/" + u.quote(w["title"].replace(" ", "_")) + "?version=" + u.quote("hebrew|" + v["versionTitle"]) + "&fill_in_missing_segments=0&return_format=text_only")
            api = get(url)
            got = [x for x in json.loads(api).get("versions", []) if x.get("versionTitle") == v["versionTitle"]] if api else []
            if len(got) != 1: report["kept_out"].append([w["title"], v["versionTitle"], "not_fetchable"]); continue
            doc = {"title": w["title"], "versionTitle": v["versionTitle"], "license": got[0].get("license") or v["license"], "language": "he", "text": got[0].get("text"), "_converted_from": "sefaria api v3 text_only"}
            raw = json.dumps(doc, ensure_ascii=False).encode("utf-8"); via = "api"
        if doc["license"] not in OK: report["kept_out"].append([w["title"], v["versionTitle"], f"licence:{doc['license']}"]); continue
        name = "versions/" + hashlib.sha1(url.encode()).hexdigest() + ".json"
        open(f"{out_dir}/{name}", "wb").write(raw)
        new.append({"versionTitle": v["versionTitle"], "license": doc["license"], "lane": "cc0", "versionSource": v.get("versionSource"), "role": "main", "file": name,
                    "sha256": hashlib.sha256(raw).hexdigest(), "url": url, "fetched_via": via, "rights": {"pass": True, "basis": f"creator_died_1956_free_as_of_2027:rights_hold_v14:{b}"}})
        report["released"].append([w["title"], v["versionTitle"], b, via])
    if new: works.append({k: w[k] for k in ("title", "heTitle", "categories", "tags", "aramaic_heavy") if k in w} | {"versions": new})
out = {"schema": d["schema"], "export": d["export"], "derived_from": {"file": "data/sefaria/v3/sources.v3.json", "sha256": hashlib.sha256(open(src, "rb").read()).hexdigest()},
       "rights_rule": "Rights hold v14 (restricted-eval c1e8afe5, #4951, 2027-01-01; names J. D. Eisenstein, d. 17 May 1956): a creator who died in 1956 is public domain in Israel from 1 January 2027; only versions held out of v3 for that alone are added.",
       "works": works, "report": report}
json.dump(out, open(sources_out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(report, ensure_ascii=False))
