"""SCI read-only observation of existing native TR324 receipts and frozen sources.
No new native execution, no global denominator inference, no promotion or REUSE.
"""
import base64
import hashlib
import gzip
import io
import json
import re
import zipfile
from collections import Counter
from datetime import datetime, timezone
from urllib.parse import urlencode
from adm_evidence import SCI_REPOS, get_json, get_bytes, read_archive, unique, need, SHA, HEX, MAX_BYTES, provider_error_reason

BRANCH="qa/syntax-audit-in625-a1"
SOURCE_DIR="qa/certification/legacy_sources"
MANIFEST=SOURCE_DIR+"/MANIFEST.json"
CHECKPOINT="qa/certification/continuity.json"
WORKFLOW=".github/workflows/certification-tr324-v2.yml"
KEYS={"IN625","IN309","AS114","AS229","TR324","LER","MV153","EDCX","GR519"}
STATES={"REVIEW_TEST_OK","REVIEW_CONTEXT_ONLY","REVIEW_NO_MAPPED_TEST","REVIEW_CAPABILITY_NEGATIVE","REVIEW_SKIPPED","FAIL_OBSERVED"}

# Reviewed historical PR pairs. Never project these observations onto current HEAD.
FRONTEND_PAIRS={
 "c2melendez/precision-lab-lite":{
  "head":"c84eb5ccc5d95308cb1f3640f1197353be69a123","checkout":"318f1f3908641d59fe1db86f5faf4400ee731812",
  "runs":(46948172223,46948172851),"jobs":("frontend","cumulative"),"typecheck":"tsc -b --noEmit","build":"tsc -b && vite build"},
 "c2melendez/precision-lab-plus":{
  "head":"46e20a8ee00219e9b7ba67a467101f530442d39c","checkout":"6ec12a677fc81822305303de1ed47d41900a7644",
  "runs":(46940336841,46940336913),"jobs":("frontend","frontend"),"typecheck":"tsc --noEmit","build":"tsc --noEmit && vite build"},
}
FRONTEND_PHASES=("install","typecheck","test","build")

def frontend_log_receipt(log,checkout,typecheck,build):
    """Parse exact native phase evidence; aggregate results are not test-ID equivalence."""
    lines=re.sub(r"\x1b\[[0-9;]*m","",log).splitlines()
    hits=[lines[i+1].split()[-1] for i,l in enumerate(lines[:-1])
          if "git log -1 --format=%H" in l and lines[i+1].split()]
    need(hits==[checkout],"frontend checkout mismatch")
    phases=[]
    for i,line in enumerate(lines):
        if "STEM frontend phase=" not in line:continue
        # Workflow command echo is not a native phase receipt.
        m=re.fullmatch(r"(\S+) STEM frontend phase=(\w+) checkout=([a-f0-9]{40}) node=(\S+) npm=(\S+)",line)
        need(m is not None and i+1<len(lines),"invalid frontend phase receipt")
        stamp,phase,sha,node,npm=m.groups()
        lock=re.fullmatch(r"\S+ Lockfile SHA256: ([a-f0-9]{64})  package-lock\.json",lines[i+1])
        need(sha==checkout and lock is not None,"frontend identity drift")
        phases.append({"phase":phase,"checkout":sha,"node":node,"npm":npm,
                       "lockfile_sha256":lock.group(1),"timestamp":stamp,"line":i})
    need(tuple(x["phase"] for x in phases)==FRONTEND_PHASES,"missing or repeated frontend phases")
    need(len({(x["node"],x["npm"],x["lockfile_sha256"]) for x in phases})==1,"inconsistent frontend runtime")
    for idx,command in ((1,typecheck),(2,"vitest run"),(3,build)):
        end=phases[idx+1]["line"] if idx<3 else len(lines)
        need(sum(line.endswith(" > "+command) for line in lines[phases[idx]["line"]:end])==1,
             "frontend command missing or repeated")
    test_lines=lines[phases[2]["line"]:phases[3]["line"]]
    files=[m.group(1) for l in test_lines if (m:=re.fullmatch(r"\S+\s+Test Files\s+(\d+ passed \(\d+\))",l))]
    tests=[m.group(1) for l in test_lines if (m:=re.fullmatch(r"\S+\s+Tests\s+(.+ \(\d+\))",l))]
    need(len(files)==len(tests)==1,"missing or ambiguous test totals")
    need(len([l for l in lines[phases[3]["line"]:] if re.search(r"✓ built in [0-9.]+s$",l)])==1,"missing build completion")
    start=datetime.fromisoformat(phases[2]["timestamp"])
    end=datetime.fromisoformat(phases[3]["timestamp"])
    need(end>start,"invalid frontend elapsed interval")
    return {"checkout":checkout,"node":phases[0]["node"],"npm":phases[0]["npm"],
            "lockfile_sha256":phases[0]["lockfile_sha256"],"phases":list(FRONTEND_PHASES),
            "commands":[typecheck,"vitest run",build],"test_files":files[0],"test_totals":tests[0],
            "test_to_build_seconds":(end-start).total_seconds()}

