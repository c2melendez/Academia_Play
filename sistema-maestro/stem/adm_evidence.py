"""STEM-05/06/08: observe existing ADM CI artifacts; no dispatch, PASS or REUSE.
Requires read access to public GitHub Actions artifacts. Never substitutes a PR
merge checkout for the current main push. Output contains only IDs and hashes.
"""
import argparse
import hashlib
import io
import json
import os
import re
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from pace import summarize

PLAY="c2melendez/desafio-gramatical"
SIM="c2melendez/academia-paa-phuma"
SCOPE="MAT-ARIT-01"
IDENTITY="d85040f0457a6411b3e1e9e44b42ed78d11ad4b6"
WORKFLOWS={PLAY:419377167,SIM:420101178}
JOBS={PLAY:("verificar",("STEM-05 - conservar cola incremental por ID y hash","STEM PHUMA Pair - exportar huellas MAT-ARIT-01","Conservar índice PHUMA Pair sin claves")),SIM:("validate",("Measure PHUMA pair baseline without granting semantic PASS",))}
FILES={PLAY:{"phuma-rdg-incremental-work-queue":["qa-rdg-work-queue.json"],"phuma-pair-operations-index":["phuma-pair-operations-index.json"]},SIM:{"m0-verification":["phuma-certification-continuity.json","phuma-pair-operations-index.json"]}}
SHA=re.compile(r"[0-9a-f]{40}")
HEX=re.compile(r"[0-9a-f]{64}")
MAX_BYTES=24*1024*1024

def need(ok,message):
    if not ok: raise ValueError(message)

