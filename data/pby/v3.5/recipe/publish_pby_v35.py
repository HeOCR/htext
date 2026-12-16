"""pby-v3.5: HF releases/pby-v3.5 + README in HeOCR/htext-pby (tag pby-v3.5, anonymous sha256 readback), then a new Zenodo
version after record 25306795 (pby-v3.4) with the same files (md5 read back), as pby-v3.4 was published; a delta that adds to pby-v3.4.
State ~/.config/heocr/pby-v3.5-state.json. Usage (HF_TOKEN, ZENODO_TOKEN from release.env in a subshell):
  publish_pby_v35.py RELEASE_DIR README.md (data/pby/v3.5/README.md is the published root README) hf|zenodo-draft|zenodo-publish"""
import copy, hashlib, json, os, sys, urllib.request, urllib.error
from pathlib import Path
P, README, step = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
repo, tag, prev = "HeOCR/htext-pby", "pby-v3.5", "25306795"
STATE = Path.home() / ".config/heocr/pby-v3.5-state.json"; st = json.loads(STATE.read_text()) if STATE.exists() else {}
save = lambda: STATE.write_text(json.dumps(st, indent=1))
files = sorted(f for f in P.iterdir() if f.is_file())
def h(p, a="sha256"):
    x = hashlib.new(a)
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): x.update(b)
    return x.hexdigest()
from htext.public_guard import assert_public_safe
assert_public_safe(files + [README], targets=[f"releases/{tag}/{f.name}" for f in files] + ["README.md"])
if step == "hf":
    from huggingface_hub import HfApi, CommitOperationAdd, hf_hub_download
    api = HfApi(token=os.environ["HF_TOKEN"])
    if not st.get("commit"):
        ops = [CommitOperationAdd(f"releases/{tag}/{f.name}", str(f)) for f in files] + [CommitOperationAdd("README.md", str(README))]
        c = api.create_commit(repo, ops, repo_type="dataset", parent_commit=api.dataset_info(repo).sha, commit_message=f"Publish {tag}")
        api.create_tag(repo, tag=tag, revision=c.oid, repo_type="dataset"); st["commit"] = c.oid; save()
    for f in files + [README]:
        name = "README.md" if f == README else f"releases/{tag}/{f.name}"
        g = hf_hub_download(repo, name, repo_type="dataset", revision=st["commit"], token=False, local_dir=str(P.parent / ".rb"))
        assert h(g) == h(f), f.name; os.remove(g)
    st["hf_verified"] = True; save(); print("hf verified", st["commit"])
    raise SystemExit
token = os.environ["ZENODO_TOKEN"]
def call(method, path, body=None, data=None, ctype="application/json"):
    url = "https://zenodo.org/api" + path
    if data is None and body is not None: data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method=method, headers={"Authorization": f"Bearer {token}", "Content-Type": ctype,
                                                                     "Accept": "application/vnd.inveniordm.v1+json"})
    if hasattr(data, "read"): req.add_header("Content-Length", str(os.fstat(data.fileno()).st_size))
    with urllib.request.urlopen(req, timeout=3600) as r:
        raw = r.read(); return json.loads(raw) if raw else {}
# Zenodo refuses empty files ("Empty files are not accepted"): the empty il_us files are on HF only; SHA256SUMS
# lists them with the empty-file sha256, and the record's description says so.
zfiles = [f for f in files + [README] if f.stat().st_size]
empty = [f.name for f in files if not f.stat().st_size]
if step == "zenodo-draft":
    assert st.get("hf_verified")
    if not st.get("zid"): st["zid"] = call("POST", f"/records/{prev}/versions")["id"]; save()
    rid = st["zid"]; want = {f.name: "md5:" + h(f, "md5") for f in zfiles}
    have = {e["key"]: e.get("checksum") for e in call("GET", f"/records/{rid}/draft/files").get("entries", [])}
    for k, v in have.items():
        if want.get(k) != v: call("DELETE", f"/records/{rid}/draft/files/{k}")
    for f in zfiles:
        if have.get(f.name) == want[f.name]: continue
        call("POST", f"/records/{rid}/draft/files", [{"key": f.name}])
        with open(f, "rb") as s: call("PUT", f"/records/{rid}/draft/files/{f.name}/content", data=s, ctype="application/octet-stream")
        call("POST", f"/records/{rid}/draft/files/{f.name}/commit"); print("uploaded", f.name, flush=True)
    got = {e["key"]: e["checksum"] for e in call("GET", f"/records/{rid}/draft/files")["entries"]}
    assert got == want, got
    m = copy.deepcopy(call("GET", f"/records/{prev}")["metadata"])
    hf = f"https://huggingface.co/datasets/{repo}/tree/{st['commit']}/releases/{tag}"
    body = README.read_text(encoding="utf-8").split("---\n", 2)[2]
    m.update(title=f"HText Project Ben-Yehuda {tag}", version=tag, publication_date="2026-12-16",
             description="".join(f"<p>{para.strip()}</p>" for para in body.split("\n\n") if para.strip()) + (f"<p>Empty files listed in SHA256SUMS and kept on Hugging Face only (Zenodo refuses empty files): {', '.join(empty)}.</p>" if empty else "")
             + f'<p><a href="{hf}">Hugging Face, identical files</a></p>')
    for r in m.get("related_identifiers", []):
        if "huggingface.co" in r["identifier"]: r["identifier"] = hf
    dr = call("GET", f"/records/{rid}/draft")
    if not dr.get("pids", {}).get("doi"): call("POST", f"/records/{rid}/draft/pids/doi"); dr = call("GET", f"/records/{rid}/draft")
    call("PUT", f"/records/{rid}/draft", {"metadata": m, "pids": dr["pids"], "files": {"enabled": True}, "access": {"record": "public", "files": "public"}})
    st["doi"] = dr["pids"]["doi"]["identifier"]; save(); print("drafted", st["doi"])
elif step == "zenodo-publish":
    if not st.get("published"): call("POST", f"/records/{st['zid']}/draft/actions/publish"); st["published"] = True; save()
    print("zenodo published", st["doi"])