def compare_frontend_receipts(a,b):
    fields=("checkout","node","npm","lockfile_sha256","phases","commands","test_files","test_totals")
    matched=all(a[k]==b[k] for k in fields)
    return {"status":"OBSERVED_OVERLAP" if matched else "CONTEXT_MISMATCH",
            "matching_fields":[k for k in fields if a[k]==b[k]],
            "observed_phase_invocations":len(a["phases"])+len(b["phases"]),
            "potential_duplicate_phases":len(FRONTEND_PHASES) if matched else None,
            "reuse_authorized":False,"saved_seconds":None,
            "limits":"Independent jobs; full environment, test-ID equivalence and gate-specific obligations not established."}

def observe_frontend_pair(repo,get=get_json,fetch=get_bytes):
    cfg=FRONTEND_PAIRS[repo];receipts=[]
    for idx,(run,name) in enumerate(zip(cfg["runs"],cfg["jobs"])):
        r=get(repo,f"actions/runs/{run}")
        workflow=(".github/workflows/ci.yml",".github/workflows/in625-cumulative-certification.yml")[idx]
        need(r.get("id")==run and r.get("head_sha")==cfg["head"] and r.get("event")=="pull_request"
             and r.get("path","").split("@",1)[0]==workflow and r.get("run_attempt")==1
             and r.get("status")=="completed" and r.get("conclusion")=="success"
             and (r.get("repository") or {}).get("full_name")==repo,"frontend run identity mismatch")
        page=get(repo,f"actions/runs/{run}/attempts/1/jobs?per_page=100")
        need(page["total_count"]==len(page["jobs"]),"incomplete frontend jobs")
        jobs=[j for j in page["jobs"] if j["name"]==name]
        need(len(jobs)==1 and jobs[0]["conclusion"]=="success","frontend job unavailable")
        j=jobs[0]
        for step in ("Install dependencies","Typecheck","Unit and parity tests" if idx==0 else "Unit and parity regression","Production build"):
            need(len([s for s in j["steps"] if s["name"]==step and s["conclusion"]=="success"])==1,
                 "missing successful frontend step: "+step)
        log=fetch(repo,f"actions/jobs/{j['id']}/logs").decode("utf-8")
        receipts.append({"run_id":run,"job_id":j["id"],**frontend_log_receipt(log,cfg["checkout"],cfg["typecheck"],cfg["build"])})
    return {"scope":"HISTORICAL_PR_CHECKOUT_ONLY","head":cfg["head"],"receipts":receipts,
            **compare_frontend_receipts(*receipts)}

def frontend_overlap_snapshot(get=get_json,fetch=get_bytes):
    members={}
    for repo in FRONTEND_PAIRS:
        try:members[repo]=observe_frontend_pair(repo,get,fetch)
        except Exception as exc:members[repo]={"status":"UNKNOWN","reason":provider_error_reason(exc),"reuse_authorized":False}
    return members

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