def hash_json(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

def get_bytes(repo,path):
    need(repo in WORKFLOWS,"unknown repository")
    request=urllib.request.Request("https://api.github.com/repos/"+repo+("/"+path if path else ""),headers={"Accept":"application/vnd.github+json","User-Agent":"stem-adm-observer","X-GitHub-Api-Version":"2022-11-28"})
    token=os.environ.get("GITHUB_TOKEN")
    if token:
        # Do not forward credentials to signed artifact redirect hosts.
        request.add_unredirected_header("Authorization","Bearer "+token)
    with urllib.request.urlopen(request,timeout=20) as response:
        raw=response.read(MAX_BYTES+1)
    need(len(raw)<=MAX_BYTES,"response too large")
    return raw

def get_json(repo,path):
    return json.loads(get_bytes(repo,path))

def read_archive(raw,digest,wanted):
    need(isinstance(digest,str) and digest=="sha256:"+hashlib.sha256(raw).hexdigest(),"artifact digest mismatch")
    result={}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        files=z.infolist()
        need(sum(f.file_size for f in files)<=MAX_BYTES,"archive too large")
        for name in wanted:
            matches=[f for f in files if not f.is_dir() and f.filename.split("/")[-1]==name]
            need(len(matches)==1,"missing or ambiguous artifact member "+name)
            result[name]=json.loads(z.read(matches[0]))
    return result

def unique(rows):
    result={}
    need(isinstance(rows,list),"invalid rows")
    for r in rows:
        i=r.get("id")
        need(isinstance(i,str) and bool(i.strip()) and i not in result,"duplicate or invalid ID")
        result[i]=r
    need(bool(result),"empty cohort")
    return result

def identity_index(data,repo,sha):
    need(data.get("repository")==repo and data.get("checkout")==sha and data.get("scope")==SCOPE and data.get("schema")==1 and data.get("status")=="SCREEN_ONLY" and data.get("identity_revision")==IDENTITY,"identity scope/checkout mismatch")
    records=unique(data["records"])
    for r in records.values():
        need(all(isinstance(r.get(k),str) and HEX.fullmatch(r[k]) for k in ("prompt_sha256","stimulus_sha256")),"invalid identity hash")
    return {i:{k:r[k] for k in ("id","prompt_sha256","stimulus_sha256")} for i,r in records.items()}

def project(repo,sha,files,provenance):
    identity=identity_index(files["phuma-pair-operations-index.json"],repo,sha)
    if repo==PLAY:
        queue=files["qa-rdg-work-queue.json"]
        fronts=[f for f in queue["fronts"] if f["block_id"]==SCOPE]
        need(len(fronts)==1,"missing or duplicate P2 front")
        front=fronts[0]; rows=unique(front["entries"]); c=front["counts"]
        need(set(rows)==set(identity) and len(rows)==450,"Play identity/queue cohort mismatch")
        need(c["selected"]==len(rows) and c["new_pass"]==0,"unexpected Play counts")
        accepted=[]
        for i,r in rows.items():
            need(r["queue"] in ("EVIDENCIA_VIGENTE","REVALIDACION","REVISION_SEMANTICA"),"unknown Play queue state")
            need(isinstance(r.get("content_sha256"),str) and HEX.fullmatch(r["content_sha256"]),"invalid content digest")
            if r["queue"]=="EVIDENCIA_VIGENTE":
                need(r["content_sha256"]==r["live_content_sha256"] and not r["reasons"] and r["ledger"],"inconsistent current evidence")
                accepted.append(i)
        need(c["reusable"]==len(accepted) and c["registered_pass"]>=len(accepted) and c["review"]+c["revalidation"]+c["reusable"]==len(rows),"Play count mismatch")
        extra={"registered_pass":c["registered_pass"],"revalidation":c["revalidation"],"review":c["review"]}
    else:
        queue=files["phuma-certification-continuity.json"]
        need(queue.get("checkout")==sha and queue.get("schema")==1 and queue.get("semanticPromotionAuthorized") is False,"Sim queue checkout/schema mismatch")
        all_rows=unique(queue["entries"]); c=queue["counts"]
        need(c["selected"]==len(all_rows) and c["semantic_pass"]==0 and all(r["semantic_status"]=="REVIEW" for r in all_rows.values()),"unsupported Sim semantic ledger; review new schema")
        rows={i:r for i,r in all_rows.items() if (r.get("area"),r.get("topic"),r.get("subtopic"))==("matematicas","Aritmética","Operaciones")}
        need(set(rows)==set(identity),"Sim identity/queue cohort mismatch")
        accepted=[]
        extra={"registered_pass":0,"review":len(rows),"numeric_checks_reusable":sum(r["technical_check"]=="REUSE_VERIFIED_CHECK" for r in rows.values()),"numeric_checks_not_semantic":True}
    return {"repository":repo,"scope":SCOPE,"criterion":"PASS_SEMANTIC","checkout":sha,
            "cohort_sha256":hash_json({"scope":SCOPE,"criterion":"PASS_SEMANTIC","repository":repo,"ids":sorted(rows)}),
            "denominator":len(rows),"accepted_ids":sorted(accepted),"counts":extra,
            "identity_revision":IDENTITY,"identity":list(identity.values()),"provenance":provenance}

def observe_member(repo,get=get_json,fetch=get_bytes):
    # Resolve current main through provider, not a cached event SHA.
    meta=get(repo,"")
    need(meta.get("full_name")==repo and meta.get("default_branch")=="main","repository/default branch mismatch")
    sha=get(repo,"git/ref/heads/main")["object"]["sha"]
    need(isinstance(sha,str) and SHA.fullmatch(sha),"invalid head")
    p=get(repo,"actions/workflows/"+str(WORKFLOWS[repo])+"/runs?"+urlencode({"head_sha":sha,"event":"push","branch":"main","per_page":100}))
    runs=p["workflow_runs"]
    need(p["total_count"]<=len(runs),"incomplete run page")
    rows=[r for r in runs if r.get("head_sha")==sha and r.get("head_branch")=="main" and r.get("event")=="push" and r.get("workflow_id")==WORKFLOWS[repo] and (r.get("repository") or {}).get("full_name")==repo]
    need(bool(rows),"no current push run")
    run=max(rows,key=lambda r:(r["created_at"],r["id"]))
    need(run.get("status")=="completed" and run.get("conclusion")=="success","current run not successful")
    run_id,attempt=run["id"],run["run_attempt"]
    need(type(run_id) is int and run_id>0 and type(attempt) is int and attempt==1,"rerun requires artifact-attempt reconciliation")
    p=get(repo,f"actions/runs/{run_id}/attempts/{attempt}/jobs?per_page=100")
    need(p["total_count"]<=len(p["jobs"]),"incomplete job page")
    name,required=JOBS[repo]
    jobs=[j for j in p["jobs"] if j["name"]==name]
    need(len(jobs)==1 and jobs[0]["conclusion"]=="success","missing successful producer")
    job=jobs[0]
    for step in required:
        hits=[s for s in job["steps"] if s["name"]==step]
        need(len(hits)==1 and hits[0]["conclusion"]=="success","missing successful producer step")
    artifacts=[]; merged={}
    for artifact_name,wanted in FILES[repo].items():
        p=get(repo,f"actions/runs/{run_id}/artifacts?"+urlencode({"name":artifact_name,"per_page":100}))
        rows=p["artifacts"]; need(p["total_count"]==len(rows)==1,"missing/ambiguous artifact")
        a=rows[0]; w=a["workflow_run"]
        need(a["name"]==artifact_name and not a["expired"] and w["id"]==run_id and w["head_sha"]==sha and w.get("repository_id")==meta["id"],"artifact provenance mismatch")
        artifact_id=a["id"]; need(type(artifact_id) is int and artifact_id>0,"invalid artifact ID")
        merged.update(read_archive(fetch(repo,f"actions/artifacts/{artifact_id}/zip"),a["digest"],wanted))
        artifacts.append({"id":artifact_id,"name":artifact_name,"digest":a["digest"]})
    need(get(repo,"git/ref/heads/main")["object"]["sha"]==sha,"head moved during observation")
    return project(repo,sha,merged,{"run_id":run_id,"attempt":attempt,"job_id":job["id"],"artifacts":artifacts,"event":"push"})

def screen(a,b):
    need(a["identity_revision"]==b["identity_revision"],"identity revisions differ")
    result={}
    for k in ("prompt_sha256","stimulus_sha256"):
        left={};right={}
        for row in a["identity"]:left.setdefault(row[k],[]).append(row["id"])
        for row in b["identity"]:right.setdefault(row[k],[]).append(row["id"])
        result[k]=[{"hash":h,"play_ids":sorted(left[h]),"sim_ids":sorted(right[h])} for h in sorted(left.keys()&right.keys())]
    return {"status":"EXACT_SCREEN_ONLY","matches":result,"semantic_originality_verified":False,"limitations":"Play game models only, not RDG or exam; Sim legacy bank; no structural or semantic clearance"}

def capture(observe=observe_member):
    members={};errors={}
    for repo in (PLAY,SIM):
        try: members[repo]=observe(repo)
        except Exception as exc:
            errors[repo]={"type":type(exc).__name__,"status":"UNKNOWN","reason":str(exc) if isinstance(exc,ValueError) else "HTTP "+str(exc.code) if hasattr(exc,"code") else "provider or artifact unavailable"}
    if len(members)==2 and any(members[r]["repository"]!=r for r in members): raise ValueError("member identity mismatch")
    return {"schema":1,"observed_at":datetime.now(timezone.utc).isoformat(),"authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE","members":members,"errors":errors,
            "pair_screen":screen(members[PLAY],members[SIM]) if len(members)==2 else None}

def windows(before,after):
    need(all(s.get("schema")==1 and s.get("authority")=="OBSERVATION_ONLY_NO_PASS_NO_REUSE" for s in (before,after)),"unsupported capture")
    result=[]
    for repo,current in after["members"].items():
        old=before["members"].get(repo)
        if not old or old["checkout"]==current["checkout"] or old["cohort_sha256"]!=current["cohort_sha256"] or old["denominator"]!=current["denominator"]:continue
        result.append({"line":"ADM","repository":repo,"scope":SCOPE,"criterion":"PASS_SEMANTIC","cohort_sha256":current["cohort_sha256"],"denominator":current["denominator"],
                       "before_sha":old["checkout"],"after_sha":current["checkout"],"source_kind":"REVIEWED_LOCAL_LEDGER","evidence_ref":f"GitHub run {old['provenance']['run_id']} -> {current['provenance']['run_id']}",
                       "start":before["observed_at"],"end":after["observed_at"],"accepted_before":old["accepted_ids"],"accepted_after":current["accepted_ids"]})
    # No mapping hash: objective equivalence still needs independent review.
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous",type=Path,help="Previous independently verified capture (optional)")
    args=parser.parse_args()
    result=capture()
    if args.previous:
        data=windows(json.loads(args.previous.read_text(encoding="utf-8")),result)
        result["pace"]=summarize({"windows":data})
    print(json.dumps(result,ensure_ascii=False,indent=2))
    # Advisory only. Unknown evidence cannot become a certification or block unrelated work.
    return 0

if __name__=="__main__":
    raise SystemExit(main())
