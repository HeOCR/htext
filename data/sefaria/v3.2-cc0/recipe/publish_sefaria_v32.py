"""sefaria-v3.2-cc0: HF releases/sefaria-v3.2-cc0 in HeOCR/htext-sefaria (tag, anonymous sha256 readback), then a new Zenodo
version after record 24583313 (sefaria-v3.1-cc0) with the ZIP (md5 read back). State ~/.config/heocr/sefaria-v3.2-state.json.
Usage (HF_TOKEN, ZENODO_TOKEN from release.env in a subshell): publish_sefaria_v32.py STAGE_DIR hf|zenodo"""
import copy, hashlib, json, os, sys, urllib.request
from pathlib import Path
P, step = Path(sys.argv[1]), sys.argv[2]; name = "sefaria-v3.2-cc0"; d = P / name; z = P / f"htext-{name}.zip"
repo, prev = "HeOCR/htext-sefaria", "24583313"
STATE = Path.home() / ".config/heocr/sefaria-v3.2-state.json"; st = json.loads(STATE.read_text()) if STATE.exists() else {}
save = lambda: STATE.write_text(json.dumps(st, indent=1))
def h(p, a="sha256"):
    x = hashlib.new(a)
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): x.update(b)
    return x.hexdigest()
files = sorted(d.iterdir())
from htext.public_guard import assert_public_safe
assert_public_safe(files + [z], targets=[f"releases/{name}/{f.name}" for f in files] + [z.name])
if step == "hf":
    from huggingface_hub import HfApi, CommitOperationAdd, hf_hub_download
    api = HfApi(token=os.environ["HF_TOKEN"])
    if not st.get("commit"):
        c = api.create_commit(repo, [CommitOperationAdd(f"releases/{name}/{f.name}", str(f)) for f in files], repo_type="dataset",
                              parent_commit=api.dataset_info(repo).sha,
                              commit_message=f"{name}: 1,582,594 lines from 324 more public-domain editions (adds to sefaria-v3.1-cc0)")
        api.create_tag(repo, tag=name, revision=c.oid, repo_type="dataset"); st["commit"] = c.oid; save()
    for f in files:
        g = hf_hub_download(repo, f"releases/{name}/{f.name}", repo_type="dataset", revision=st["commit"], token=False, local_dir=str(P / ".rb"))
        assert h(g) == h(f), f.name; os.remove(g)
    st["hf_verified"] = True; save(); print("hf verified", st["commit"]); raise SystemExit
token = os.environ["ZENODO_TOKEN"]
def call(method, path, body=None, data=None, ctype="application/json"):
    if data is None and body is not None: data = json.dumps(body).encode()
    req = urllib.request.Request("https://zenodo.org/api" + path, data=data, method=method,
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": ctype, "Accept": "application/vnd.inveniordm.v1+json"})
    if hasattr(data, "read"): req.add_header("Content-Length", str(os.fstat(data.fileno()).st_size))
    with urllib.request.urlopen(req, timeout=3600) as r:
        raw = r.read(); return json.loads(raw) if raw else {}
assert st.get("hf_verified")
if not st.get("zid"): st["zid"] = call("POST", f"/records/{prev}/versions")["id"]; save()
rid, key, want = st["zid"], z.name, "md5:" + h(z, "md5")
have = {e["key"]: e.get("checksum") for e in call("GET", f"/records/{rid}/draft/files").get("entries", [])}
for k, v in have.items():
    if k != key or v != want: call("DELETE", f"/records/{rid}/draft/files/{k}")
if have.get(key) != want:
    call("POST", f"/records/{rid}/draft/files", [{"key": key}])
    with open(z, "rb") as s: call("PUT", f"/records/{rid}/draft/files/{key}/content", data=s, ctype="application/octet-stream")
    call("POST", f"/records/{rid}/draft/files/{key}/commit")
assert {e["key"]: e["checksum"] for e in call("GET", f"/records/{rid}/draft/files")["entries"]} == {key: want}
m = copy.deepcopy(call("GET", f"/records/{prev}")["metadata"])
hf = f"https://huggingface.co/datasets/{repo}/tree/{st['commit']}/releases/{name}"
m.update(title="htext Sefaria v3.2: more public-domain Hebrew training lines (HeOCR)", version=name, publication_date="2026-12-16",
         description=("<p>1,582,594 Hebrew OCR training lines (plain 1,552,645; pointed 29,949) from 324 public-domain and CC0 "
                      "editions in Sefaria. <b>This version adds to sefaria-v3.1-cc0 and does not replace it; use both.</b> It holds the "
                      "editions v3 left out only because the editor was anonymous or their death year unknown, or because a "
                      "licence field disagreed. Editions dated after 1955 and editors who died after 1955 stay out, and works "
                      "held out whole for HeOCR evaluation are dropped. Lines already in sefaria-v3.1-cc0 or pby-v3.4 are removed. "
                      "The attached ZIP holds the line files, line and rights indexes (each edition's licence, credit and source), "
                      f'NOTICE, README, corpus card and SHA256SUMS.</p><p><a href="{hf}">Hugging Face, identical package files</a></p>'))
for r in m.get("related_identifiers", []):
    if "huggingface.co" in r["identifier"]: r["identifier"] = hf
dr = call("GET", f"/records/{rid}/draft")
if not dr.get("pids", {}).get("doi"): call("POST", f"/records/{rid}/draft/pids/doi"); dr = call("GET", f"/records/{rid}/draft")
call("PUT", f"/records/{rid}/draft", {"metadata": m, "pids": dr["pids"], "files": {"enabled": True}, "access": {"record": "public", "files": "public"}})
st["doi"] = dr["pids"]["doi"]["identifier"]; save()
if not st.get("published"): call("POST", f"/records/{rid}/draft/actions/publish"); st["published"] = True; save()
print("zenodo published", st["doi"])