# Historical counts are comparison references, not acceptance criteria or a
# replacement for the frozen source. Keep each physical row, even duplicates.
HISTORICAL_ROWS={"AS229":229,"AS114":114,"IN309":309,"IN625":625,"TR324":324,"LER":540,"MV153":153,"EDCX":638,"GR519":522}
ROW_ID=re.compile(r"[A-Za-z][A-Za-z0-9]*(?:[-_.][A-Za-z0-9]+)*[-_.]\d{1,4}[A-Za-z]?")
def parse_matrix_rows(raw,matrix):
    rows=[];contexts={};other=Counter();heading=None;header=None;previous=None
    for number,line in enumerate(raw.decode("utf-8-sig").splitlines(),1):
        if re.match(r"^\s*#{1,6}\s+",line):
            heading={"line":number,"text":line.strip()[:180]};header=None
        if not line.lstrip().startswith("|"):
            previous=None;header=None
            continue
        if re.fullmatch(r"\s*\|[\s:|-]+\|\s*",line) and previous:
            header={"line":previous[0],"text":previous[1].strip()[:240]}
        previous=(number,line)
        cell=line.lstrip()[1:].split("|",1)[0].strip()
        cell=cell.strip("\x60").strip("*").strip()
        if not ROW_ID.fullmatch(cell):
            # Only report unmatched ID-like first cells, not prompts or answers.
            if re.fullmatch(r"[A-Za-z0-9_.-]{1,40}",cell) and any(c.isdigit() for c in cell):
                other[cell]+=1
            continue
        contexts[number]={"heading":heading,"header":header}
        rows.append({"matrix":matrix,"id":cell,"line":number,
                     "row_sha256":hashlib.sha256(line.encode()).hexdigest()})
    counts=Counter(r["id"] for r in rows)
    duplicates={i:[r["line"] for r in rows if r["id"]==i] for i,n in counts.items() if n>1}
    # Exact source-observed heading/header; only mark a template as auxiliary
    # when it references a unique primary exercise row of the same matrix.
    template_headers={"GR519":"| ID | Lite | Plus | Código de fallo | Observaciones |",
                      "IN625":"| ID | Canal | Lite | Plus | Código de fallo | Observaciones |"}
    def is_template(row):
        ctx=contexts[row["line"]]
        return ((ctx["heading"] or {}).get("text")=="## Plantilla de registro de resultados (copiar y completar)"
                and matrix in template_headers and (ctx["header"] or {}).get("text")==template_headers[matrix])
    for row in rows:
        row["role"]="RESULT_TEMPLATE" if is_template(row) else "SOURCE_CASE_CANDIDATE"
    primary=Counter(r["id"] for r in rows if r["role"]=="SOURCE_CASE_CANDIDATE")
    unresolved=sorted({r["id"] for r in rows if r["role"]=="RESULT_TEMPLATE" and primary[r["id"]]!=1}
                      | {i for i,n in primary.items() if n!=1})
    for row in rows:
        if row["role"]=="RESULT_TEMPLATE" and row["id"] in unresolved:row["role"]="UNRESOLVED_TEMPLATE_REFERENCE"
    auxiliary=[r for r in rows if r["role"]=="RESULT_TEMPLATE"]
    return {"matrix":matrix,"historical_rows":HISTORICAL_ROWS[matrix],"candidate_rows":len(rows),
            "source_case_candidate_rows":sum(primary.values()),"auxiliary_template_rows":len(auxiliary),
            "unresolved_duplicate_or_template_ids":unresolved,
            "unique_ids":len(counts),"duplicate_ids":duplicates,
            "duplicate_contexts":{i:[{"line":n,**contexts[n]} for n in ns] for i,ns in duplicates.items()},
            "unmatched_id_like_cells":dict(other),
            "row_count_matches_history":len(rows)==HISTORICAL_ROWS[matrix],
            "rows":rows}

