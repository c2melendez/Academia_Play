"""SCI read-only observation of existing native TR324 receipts and frozen sources.
No new native execution, no global denominator inference, no promotion or REUSE.
"""
import base64
import hashlib
import io
import json
import re
import zipfile
from collections import Counter
from datetime import datetime, timezone
from urllib.parse import urlencode
from adm_evidence import SCI_REPOS, get_json, get_bytes, read_archive, unique, need, SHA, HEX, MAX_BYTES

BRANCH="qa/syntax-audit-in625-a1"
SOURCE_DIR="qa/certification/legacy_sources"
MANIFEST=SOURCE_DIR+"/MANIFEST.json"
CHECKPOINT="qa/certification/continuity.json"
WORKFLOW=".github/workflows/certification-tr324-v2.yml"
KEYS={"IN625","IN309","AS114","AS229","TR324","LER","MV153","EDCX","GR519"}
STATES={"REVIEW_TEST_OK","REVIEW_CONTEXT_ONLY","REVIEW_NO_MAPPED_TEST","REVIEW_CAPABILITY_NEGATIVE","REVIEW_SKIPPED","FAIL_OBSERVED"}

def pinned_json(repo,path,sha,get):
    item=get(repo,"contents/"+path+"?"+urlencode({"ref":sha}))
    need(item.get("encoding")=="base64","unsupported pinned content")
    raw=base64.b64decode("".join(item["content"].split()),validate=True)
    blob=hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest()
    need(blob==item.get("sha"),"pinned blob mismatch")
    return json.loads(raw),blob

def manifest_index(rows):
    need(isinstance(rows,list) and len(rows)==9,"incomplete SCI manifest")
    out={};files=set()
    for r in rows:
        name=r["canonical_gz"];key=r["key"];digest=r["sha256_raw"];size=r["bytes_raw"]
        need(key in KEYS and key not in out and isinstance(name,str) and re.fullmatch(r"[a-zA-Z0-9_]+\.md\.gz",name) and name not in files,
             "invalid or duplicate source")
        need(isinstance(digest,str) and HEX.fullmatch(digest) and type(size) is int and size>0,"invalid source fingerprint")
        files.add(name);out[key]={"file":name,"sha256":digest,"bytes":size}
    return out

def source_blobs(repo,sha,manifest,get):
    rows=get(repo,"contents/"+SOURCE_DIR+"?"+urlencode({"ref":sha}))
    names={r["file"] for r in manifest.values()}|{"MANIFEST.json"}
    need(isinstance(rows,list),"source directory unavailable")
    out={}
    for r in rows:
        if r.get("name") not in names:continue
        need(r["name"] not in out and r.get("type")=="file" and SHA.fullmatch(r.get("sha","")),"invalid source blob")
        out[r["name"]]=r["sha"]
    need(set(out)==names,"incomplete frozen source blobs")
    return out

def verify_report(report,repo,sha,run,receipt,manifest,raw,digest):
    product=repo.rsplit("-",1)[1]
    need(report.get("schema")=="certification-observation-v2" and report.get("matrix")=="TR324" and report.get("product")==product
         and report.get("sha")==sha and str(report.get("run"))==str(run) and str(report.get("attempt"))=="1",
         "native report identity mismatch")
    need(report.get("sources")==manifest,"native source manifest mismatch")
    need(report.get("certification_pass_count")==0 and receipt.get("certification_pass_count")==0,"unsupported certification authority")
    rows=unique(report["rows"])
    need(len(rows)==324,"incomplete TR324 cohort")
    for i,r in rows.items():
        need(r.get("matrix")=="TR324" and r.get("source_sha256")==manifest["TR324"]["sha256"]
             and isinstance(r.get("fixture_row_sha256"),str) and HEX.fullmatch(r["fixture_row_sha256"])
             and r.get("certification")=="REVIEW" and r.get("observation") in STATES,"invalid diagnostic row")
    counts=dict(Counter(r["observation"] for r in rows.values()))
    failures=sorted(i for i,r in rows.items() if r["observation"]=="FAIL_OBSERVED")
    need(report["counts"]==counts==receipt["counts"] and sorted(receipt["fail_ids"])==failures,"diagnostic count mismatch")
    need(type(report["test_exit_code"]) is int and report["test_exit_code"]>=0,"invalid test exit code")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        members=z.infolist()
        need(sum(x.file_size for x in members)<=MAX_BYTES,"archive too large")
        xml=[x for x in members if not x.is_dir() and x.filename.split("/")[-1]=="tr324.xml"]
        need(len(xml)==1,"missing or ambiguous JUnit")
        junit=hashlib.sha256(z.read(xml[0])).hexdigest()
    need(junit==report["junit_sha256"]==receipt["junit_sha256"],"JUnit digest mismatch")
    need(digest=="sha256:"+receipt["artifact_sha256"],"ledger artifact digest mismatch")
    return {"counts":counts,"fail_ids":failures,"diagnostic_ids":len(rows),"native_exit_code":report["test_exit_code"],
            "certification_pass_count":0,"junit_sha256":junit}