def read_matrix_inventory(repo,head,index,blobs,get):
    reports={}
    for key in sorted(index):
        meta=index[key];name=meta["file"]
        item=get(repo,"contents/"+SOURCE_DIR+"/"+name+"?"+urlencode({"ref":head}))
        need(item.get("encoding")=="base64","unsupported matrix encoding")
        compressed=base64.b64decode("".join(item["content"].split()),validate=True)
        blob=hashlib.sha1(("blob %d"%len(compressed)).encode()+bytes(1)+compressed).hexdigest()
        need(blob==item.get("sha")==blobs[name],"matrix blob identity mismatch")
        # Bound decompression and verify exact original source before scanning.
        with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as stream:
            raw=stream.read(meta["bytes"]+1)
        need(len(raw)==meta["bytes"] and hashlib.sha256(raw).hexdigest()==meta["sha256"],"matrix source digest mismatch")
        reports[key]=parse_matrix_rows(raw,key)
    by_id={}
    for key,report in reports.items():
        for row in report["rows"]:by_id.setdefault(row["id"],set()).add(key)
    total=sum(r["candidate_rows"] for r in reports.values())
    qualified=sum(r["unique_ids"] for r in reports.values())
    return {"authority":"SOURCE_ROW_CANDIDATES_ONLY","historical_rows":sum(HISTORICAL_ROWS.values()),
            "candidate_rows":total,"unique_matrix_qualified_ids":qualified,
            "unique_unqualified_ids":len(by_id),
            "source_case_candidate_rows":sum(r["source_case_candidate_rows"] for r in reports.values()),
            "auxiliary_template_rows":sum(r["auxiliary_template_rows"] for r in reports.values()),
            "unresolved_duplicate_or_template_ids":{k:r["unresolved_duplicate_or_template_ids"] for k,r in reports.items() if r["unresolved_duplicate_or_template_ids"]},
            "cross_matrix_id_collisions":{k:sorted(v) for k,v in by_id.items() if len(v)>1},
            "all_row_counts_match_history":all(r["row_count_matches_history"] for r in reports.values()),
            "contractual_denominator":None,"matrices":reports,
            "limits":"Physical Markdown candidate rows, not approved product/channel/layer obligations; resolve ambiguous rows and collisions without merging IDs."}

def verify_report(report,repo,sha,run,receipt,manifest,raw,digest):
    product=repo.rsplit("-",1)[1]
    need(report.get("schema")=="certification-observation-v2" and report.get("matrix")=="TR324" and report.get("product")==product
         and report.get("sha")==sha and str(report.get("run"))==str(run) and str(report.get("attempt"))=="1",
         "native report identity mismatch")
    need(report.get("sources")==manifest,"native source manifest mismatch")
    need(report.get("certification_pass_count")==0 and (receipt is None or receipt.get("certification_pass_count")==0),"unsupported certification authority")
    rows=unique(report["rows"])
    need(len(rows)==324,"incomplete TR324 cohort")
    for i,r in rows.items():
        need(r.get("matrix")=="TR324" and r.get("source_sha256")==manifest["TR324"]["sha256"]
             and isinstance(r.get("fixture_row_sha256"),str) and HEX.fullmatch(r["fixture_row_sha256"])
             and r.get("certification")=="REVIEW" and r.get("observation") in STATES,"invalid diagnostic row")
    counts=dict(Counter(r["observation"] for r in rows.values()))
    failures=sorted(i for i,r in rows.items() if r["observation"]=="FAIL_OBSERVED")
    need(report["counts"]==counts,"diagnostic count mismatch")
    if receipt is not None:
        need(counts==receipt["counts"],"ledger diagnostic count mismatch")
        # The historical Lite receipt omits fail_ids when FAIL_OBSERVED is
        # absent. Only accept omission when the verified native rows contain
        # no failures; explicit lists must be complete, unique and exact.
        if "fail_ids" not in receipt:
            need(not failures,"missing nonempty ledger failure list")
        else:
            ids=receipt["fail_ids"]
            need(isinstance(ids,list) and all(isinstance(i,str) for i in ids)
                 and sorted(ids)==failures,"ledger diagnostic failure ID mismatch")
    need(type(report["test_exit_code"]) is int and report["test_exit_code"]>=0,"invalid test exit code")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        members=z.infolist()
        need(sum(x.file_size for x in members)<=MAX_BYTES,"archive too large")
        xml=[x for x in members if not x.is_dir() and x.filename.split("/")[-1]=="tr324.xml"]
        need(len(xml)==1,"missing or ambiguous JUnit")
        junit=hashlib.sha256(z.read(xml[0])).hexdigest()
    need(junit==report["junit_sha256"],"JUnit digest mismatch")
    if receipt is not None:
        need(junit==receipt["junit_sha256"],"ledger JUnit digest mismatch")
        need(digest=="sha256:"+receipt["artifact_sha256"],"ledger artifact digest mismatch")
    return {"counts":counts,"fail_ids":failures,"diagnostic_ids":len(rows),"native_exit_code":report["test_exit_code"],
            "certification_pass_count":0,"junit_sha256":junit,
            "per_id":{i:{"observation":r["observation"],"fixture_row_sha256":r["fixture_row_sha256"]} for i,r in rows.items()}}

def read_native_report(repo,sha,run,receipt,index,meta,get,fetch):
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
    aid=a["id"]
    need((receipt is None or aid==receipt["artifact_id"]) and a["name"]==name and not a["expired"] and ar["id"]==run and ar["head_sha"]==sha
         and ar["repository_id"]==meta["id"],"native artifact provenance mismatch")
    need(f"Artifact ID {aid}" in log and "SHA256 digest of uploaded artifact zip is "+a["digest"].removeprefix("sha256:") in log,"artifact upload log mismatch")
    raw=fetch(repo,f"actions/artifacts/{aid}/zip")
    report=read_archive(raw,a["digest"],["tr324.json"])["tr324.json"]
    diagnostic=verify_report(report,repo,sha,run,receipt,index,raw,a["digest"])
    need((r["conclusion"]=="success")== (diagnostic["native_exit_code"]==0 and not diagnostic["fail_ids"]),"native conclusion/diagnostic mismatch")
    return {"execution_checkout":sha,"run_id":run,"job_id":jid,"artifact_id":aid,"artifact_digest":a["digest"],"native_run_conclusion":r["conclusion"],"native_diagnostic":diagnostic}


def compare_diagnostics(old,new,source_ids):
    a=old["per_id"];b=new["per_id"]
    need(set(a)==set(b)==set(source_ids),"TR324 ID cohort changed")
    need(all(a[i]["fixture_row_sha256"]==b[i]["fixture_row_sha256"] for i in a),"TR324 fixture identity changed")
    changed=[{"id":i,"before":a[i]["observation"],"after":b[i]["observation"]} for i in sorted(a) if a[i]["observation"]!=b[i]["observation"]]
    return {"changed":changed,"recovered_from_failure":[r["id"] for r in changed if r["before"]=="FAIL_OBSERVED" and r["after"]=="REVIEW_TEST_OK"],
            "new_failures":[r["id"] for r in changed if r["after"]=="FAIL_OBSERVED"],
            "certification_pass_delta":None,"authority":"DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE"}

def latest_current_run(repo,head,get):
    page=get(repo,"actions/runs?"+urlencode({"head_sha":head,"branch":BRANCH,"event":"push","per_page":100}))
    runs=page["workflow_runs"]
    need(page["total_count"]==len(runs),"incomplete current native runs")
    matches=[r for r in runs if r.get("path","").split("@",1)[0]==WORKFLOW and r.get("head_sha")==head and r.get("head_branch")==BRANCH and r.get("event")=="push"]
    return max(matches,key=lambda r:(r["created_at"],r["id"])) if matches else None

def current_head_observation(repo,head,historical,index,inventory,meta,get,fetch):
    if historical["execution_checkout"]==head:
        return {"status":"LEDGER_CHECKOUT_CURRENT","run_id":historical["run_id"],"certification_transfer":False}
    try:
        r=latest_current_run(repo,head,get)
        if r is None:return {"status":"NO_EXACT_HEAD_PUSH_OBSERVED","certification_transfer":False}
        if r["status"]!="completed":return {"status":"CURRENT_RUN_PENDING","run_id":r["id"],"certification_transfer":False}
        current=read_native_report(repo,head,r["id"],None,index,meta,get,fetch)
        source_ids=[x["id"] for x in inventory["matrices"]["TR324"]["rows"] if x["role"]=="SOURCE_CASE_CANDIDATE"]
        delta=compare_diagnostics(historical["native_diagnostic"],current["native_diagnostic"],source_ids)
        return {"status":"NEW_NATIVE_DIAGNOSTIC_PENDING_LOCAL_RECONCILIATION",**current,"delta":delta,"certification_transfer":False}
    except Exception as exc:
        return {"status":"UNKNOWN","reason":provider_error_reason(exc),"certification_transfer":False}