def observe_member(repo,get=get_json,fetch=get_bytes):
    need(repo in SCI_REPOS,"unknown SCI repository")
    meta=get(repo,"")
    need(meta.get("full_name")==repo,"repository identity mismatch")
    ref="git/ref/heads/"+BRANCH
    head=get(repo,ref)["object"]["sha"];need(SHA.fullmatch(head),"invalid canonical HEAD")
    cp,cpblob=pinned_json(repo,CHECKPOINT,head,get)
    need(cp.get("repository")==repo and cp.get("canonical_branch")==BRANCH and cp.get("global_certification")=="OPEN",
         "unsupported SCI continuity")
    receipt=cp["pending_tr324_v2"]["tr324_observations"]
    sha=receipt["sha"];run=receipt["run_id"];aid=receipt["artifact_id"]
    need(SHA.fullmatch(sha) and type(run) is int and run>0 and type(aid) is int and aid>0,"invalid native receipt")
    manifest,mb=pinned_json(repo,MANIFEST,head,get)
    index=manifest_index(manifest)
    current=source_blobs(repo,head,index,get)
    need(current["MANIFEST.json"]==mb and current==source_blobs(repo,sha,index,get),"source identity changed since native verification")
    r=get(repo,f"actions/runs/{run}")
    need(r.get("id")==run and r.get("head_sha")==sha and r.get("head_branch")==BRANCH and r.get("event")=="push"
         and r.get("path","").split("@",1)[0]==WORKFLOW and r.get("run_attempt")==1 and r.get("status")=="completed"
         and r.get("conclusion") in ("success","failure") and (r.get("repository") or {}).get("full_name")==repo,
         "native run provenance mismatch")
    page=get(repo,f"actions/runs/{run}/attempts/1/jobs?per_page=100")
    jobs=page["jobs"];need(page["total_count"]==len(jobs),"incomplete job list")
    matches=[j for j in jobs if j["name"]=="observations"]
    need(len(matches)==1 and matches[0]["conclusion"]==r["conclusion"],"native job mismatch")
    job=matches[0];jid=job["id"]
    steps=job["steps"]
    for name,allowed in (("Run actions/checkout@v4",("success",)),("Validate frozen sources and mapping",("success",)),
                         ("Execute existing trig suites",("success","failure")),("Generate observations (not certification)",("success","failure")),
                         ("Run actions/upload-artifact@v4",("success",))):
        found=[s for s in steps if s["name"]==name]
        need(len(found)==1 and found[0]["conclusion"] in allowed,"missing or invalid native step: "+name)
    log=fetch(repo,f"actions/jobs/{jid}/logs").decode("utf-8")
    lines=log.splitlines()
    hits=[lines[i+1].split()[-1] for i,line in enumerate(lines[:-1]) if "git log -1 --format=%H" in line and lines[i+1].split()]
    need(hits==[sha],"actual checkout log mismatch")
    product=repo.rsplit("-",1)[1];name=f"tr324-{product}-observations"
    page=get(repo,f"actions/runs/{run}/artifacts?"+urlencode({"name":name,"per_page":100}))
    arts=page["artifacts"];need(page["total_count"]==len(arts)==1,"missing or ambiguous native artifact")
    a=arts[0];ar=a["workflow_run"]
    need(a["id"]==aid and a["name"]==name and not a["expired"] and ar["id"]==run and ar["head_sha"]==sha
         and ar["repository_id"]==meta["id"],"native artifact provenance mismatch")
    raw=fetch(repo,f"actions/artifacts/{aid}/zip")
    report=read_archive(raw,a["digest"],["tr324.json"])["tr324.json"]
    diagnostic=verify_report(report,repo,sha,run,receipt,index,raw,a["digest"])
    need(get(repo,ref)["object"]["sha"]==head,"canonical HEAD moved during observation")
    return {"repository":repo,"current_head":head,"execution_checkout":sha,"source_manifest_blob":mb,"checkpoint_blob":cpblob,
            "source_families_verified":len(index),"sources":index,"source_blobs":current,"source_identity_unchanged":True,
            "global_certification":cp["global_certification"],"global_denominator":None,"global_accepted":None,
            "native_diagnostic":diagnostic,"native_run_conclusion":r["conclusion"],"run_id":run,"job_id":jid,
            "artifact_id":aid,"artifact_digest":a["digest"],"blockers":[{"id":b["id"],"status":b["status"]} for b in cp["blockers"]],
            "next_action":cp["next_action"]["id"],"decision":"MEASURE",
            "limits":"Source identity and historical TR324 diagnosis only; current motor equivalence, all unique IDs, required layers and integral PASS not established."}

def capture(observe=observe_member):
    members={};errors={}
    for repo in SCI_REPOS:
        try:members[repo]=observe(repo)
        except Exception as exc:errors[repo]={"status":"UNKNOWN","reason":str(exc) if isinstance(exc,ValueError) else ("HTTP "+str(exc.code) if hasattr(exc,"code") else type(exc).__name__)}
    pair=None
    if len(members)==2:
        a,b=(members[x] for x in SCI_REPOS)
        pair={"matching_source_hashes":sorted(k for k in KEYS if a["sources"][k]["sha256"]==b["sources"][k]["sha256"]),
              "certification_transfer":False,"global_denominator":None}
    return {"authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE","observed_at":datetime.now(timezone.utc).isoformat(),
            "members":members,"errors":errors,"pair":pair}

if __name__=="__main__":
    print(json.dumps(capture(),ensure_ascii=False,indent=2))