def observe_member(repo,get=get_json,fetch=get_bytes):
    need(repo in SCI_REPOS,"unknown SCI repository")
    meta=get(repo,"")
    need(meta.get("full_name")==repo,"repository identity mismatch")
    ref="git/ref/heads/"+BRANCH
    head=get(repo,ref)["object"]["sha"];need(SHA.fullmatch(head),"invalid canonical HEAD")
    cp,cpblob=pinned_json(repo,CHECKPOINT,head,get)
    need(cp.get("repository")==repo and cp.get("canonical_branch")==BRANCH and cp.get("global_certification")=="OPEN",
         "unsupported SCI continuity")
    # Source inventory and native diagnostic receipts have independent scopes.
    # A missing, expired or obsolete TR324 receipt must not erase verified sources.
    manifest,mb=pinned_json(repo,MANIFEST,head,get)
    index=manifest_index(manifest)
    current=source_blobs(repo,head,index,get)
    need(current["MANIFEST.json"]==mb,"current source manifest identity mismatch")
    inventory=read_matrix_inventory(repo,head,index,current,get)
    historical={}
    same_sources=None
    diagnostic_status={"status":"UNKNOWN","certification_transfer":False}
    latest={"status":"UNKNOWN","reason":"No verified historical TR324 comparator","certification_transfer":False}
    try:
        receipt=cp["pending_tr324_v2"]["tr324_observations"]
        sha=receipt["sha"];run=receipt["run_id"];aid=receipt["artifact_id"]
        need(isinstance(sha,str) and SHA.fullmatch(sha) and type(run) is int and run>0 and type(aid) is int and aid>0,"invalid native receipt")
        same_sources=current==source_blobs(repo,sha,index,get)
        need(same_sources,"source identity changed since native verification")
        historical=read_native_report(repo,sha,run,receipt,index,meta,get,fetch)
        diagnostic_status={"status":"OBSERVED_HISTORICAL_TR324","certification_transfer":False}
        latest=current_head_observation(repo,head,historical,index,inventory,meta,get,fetch)
    except Exception as exc:
        diagnostic_status["reason"]=provider_error_reason(exc)
    need(get(repo,ref)["object"]["sha"]==head,"canonical HEAD moved during observation")
    action=cp.get("next_action")
    return {"repository":repo,"current_head":head,"execution_checkout":None,"source_manifest_blob":mb,"checkpoint_blob":cpblob,
            "source_families_verified":len(index),"sources":index,"source_blobs":current,"source_identity_unchanged":same_sources,
            "global_certification":cp["global_certification"],"global_denominator":None,"global_accepted":None,
            "matrix_inventory":inventory,**historical,"native_diagnostic_status":diagnostic_status,
            "current_head_observation":latest,"blockers":[{"id":b["id"],"status":b["status"]} for b in cp["blockers"]],
            "next_action":action.get("id") if isinstance(action,dict) else None,"decision":"MEASURE",
            "limits":"Verified current source inventory and separate historical TR324 diagnosis when available; current motor equivalence, required layers and integral PASS not established."}

def capture(observe=observe_member):
    members={};errors={}
    for repo in SCI_REPOS:
        try:members[repo]=observe(repo)
        except Exception as exc:errors[repo]={"status":"UNKNOWN","reason":provider_error_reason(exc)}
    pair=None
    if len(members)==2:
        a,b=(members[x] for x in SCI_REPOS)
        pair={"matching_source_hashes":sorted(k for k in KEYS if a["sources"][k]["sha256"]==b["sources"][k]["sha256"]),
              "certification_transfer":False,"global_denominator":None,
              "matrix_row_identity_matches":all(a["matrix_inventory"]["matrices"][k]["rows"]==b["matrix_inventory"]["matrices"][k]["rows"] for k in KEYS)}
    return {"authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE","observed_at":datetime.now(timezone.utc).isoformat(),
            "members":members,"errors":errors,"pair":pair}

if __name__=="__main__":
    report=capture()
    report["frontend_overlap"]=frontend_overlap_snapshot()
    print(json.dumps(report,ensure_ascii=False,indent=2))
