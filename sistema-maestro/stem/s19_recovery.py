"""Read-only recovery plan for the active S19 sharded PR.
Historical evidence only. No native execution, acceptance, REUSE or gate changes.
"""
import argparse
import fnmatch
import hashlib
import io
import zipfile
import json
import re
from collections import Counter
from datetime import datetime, timezone
from urllib.parse import urlencode
from adm_evidence import get_json, get_bytes, read_archive, need, SHA, HEX, MAX_BYTES

REPO="c2melendez/precision-lab-plus"
WORKFLOW=".github/workflows/s19-mutation.yml"
PR=49  # historical observer default for existing callers
CURRENT_REVIEWED_PR=65  # explicit reviewed successor; override via --pr
MODULES=("app.services.parsing","app.services.ast_validator","app.services.solve_service","app.routers.evaluate","app.schemas.responses")
SOLVE=MODULES[2]+"."
PATTERNS={
    "parsing":(MODULES[0]+"*",),
    "ast-responses":(MODULES[1]+"*",MODULES[4]+"*"),
    "evaluate":(MODULES[3]+"*",),
    "solve-a-g":(SOLVE+"x__[a-g]*",),
    "solve-h":(SOLVE+"x__h*",),
    "solve-other-private":(SOLVE+"x__[!a-h]*",),
    "solve-public":(SOLVE+"x_[!_]*",SOLVE+"[!x]*",SOLVE+"x[!_]*"),
}
TERMINAL={"killed","survived","no tests","timeout","caught by type check"}
def owner(name):
    names=[s for s,p in PATTERNS.items() if any(fnmatch.fnmatchcase(name,x) for x in p)]
    need(len(names)==1,"mutation partition gap or overlap")
    return names[0]
def digest_ids(ids):
    return hashlib.sha256("\n".join(sorted(ids)).encode()).hexdigest()

def cancelled_observation(run,head,pr_number=PR):
    """A provider cancellation is not a successful execution or an artifact audit."""
    need(run.get("status")=="completed" and run.get("conclusion")=="cancelled",
         "invalid cancelled S19 run")
    attempt=run.get("run_attempt")
    need(SHA.fullmatch(head) and run.get("head_sha")==head
         and type(run.get("id")) is int and run["id"]>0
         and type(attempt) is int and attempt>=1,"invalid cancelled S19 identity")
    return {"authority":"ADVISORY_ONLY_NO_EXECUTION_NO_PASS_NO_REUSE",
            "repository":REPO,"pr":pr_number,"pr_head":head,"run_id":run["id"],
            "attempt":attempt,"provider_status":"completed","provider_conclusion":"cancelled",
            "status":"REVIEW_REQUIRED","decision":"REVIEW","acceptance":"REVIEW_REQUIRED",
            "failure_classification":"CANCELLED_NO_FINAL_RECEIPT",
            "historical_reuse_authorized":False,"baseline_comparable":None,
            "verified_completed_mutants":None,"aggregate_verified":False,
            "observed_at":datetime.now(timezone.utc).isoformat(),
            "limits":"Provider cancellation only; final and partial receipts not inspected in this path. "
                     "Previously verified historical receipts remain historical; no residual dispatch, PASS or REUSE."}


def residual_plan(preflight,reports,chunk_size=400):
    need(type(chunk_size) is int and 1<=chunk_size<=400,"invalid bounded plan size")
    need(preflight.get("acceptance")=="PREFLIGHT_ONLY","invalid preflight authority")
    identity=preflight["identity"]
    need(SHA.fullmatch(identity.get("checkout","")) and identity.get("mutmut")=="3.8.0"
         and isinstance(identity.get("python"),str)
         and all(HEX.fullmatch(identity.get(k,"")) for k in ("config_sha256","requirements_sha256","qa_requirements_sha256","environment_sha256")),
         "invalid execution identity")
    by_shard={r["shard"]:r for r in reports}
    need(len(reports)==len(by_shard)==6 and set(by_shard)==set(PATTERNS)-{"parsing"},"missing or duplicate successful shard")
    universe=set(reports[0]["inventory"])
    need(len(universe)==preflight["total"] and digest_ids(universe)==preflight["inventory_sha256"],"preflight inventory drift")
    need(preflight["witness"] in universe and preflight["status"] in TERMINAL,"invalid preflight witness")
    ownership={name:owner(name) for name in universe}
    combined={};partitions={}
    for shard,r in sorted(by_shard.items()):
        need(r.get("schema")==1 and r.get("identity")==identity and r.get("exit_code")==0
             and r.get("patterns")==list(PATTERNS[shard]) and set(r["inventory"])==universe,"shard identity or universe drift")
        own={k:v for k,v in r["inventory"].items() if ownership[k]==shard}
        need(own and set(own.values())<=TERMINAL,"incomplete shard")
        need(all(v=="not checked" for k,v in r["inventory"].items() if k not in own),"out-of-shard execution")
        need(not set(combined)&set(own),"overlapping shard")
        combined.update(own)
        partitions[shard]={"selected":len(own),"counts":dict(Counter(own.values())),"ids_sha256":digest_ids(own)}
    residual=sorted(k for k in universe if ownership[k]=="parsing")
    need(residual and not set(combined)&set(residual) and set(combined)|set(residual)==universe,"residual coverage mismatch")
    chunks=[{"id":f"parsing-{i//chunk_size+1:02d}","selected":len(residual[i:i+chunk_size]),
             "ids_sha256":digest_ids(residual[i:i+chunk_size]),"exact_mutant_ids":residual[i:i+chunk_size]}
            for i in range(0,len(residual),chunk_size)]
    return {"authority":"ADVISORY_ONLY_NO_EXECUTION_NO_PASS_NO_REUSE","identity":identity,
            "total":len(universe),"inventory_sha256":digest_ids(universe),"completed_report_ids":len(combined),
            "completed_report_counts":dict(Counter(combined.values())),"completed_partitions":partitions,
            "residual_ids":len(residual),"residual_ids_sha256":digest_ids(residual),"residual_chunks":chunks,
            "acceptance":"REVIEW_REQUIRED","baseline_comparable":None,
            "limits":"Only exact historical checkout/environment. No new run authorized. Failed parsing counter has no final per-ID receipt; all parsing IDs remain pending. Native acceptance and any reuse require separate contract review."}


def verify_dynamic_preflight(report,raw_inventory,*,exact_required=False):
    identity=report["identity"]
    need(report.get("acceptance")=="PREFLIGHT_ONLY" and SHA.fullmatch(identity.get("checkout",""))
         and identity.get("mutmut")=="3.8.0" and isinstance(identity.get("python"),str)
         and all(HEX.fullmatch(identity.get(k,"")) for k in ("config_sha256","requirements_sha256","qa_requirements_sha256","environment_sha256")),"invalid current preflight identity")
    inventory={}
    for line in raw_inventory.splitlines():
        if not line.strip():continue
        m=re.fullmatch(r"\s*(\S+): ([a-z ]+)\s*",line)
        need(m is not None,"invalid current preflight inventory line")
        name,status=m.groups()
        need(name not in inventory,"duplicate current mutant")
        owner(name);inventory[name]=status
    need(inventory and len(inventory)==report["total"] and digest_ids(inventory)==report["inventory_sha256"],"current inventory mismatch")
    witness=report["witness"]
    need(inventory.get(witness)==report["status"] and report["status"] in TERMINAL
         and all(v=="not checked" for k,v in inventory.items() if k!=witness),"current witness mismatch")
    parsing=sorted(k for k in inventory if owner(k)=="parsing")
    need(parsing and all(not any(c in k for c in "*?[]") for k in parsing),"invalid exact parsing IDs")
    # Preserve the older mixed partition format for historical receipts.
    legacy={f"parsing-{i//400+1:02d}":parsing[i:i+400] for i in range(0,len(parsing),400)}
    legacy.update({s:list(p) for s,p in PATTERNS.items() if s!="parsing"})
    # Native successor shard_mutmut.py partitions every group by exact names:
    # 400 normally, 200 for solve-h. Independently reproduce the full plan.
    exact={}
    for group in PATTERNS:
        names=sorted(k for k in inventory if owner(k)==group)
        need(names and all(not any(c in k for c in "*?[]") for k in names),
             "invalid exact group inventory")
        limit=200 if group=="solve-h" else 400
        for i in range(0,len(names),limit):
            exact[f"{group}-{i//limit+1:02d}"]=names[i:i+limit]
    plan=report["partitions"]
    need(len(plan)<=256 and (plan==exact or (not exact_required and plan==legacy)),"dynamic plan drift")
    memberships=({s:set(p) for s,p in exact.items()} if plan==exact else
                 {s:set(p) if s.startswith("parsing-") else {k for k in inventory if owner(k)==s}
                  for s,p in legacy.items()})
    need(all(memberships.values()) and sum(map(len,memberships.values()))==len(inventory) and set.union(*memberships.values())==set(inventory),"dynamic partition coverage mismatch")
    return inventory,memberships

def diagnostic_function_debt(inventory, verified, incomplete):
    """Partition by native instrumented function, never infer mutation equivalence."""
    need(set(verified)<=set(inventory) and set(incomplete)<=set(inventory)
         and not set(verified)&set(incomplete),"diagnostic scope mismatch")
    need(set(verified.values())<=TERMINAL,"invalid verified diagnostic status")
    groups={}
    for mutant in sorted(inventory):
        match=re.fullmatch(r"(.+)__mutmut_[0-9]+",mutant)
        # Keep unknown naming shapes distinct rather than guessing a function.
        key=match.group(1) if match else "UNRESOLVED:"+mutant
        row=groups.setdefault(key,{"function":key,"total":0,"verified":Counter(),
                                   "incomplete":Counter(),"unobserved":0})
        row["total"]+=1
        if mutant in verified:row["verified"][verified[mutant]]+=1
        elif mutant in incomplete:row["incomplete"][incomplete[mutant]]+=1
        else:row["unobserved"]+=1
    rows=list(groups.values())
    rows.sort(key=lambda r:(-r["verified"]["survived"],-r["incomplete"]["survived"],
                            -r["verified"]["no tests"],-r["unobserved"],r["function"]))
    return {"authority":"DIAGNOSTIC_ONLY_NO_CAUSE_OR_ACCEPTANCE",
            "function_count":len(rows),"functions":rows,
            "limits":"Native function labels, not established root causes. Incomplete statuses never count as verified completion or reuse."}


def verify_incomplete_dynamic_shard(name,report,preflight,inventory,members):
    """Read failed-job receipt separately; do not promote its terminal-looking entries."""
    rc=report.get("exit_code")
    need(report.get("schema")==2 and report.get("shard")==name
         and report.get("identity")==preflight["identity"]
         and type(rc) is int and rc!=0
         and report.get("preflight_inventory_sha256")==preflight["inventory_sha256"]
         and report.get("patterns")==preflight["partitions"][name],"incomplete shard identity mismatch")
    rows=report["inventory"]
    need(set(rows)==set(inventory) and members and members<=set(rows),"incomplete shard inventory mismatch")
    own={k:rows[k] for k in members}
    statuses=TERMINAL|{"not checked","skipped","suspicious","check was interrupted by user","segfault"}
    need(set(own.values())<=statuses,"unknown incomplete shard status")
    need(all(v=="not checked" for k,v in rows.items() if k not in members),"incomplete shard out-of-scope execution")
    return own


def verify_dynamic_shard(name, report, preflight, inventory, members):
    """Verify a successful native partition, not its acceptance or reuse."""
    need(report.get("schema")==2 and report.get("shard")==name
         and report.get("identity")==preflight["identity"]
         and type(report.get("exit_code")) is int and report["exit_code"]==0
         and report.get("preflight_inventory_sha256")==preflight["inventory_sha256"]
         and report.get("patterns")==preflight["partitions"][name], "dynamic shard identity mismatch")
    rows=report["inventory"]
    need(set(rows)==set(inventory) and members and members<=set(rows),"dynamic shard inventory mismatch")
    own={k:rows[k] for k in members}
    need(set(own.values())<=TERMINAL,"dynamic shard incomplete")
    need(all(v=="not checked" for k,v in rows.items() if k not in members),"dynamic shard out-of-scope execution")
    return own


def verify_dynamic_aggregate(report,preflight,inventory,memberships):
    need(report.get("schema")==2 and report.get("status")=="EXECUTION_COMPLETE_NOT_ACCEPTANCE"
         and report.get("acceptance")=="REVIEW_REQUIRED" and report.get("baseline_comparable") is None
         and report.get("identity")==preflight["identity"] and report.get("preflight_inventory_sha256")==preflight["inventory_sha256"]
         and set(report["partitions"])==set(memberships) and len(report["partitions"])==len(memberships),"invalid native aggregate identity")
    mutants=report["mutants"]
    need(set(mutants)==set(inventory) and set(mutants.values())<=TERMINAL and report["total"]==len(inventory),"native aggregate incomplete")
    counts=dict(Counter(mutants.values()))
    need(all(type(v) is int and v>=0 and (k in TERMINAL or v==0) for k,v in report["counts"].items())
         and {k:v for k,v in report["counts"].items() if v}==counts,"native aggregate counts mismatch")
    need(abs(report["score_killed_percent"]-100*counts.get("killed",0)/len(inventory))<1e-9,"native aggregate score mismatch")
    return {"status":"EXECUTION_COMPLETE_NOT_ACCEPTANCE","mutants_with_terminal_report":len(mutants),"counts":counts,
            "score_killed_percent":report["score_killed_percent"],"acceptance":"REVIEW_REQUIRED","baseline_comparable":None}

def observe_dynamic_campaign(r,pr,jobs,g,f,pr_number=PR):
    run=r["id"];head=pr["head"]["sha"];attempt=r["run_attempt"]
    result={"authority":"ADVISORY_ONLY_NO_EXECUTION_NO_PASS_NO_REUSE","repository":REPO,"pr":pr_number,
            "pr_head":head,"run_id":run,"attempt":attempt,"provider_status":r["status"],"provider_conclusion":r["conclusion"],
            "status":"CURRENT_CAMPAIGN_PENDING" if r["status"]!="completed" else "CURRENT_CAMPAIGN_REVIEW_REQUIRED",
            "decision":"WAIT" if r["status"]!="completed" else "REVIEW","acceptance":"REVIEW_REQUIRED",
            "observed_at":datetime.now(timezone.utc).isoformat(),"historical_reuse_authorized":False}
    source_pr=[p for p in r["pull_requests"] if p["number"]==pr_number][0]
    base=g("git/ref/heads/"+pr["base"]["ref"])["object"]["sha"]
    result.update(execution_base=source_pr["base"]["sha"],current_base=base,current_base_matches_execution=base==source_pr["base"]["sha"])
    pre=jobs.get("plus-backend-mutmut-preflight")
    result["preflight_job"]=None if pre is None else {"id":pre["id"],"status":pre["status"],"conclusion":pre["conclusion"]}
    if not pre or pre["conclusion"]!="success":
        need(g(f"pulls/{pr_number}")["head"]["sha"]==head,"S19 PR moved during observation")
        need(g("git/ref/heads/"+pr["base"]["ref"])["object"]["sha"]==base,"S19 base moved during observation")
        return result
    # Do not imply an attempt-2 inherited job was newly executed; this
    # monitoring path currently verifies only a first-attempt dynamic run.
    need(attempt==1,"dynamic rerun requires attempt-specific reconciliation")
    page=g(f"actions/runs/{run}/artifacts?per_page=100")
    arts={a["name"]:a for a in page["artifacts"]}
    need(page["total_count"]==len(page["artifacts"])==len(arts),"incomplete or ambiguous current artifacts")
    def retrieve(name,job,file,conclusion="success"):
        a=arts[name];ar=a["workflow_run"]
        need(job["conclusion"]==conclusion and not a["expired"] and ar["id"]==run and ar["head_sha"]==head,"current artifact provenance mismatch")
        log=f(f"actions/jobs/{job['id']}/logs").decode()
        need(f"Artifact ID {a['id']}" in log and "SHA256 digest of uploaded artifact zip is "+a["digest"].removeprefix("sha256:") in log,"current artifact upload mismatch")
        raw=f(f"actions/artifacts/{a['id']}/zip")
        data=read_archive(raw,a["digest"],[file])[file]
        lines=log.splitlines()
        checkouts=[lines[i+1].split()[-1] for i,x in enumerate(lines[:-1]) if "git log -1 --format=%H" in x]
        need(checkouts==[data["identity"]["checkout"]],"current artifact checkout mismatch")
        return data,raw,{"artifact_id":a["id"],"artifact_digest":a["digest"],"job_id":job["id"]}
    preflight,raw,receipt=retrieve("s19-backend-preflight",pre,"preflight.json")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(sum(x.file_size for x in z.infolist())<=MAX_BYTES,"current preflight archive too large")
        found=[x for x in z.infolist() if not x.is_dir() and x.filename.split("/")[-1]=="mutmut-results-all.txt"]
        need(len(found)==1,"missing or ambiguous native inventory")
        text=z.read(found[0]).decode()
    inventory,memberships=verify_dynamic_preflight(preflight,text,exact_required=pr_number!=PR)
    shard_jobs={}
    for name,j in jobs.items():
        m=re.fullmatch(r"plus-backend-mutmut-shard \(([^)]+)\)",name)
        if m:
            s=m.group(1);need(s in memberships and s not in shard_jobs,"unexpected dynamic shard job")
            shard_jobs[s]=j
    result.update(preflight_receipt=receipt,execution_checkout=preflight["identity"]["checkout"],
                  inventory_sha256=preflight["inventory_sha256"],total=len(inventory),
                  planned_partitions={s:{"selected":len(ids),"ids_sha256":digest_ids(ids),
                                         "provider_job":None if s not in shard_jobs else {k:shard_jobs[s][k] for k in ("id","status","conclusion")}}
                                      for s,ids in memberships.items()},
                  provider_successful_shards=sum(j["conclusion"]=="success" for j in shard_jobs.values()),
                  verified_completed_mutants=None,aggregate_verified=False)
    # A failed aggregate does not erase authentic successful partition receipts.
    # Verify each separately; unavailable or contradictory evidence stays pending.
    verified={}; receipts={}; errors={}
    for name,members in sorted(memberships.items()):
        job=shard_jobs.get(name)
        if not job or job["conclusion"]!="success":
            continue
        try:
            data,_,receipt=retrieve("s19-backend-shard-"+name,job,"shard.json")
            own=verify_dynamic_shard(name,data,preflight,inventory,members)
            need(not set(verified)&set(own),"overlapping verified shards")
            verified.update(own)
            receipts[name]={**receipt,"selected":len(own),"counts":dict(Counter(own.values())),
                            "ids_sha256":digest_ids(own)}
        except Exception as exc:
            errors[name]=str(exc) if isinstance(exc,ValueError) else type(exc).__name__
    result.update(verified_shards=receipts,shard_receipt_errors=errors,
                  verified_completed_mutants=len(verified),
                  verified_terminal_counts=dict(Counter(verified.values())),
                  unverified_mutants=len(inventory)-len(verified),
                  pending_partitions=sorted(set(memberships)-set(receipts)))
    incomplete={}; incomplete_receipts={}; incomplete_errors={}
    for name,members in sorted(memberships.items()):
        job=shard_jobs.get(name)
        if not job or job["conclusion"]!="failure":
            continue
        artifact_name="s19-backend-shard-"+name
        if artifact_name not in arts:
            incomplete_errors[name]="NO_ARTIFACT"
            continue
        try:
            data,_,receipt=retrieve(artifact_name,job,"shard.json",conclusion="failure")
            own=verify_incomplete_dynamic_shard(name,data,preflight,inventory,members)
            need(not (set(verified)|set(incomplete))&set(own),"overlapping incomplete shard")
            incomplete.update(own)
            incomplete_receipts[name]={**receipt,"selected":len(own),"counts":dict(Counter(own.values())),
                                       "exit_code":data["exit_code"],"ids_sha256":digest_ids(own)}
        except Exception as exc:
            incomplete_errors[name]=str(exc) if isinstance(exc,ValueError) else type(exc).__name__
    result.update(incomplete_shard_receipts=incomplete_receipts,incomplete_receipt_errors=incomplete_errors,
                  incomplete_observed_mutants=len(incomplete),
                  function_debt=diagnostic_function_debt(inventory,verified,incomplete))
    aggregate=jobs.get("plus-backend-mutmut")
    if aggregate and aggregate["conclusion"]=="success":
        need(set(receipts)==set(memberships) and set(verified)==set(inventory),
             "aggregate lacks independently verified shard receipts")
        data,_,receipt=retrieve("s19-plus-backend-mutmut",aggregate,"aggregate.json")
        need(data["mutants"]==verified,"aggregate disagrees with shard receipts")
        result.update(verify_dynamic_aggregate(data,preflight,inventory,memberships),aggregate_verified=True,aggregate_receipt=receipt,
                      verified_completed_mutants=len(inventory),decision="REVIEW")
    need(g(f"pulls/{pr_number}")["head"]["sha"]==head,"S19 PR moved during observation")
    need(g("git/ref/heads/"+pr["base"]["ref"])["object"]["sha"]==base,"S19 base moved during observation")
    return result

def get_observation(get=get_json,fetch=get_bytes,pr_number=PR):
    need(type(pr_number) is int and pr_number>0,"invalid explicit S19 PR")
    def g(path):return get(REPO,path)
    def f(path):return fetch(REPO,path)
    pr=g(f"pulls/{pr_number}")
    need(pr.get("state")=="open" and pr["head"]["repo"]["full_name"]==REPO and pr["base"]["repo"]["full_name"]==REPO,"no active S19 PR")
    head=pr["head"]["sha"];need(SHA.fullmatch(head),"invalid PR head")
    page=g("actions/runs?"+urlencode({"head_sha":head,"event":"pull_request","per_page":100}))
    need(page["total_count"]==len(page["workflow_runs"]),"incomplete S19 runs page")
    runs=[r for r in page["workflow_runs"] if r.get("path","").split("@",1)[0]==WORKFLOW and r["head_sha"]==head and any(p["number"]==pr_number for p in r.get("pull_requests",[]))]
    if not runs:
        need(g(f"pulls/{pr_number}")["head"]["sha"]==head,"S19 PR moved during observation")
        return {"authority":"ADVISORY_ONLY_NO_EXECUTION_NO_PASS_NO_REUSE",
                "repository":REPO,"pr":pr_number,"pr_head":head,
                "status":"UNKNOWN","decision":"REVIEW","acceptance":"REVIEW_REQUIRED",
                "reason":"NO_S19_RUN_OBSERVED_FOR_EXACT_HEAD",
                "historical_reuse_authorized":False,"verified_completed_mutants":None,
                "aggregate_verified":False}
    r=max(runs,key=lambda x:(x["created_at"],x["id"]));run=r["id"];attempt=r["run_attempt"]
    if r["status"]=="completed" and r["conclusion"]=="cancelled":
        result=cancelled_observation(r,head,pr_number)
        current=g(f"pulls/{pr_number}")
        need(current.get("state")=="open" and current["head"]["sha"]==head,
             "S19 PR moved during cancellation observation")
        return result
    # Attempt 1 generated the retained evidence. The latest attempt proves the
    # parsing failure still persists; it is not a new six-shard execution.
    def jobs(a):
        page=g(f"actions/runs/{run}/attempts/{a}/jobs?per_page=100")
        need(page["total_count"]==len(page["jobs"]),"incomplete S19 jobs")
        result={j["name"]:j for j in page["jobs"]}
        need(len(result)==len(page["jobs"]),"ambiguous S19 job names")
        return result
    latest=jobs(attempt)
    if not (r["status"]=="completed" and r["conclusion"]=="failure" and attempt>=2 and "plus-backend-mutmut-shard (parsing)" in latest):
        return observe_dynamic_campaign(r,pr,latest,g,f,pr_number)
    original=jobs(1)
    failure=latest["plus-backend-mutmut-shard (parsing)"]
    need(failure["conclusion"]=="failure" and latest["plus-backend-mutmut"]["conclusion"]=="failure","unexpected failure scope")
    failure_log=f(f"actions/jobs/{failure['id']}/logs").decode()
    need("runner has received a shutdown signal" in failure_log,"unclassified parsing failure")
    artifacts=g(f"actions/runs/{run}/artifacts?per_page=100")
    need(artifacts["total_count"]==len(artifacts["artifacts"]),"incomplete S19 artifacts")
    by_name={a["name"]:a for a in artifacts["artifacts"]}
    need(len(by_name)==len(artifacts["artifacts"]),"ambiguous artifact names")
    need("s19-backend-shard-parsing" not in by_name,"parsing evidence needs independent review")
    receipts=[]
    def retrieve(name,job_name,file):
        j=original[job_name]
        need(j["conclusion"]=="success","historical S19 job unsuccessful")
        a=by_name[name]
        need(not a["expired"] and a["workflow_run"]["id"]==run and a["workflow_run"]["head_sha"]==head,
             "artifact provenance mismatch")
        log=f(f"actions/jobs/{j['id']}/logs").decode()
        need(f"Artifact ID {a['id']}" in log and "SHA256 digest of uploaded artifact zip is "+a["digest"].removeprefix("sha256:") in log,
             "artifact not linked to original attempt job")
        raw=f(f"actions/artifacts/{a['id']}/zip")
        data=read_archive(raw,a["digest"],[file])[file]
        lines=log.splitlines()
        checkouts=[lines[i+1].split()[-1] for i,x in enumerate(lines[:-1]) if "git log -1 --format=%H" in x]
        need(checkouts==[data["identity"]["checkout"]],"actual historical checkout mismatch")
        receipts.append({"name":name,"artifact_id":a["id"],"digest":a["digest"],"job_id":j["id"],"attempt":1})
        return data
    preflight=retrieve("s19-backend-preflight","plus-backend-mutmut-preflight","preflight.json")
    reports=[retrieve("s19-backend-shard-"+s,"plus-backend-mutmut-shard ("+s+")","shard.json") for s in PATTERNS if s!="parsing"]
    result=residual_plan(preflight,reports)
    # Keep this strictly historical if the target branch has moved.
    base=g("git/ref/heads/"+pr["base"]["ref"])["object"]["sha"]
    source_pr=[p for p in r["pull_requests"] if p["number"]==pr_number][0]
    if g(f"pulls/{pr_number}")["head"]["sha"]!=head:
        raise ValueError("S19 PR moved during observation")
    return {**result,"repository":REPO,"pr":pr_number,"run_id":run,"latest_attempt":attempt,
            "failed_job_id":failure["id"],"failure_classification":"INFRA_SHUTDOWN_NO_FINAL_REPORT",
            "pr_head":head,"execution_base":source_pr["base"]["sha"],"current_base":base,
            "current_base_matches_execution":base==source_pr["base"]["sha"],"receipts":receipts,
            "observed_at":datetime.now(timezone.utc).isoformat()}

# Exact reviewed candidates, not an alternative acceptance ledger.
# A moving PR requires review of its successor, never transfer these runs.
REVIEWED_CAMPAIGNS=(
    {"pr":71,"head":"0d67cc8ec9c04a85c08afbbc28d0d69e2e48993f",
     "base_ref":"qa/syntax-audit-in625-a1","base":"6e036f5fb9e3ed1f62435f357f0f7387af0ef99b",
     "run":47290460425,"scope_job":144897371678,"scope":"full","backend_job":144897741115,
     "backend_name":"plus-backend-mutmut"},
    {"pr":72,"head":"0044964a7177ff666588986cb431dcd0fcebe987",
     "base_ref":"sci/dep04-ev-l-ui-plus-20261203","base":"3edca6ddda21d3a5e8fb3787d789fd3c0a24a668",
     "run":47282177283,"scope_job":144870205636,"scope":"focused","backend_job":144870663330,
     "backend_name":"plus-backend-mutmut-focused"},
)


def reviewed_campaign(get,fetch,pin):
    """Provider-backed campaign recovery only, separate from shard adjudication."""
    def g(path):return get(REPO,path)
    unknown={"pr":pin["pr"],"run":pin["run"],"status":"UNKNOWN","action":"RECOVER_EVIDENCE",
             "acceptance":"REVIEW_REQUIRED","reuse_authorized":False,"dispatch_authorized":False}
    try:
        p=g("pulls/"+str(pin["pr"]))
        need(p.get("state")=="open" and p["head"]["sha"]==pin["head"]
             and p["head"]["repo"]["full_name"]==p["base"]["repo"]["full_name"]==REPO
             and p["base"]["ref"]==pin["base_ref"],"candidate moved or closed")
        base=g("git/ref/heads/"+pin["base_ref"])["object"]["sha"]
        need(SHA.fullmatch(base),"invalid current candidate base")
        r=g("actions/runs/"+str(pin["run"]))
        need(r.get("id")==pin["run"] and r.get("head_sha")==pin["head"] and r.get("event")=="pull_request"
             and r.get("path")==WORKFLOW and r.get("workflow_id")==364807671 and r.get("run_attempt")==1
             and r["repository"]["full_name"]==REPO,"campaign provider identity mismatch")
        refs=[x for x in r["pull_requests"] if x.get("number")==pin["pr"]]
        need(len(refs)==1 and refs[0]["head"]["sha"]==pin["head"]
             and refs[0]["base"]["sha"]==pin["base"],"campaign PR provenance mismatch")
        jobs=g("actions/runs/"+str(pin["run"])+"/attempts/1/jobs?per_page=100")
        need(jobs["total_count"]==len(jobs["jobs"]),"incomplete campaign jobs")
        by={j["name"]:j for j in jobs["jobs"]}
        need(len(by)==len(jobs["jobs"]),"ambiguous campaign jobs")
        scope=by["change-scope"];backend=by[pin["backend_name"]]
        need(scope["id"]==pin["scope_job"] and scope["status"]=="completed" and scope["conclusion"]=="success"
             and backend["id"]==pin["backend_job"] and backend["conclusion"]!="skipped",
             "campaign scope/backend job mismatch")
        log=fetch(REPO,"actions/jobs/"+str(scope["id"])+"/logs").decode()
        lines=log.splitlines()
        checkouts=[lines[i+1].split()[-1] for i,x in enumerate(lines[:-1]) if "git log -1 --format=%H" in x]
        reported=[m.group(1) for line in lines if (m:=re.fullmatch(r"\S+ S19 mutation scope: (full|focused|docs-only)",line))]
        need(checkouts==[pin["head"]] and reported==[pin["scope"]],"actual scope or checkout mismatch")
        if pin["scope"]=="focused":
            need(all(by[name]["status"]=="completed" and by[name]["conclusion"]=="skipped"
                     for name in ("lite-frontend-stryker","plus-frontend-stryker","plus-backend-mutmut-preflight")),
                 "focused campaign claims incompatible full execution")
        if r["status"]=="completed":
            need(r["conclusion"] in ("success","failure","cancelled","timed_out","action_required","skipped","neutral","stale")
                 and backend["status"]=="completed","inconsistent completed campaign")
            action="REVIEW_RESULT" if r["conclusion"]=="success" else "RECOVER_RESULT"
        else:
            need(r["status"] in ("queued","in_progress","waiting","pending","requested") and r["conclusion"] is None,
                 "unknown campaign state")
            action="WAIT_EXISTING"
        need(g("git/ref/heads/"+pin["base_ref"])["object"]["sha"]==base
             and g("pulls/"+str(pin["pr"]))["head"]["sha"]==pin["head"],"candidate moved during recovery")
        return unknown|{"status":"EXACT_CAMPAIGN_OBSERVED","action":action,"scope":pin["scope"],
            "candidate_head":pin["head"],"execution_checkout":pin["head"],"execution_base":pin["base"],
            "base_ref":pin["base_ref"],"current_base":base,"base_matches_execution":base==pin["base"],
            "provider_status":r["status"],"provider_conclusion":r["conclusion"],
            "backend_job":backend["id"],"backend_status":backend["status"],"backend_conclusion":backend["conclusion"],
            "verified_completed_mutants":None,"aggregate_verified":False}
    except Exception as exc:
        return unknown|{"reason":str(exc) if isinstance(exc,ValueError) else type(exc).__name__}


def reviewed_campaigns(get=get_json,fetch=get_bytes):
    return {"authority":"ADVISORY_ONLY_NO_EXECUTION_NO_PASS_NO_REUSE",
            "campaigns":[reviewed_campaign(get,fetch,p) for p in REVIEWED_CAMPAIGNS],
            "limits":"Full and focused campaigns use distinct candidate checkouts. No union, mutant count, accepted baseline or dispatch inferred."}


FOCUSED_FAMILIES={"app.services.solve_service.x__real_mixed_result":450,
                  "app.services.solve_service.x__bounded_mixed_interval_result":412}
FOCUSED_OLD={"run":47152877197,"head":"5333b419f6f191b67e2770f8af5be14b61c346e4",
             "checkout":"e8c13e1b424a2ca25df9db8ef26b658c6be79636","base":"d28a51af99a7cb57f9da3b97466ce01998ecefb0",
             "pr":65,"attempt":2}
FOCUSED_NEW={"run":47282177283,"head":"0044964a7177ff666588986cb431dcd0fcebe987",
             "checkout":"0b7cb3aa2fec8eb73810de253e4d5dc231fc44ce","base":"3edca6ddda21d3a5e8fb3787d789fd3c0a24a668",
             "pr":72,"attempt":1}
FOCUSED_BLOBS={"backend/app/services/solve_service.py":"2be7011a4dab6d850d297c7a753e2899c62992ea",
               "backend/pyproject.toml":"33fa3cb22bc806af0723ba0e06bd51a7c6b71c43",
               "backend/requirements-qa.txt":"6692241881c36a58857f4a0f034c9e8f59db0b9f",
               "backend/requirements.txt":"f0ff2e1d2d321d0ae2d40108e008cfd78b16906f"}


def archive_text(raw,digest,name):
    need(digest=="sha256:"+hashlib.sha256(raw).hexdigest(),"artifact digest mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        entries=z.infolist()
        need(sum(x.file_size for x in entries)<=MAX_BYTES,"archive too large")
        matches=[x for x in entries if not x.is_dir() and x.filename.split("/")[-1]==name]
        need(len(matches)==1,"missing or ambiguous report "+name)
        return z.read(matches[0]).decode()


def focused_inventory(raw):
    rows={}
    statuses=TERMINAL|{"not checked","skipped","suspicious","check was interrupted by user","segfault"}
    for line in raw.splitlines():
        if not line.strip():continue
        m=re.fullmatch(r"\s*(\S+): ([a-z ]+)\s*",line)
        need(m is not None,"invalid focused inventory line")
        key,status=m.groups()
        need(key not in rows and status in statuses,"duplicate or unknown focused status")
        owner(key)
        rows[key]=status
    need(bool(rows),"empty focused inventory")
    return rows


def compare_focused(old,current,universe,families=FOCUSED_FAMILIES):
    """Same instrumented source, diagnostic only. Missing is not killed."""
    report={}
    for family,expected in families.items():
        belongs=lambda k: re.fullmatch(re.escape(family)+r"__mutmut_[0-9]+",k) is not None
        target={k for k in universe if belongs(k)}
        need(target and target<=set(old),"historical target partition incomplete")
        need(all(old[k] in TERMINAL for k in target),"historical target nonterminal")
        prior={k for k in target if old[k]=="survived"}
        need(len(prior)==expected,"historical survivor count changed")
        outcomes={k:current.get(k,"missing") for k in sorted(prior)}
        counts=dict(Counter(outcomes.values()))
        report[family]={"target_inventory":len(target),"target_ids_sha256":digest_ids(target),"historical_survived":len(prior),
                        "historical_survivor_ids_sha256":digest_ids(prior),
                        "same_id_killed":counts.get("killed",0),"still_survived":counts.get("survived",0),
                        "other_or_unobserved":len(prior)-counts.get("killed",0)-counts.get("survived",0),
                        "outcomes":counts,"individual_outcomes":outcomes,
                        "new_target_ids":len({k for k in current if belongs(k)}-target),
                        "missing_target_ids":len(target-set(current))}
    return report


def historical_pr_reference(g,run,pin):
    """Provider PR metadata can move after a run. Never substitute its head
    for the pinned run SHA, effective checkout parents or artifact provenance."""
    refs=[p for p in run["pull_requests"] if p["number"]==pin["pr"]]
    need(len(refs)==1 and refs[0]["base"]["sha"]==pin["base"],"focused PR lineage mismatch")
    live=refs[0]["head"]["sha"]
    need(SHA.fullmatch(live),"invalid PR reference")
    if live!=pin["head"]:
        cmp=g("compare/"+pin["head"]+"..."+live)
        need(cmp["merge_base_commit"]["sha"]==pin["head"] and cmp["behind_by"]==0
             and cmp["ahead_by"]>0,"historical PR reference not a descendant")
    return live


def focused_comparison(get=get_json,fetch=get_bytes):
    """Read the exact successful attempt-1 shards and focal receipt.
    Compare only the two reviewed families, not the whole mutation campaign.
    """
    result={"authority":"DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH",
            "status":"UNKNOWN","acceptance":"REVIEW_REQUIRED","baseline_comparable":None}
    try:
        def g(path):return get(REPO,path)
        def f(path):return fetch(REPO,path)
        def source(pin):
            run=g("actions/runs/"+str(pin["run"]))
            need(run["id"]==pin["run"] and run["head_sha"]==pin["head"] and run["event"]=="pull_request"
                 and run["path"].split("@")[0]==WORKFLOW and run["workflow_id"]==364807671
                 and run["repository"]["full_name"]==REPO and run["run_attempt"]==pin["attempt"]
                 and run["status"]=="completed","focused origin run mismatch")
            historical_pr_reference(g,run,pin)
            commit=g("git/commits/"+pin["checkout"])
            need(commit["sha"]==pin["checkout"] and [p["sha"] for p in commit["parents"]]==[pin["base"],pin["head"]],
                 "effective checkout lineage mismatch")
            tree=g("git/trees/"+commit["tree"]["sha"]+"?recursive=1")
            need(tree["truncated"] is False,"incomplete effective checkout tree")
            blobs={x["path"]:x["sha"] for x in tree["tree"] if x["type"]=="blob"}
            need(all(blobs.get(k)==v for k,v in FOCUSED_BLOBS.items()),"mutation input source drift")
            jobs=g("actions/runs/"+str(pin["run"])+"/attempts/1/jobs?per_page=100")
            by={x["name"]:x for x in jobs["jobs"]}
            need(jobs["total_count"]==len(jobs["jobs"])==len(by),"incomplete or ambiguous jobs")
            page=g("actions/runs/"+str(pin["run"])+"/artifacts?per_page=100")
            arts={x["name"]:x for x in page["artifacts"]}
            need(page["total_count"]==len(page["artifacts"])==len(arts),"incomplete or ambiguous artifacts")
            return run,by,arts
        receipts=[];environments=[]
        def retrieve(pin,jobs,arts,jobname,artname):
            job=jobs[jobname];a=arts[artname];w=a["workflow_run"]
            need(job["status"]=="completed" and job["conclusion"]=="success" and a["expired"] is False
                 and w["id"]==pin["run"] and w["head_sha"]==pin["head"],"artifact producer mismatch")
            log=f("actions/jobs/"+str(job["id"])+"/logs").decode();lines=log.splitlines()
            need("Artifact ID "+str(a["id"]) in log
                 and "SHA256 digest of uploaded artifact zip is "+a["digest"].removeprefix("sha256:") in log,
                 "artifact upload not linked to first attempt")
            checkouts=[lines[i+1].split()[-1] for i,x in enumerate(lines[:-1]) if "git log -1 --format=%H" in x]
            need(checkouts==[pin["checkout"]],"actual mutation checkout mismatch")
            python=[x.split("Successfully set up CPython ",1)[1] for x in lines if "Successfully set up CPython " in x]
            installed=[x.split("Successfully installed ",1)[1].split() for x in lines if "Successfully installed " in x]
            need(len(python)==1 and len(installed)==1 and "mutmut-3.8.0" in installed[0],"runtime evidence missing")
            environments.append((python[0],sorted(installed[0])))
            raw=f("actions/artifacts/"+str(a["id"])+"/zip")
            need(a["digest"]=="sha256:"+hashlib.sha256(raw).hexdigest(),"artifact digest mismatch")
            receipts.append({"run":pin["run"],"attempt":1,"job":job["id"],"artifact":a["id"],"digest":a["digest"]})
            return raw,a["digest"]
        before,bjobs,barts=source(FOCUSED_OLD)
        after,ajobs,aarts=source(FOCUSED_NEW)
        need(before["conclusion"]=="failure" and after["conclusion"]=="success","unexpected campaign result")
        raw,digest=retrieve(FOCUSED_OLD,bjobs,barts,"plus-backend-mutmut-preflight","s19-backend-preflight")
        pre=read_archive(raw,digest,["preflight.json"])["preflight.json"]
        need(pre["identity"]["checkout"]==FOCUSED_OLD["checkout"],"historic preflight checkout mismatch")
        inventory,members=verify_dynamic_preflight(pre,archive_text(raw,digest,"mutmut-results-all.txt"),exact_required=True)
        target={k for k in inventory if any(re.fullmatch(re.escape(p)+r"__mutmut_[0-9]+",k) for p in FOCUSED_FAMILIES)}
        previous={}
        for name,ids in sorted(members.items()):
            if not ids&target:continue
            raw,digest=retrieve(FOCUSED_OLD,bjobs,barts,"plus-backend-mutmut-shard ("+name+")","s19-backend-shard-"+name)
            rows=verify_dynamic_shard(name,read_archive(raw,digest,["shard.json"])["shard.json"],pre,inventory,ids)
            need(not set(previous)&set(rows),"overlapping historical target shards")
            previous.update(rows)
        need(target<=set(previous),"historical target evidence missing")
        need(ajobs["plus-backend-mutmut"]["conclusion"]=="success"
             and all(ajobs[n]["conclusion"]=="skipped" for n in ("lite-frontend-stryker","plus-frontend-stryker","plus-backend-mutmut-preflight")),
             "focused scope mismatch")
        raw,digest=retrieve(FOCUSED_NEW,ajobs,aarts,"plus-backend-mutmut-focused","s19-plus-backend-mutmut-focused")
        need(receipts[-1]["artifact"]==15824842812 and receipts[-1]["job"]==144870663330,"focused receipt pin mismatch")
        need(archive_text(raw,digest,"mutmut-exit-code.txt").strip()=="0","focused execution failed")
        current=focused_inventory(archive_text(raw,digest,"mutmut-results.txt"))
        families=compare_focused(previous,current,inventory)
        result.update(status="TARGET_ID_COMPARISON",report_kind="LEGACY_NON_KILLED_LISTING",families=families,receipts=receipts,
                      source_blobs=FOCUSED_BLOBS,old_checkout=FOCUSED_OLD["checkout"],new_checkout=FOCUSED_NEW["checkout"],
                      logged_python_and_installed_packages_match=all(e==environments[0] for e in environments),
                      historical_total=len(inventory),historical_environment_sha256=pre["identity"]["environment_sha256"],historical_target_partitions=len(receipts)-2,
                      focused_inventory_count=len(current),
                      limits="Same instrumented source and IDs; only logged runtime compared, not full environment hash. Other code/tests can differ. No causal attribution, baseline equivalence, global score, acceptance, reuse or dispatch.")
    except Exception as exc:
        result.update(reason=str(exc) if isinstance(exc,ValueError) else type(exc).__name__)
    return result


FOCUSED_EXPORT_SUCCESSOR={"pr":72,"head":"3d5047a5a62d997e1c6511c4bb86663eb1224ccd",
                          "base":FOCUSED_NEW["base"],"run":47316139153}


def observe_focused_export_successor(get=get_json):
    """Observe the exact repair, not a substitute for the missing full report."""
    pin=FOCUSED_EXPORT_SUCCESSOR
    result={"authority":"ADVISORY_ONLY_NO_EXECUTION_NO_PASS_NO_REUSE","status":"UNKNOWN",
            "pr":pin["pr"],"run":pin["run"],"head":pin["head"],"dispatch_authorized":False}
    try:
        def g(path):return get(REPO,path)
        p=g("pulls/"+str(pin["pr"]))
        need(p["state"]=="open" and p["head"]["sha"]==pin["head"]
             and p["head"]["repo"]["full_name"]==p["base"]["repo"]["full_name"]==REPO
             and p["base"]["ref"]=="sci/dep04-ev-l-ui-plus-20261203","export successor moved")
        cmp=g("compare/"+FOCUSED_NEW["head"]+"..."+pin["head"])
        need(cmp["merge_base_commit"]["sha"]==FOCUSED_NEW["head"] and cmp["behind_by"]==0
             and cmp["ahead_by"]==1 and len(cmp["files"])==1
             and cmp["files"][0]["filename"]==WORKFLOW,"export repair lineage mismatch")
        r=g("actions/runs/"+str(pin["run"]))
        need(r["head_sha"]==pin["head"] and r["id"]==pin["run"] and r["path"].split("@")[0]==WORKFLOW
             and r["workflow_id"]==364807671 and r["repository"]["full_name"]==REPO
             and r["event"]=="pull_request" and r["run_attempt"]==1,"export repair run mismatch")
        refs=[x for x in r["pull_requests"] if x["number"]==pin["pr"]]
        need(len(refs)==1 and refs[0]["head"]["sha"]==pin["head"] and refs[0]["base"]["sha"]==pin["base"],
             "export repair PR run mismatch")
        need(g("pulls/"+str(pin["pr"]))["head"]["sha"]==pin["head"],"export successor moved during observation")
        if r["status"]=="completed":
            need(isinstance(r["conclusion"],str),"missing export repair conclusion")
            action="REVIEW_FULL_EXPORT" if r["conclusion"]=="success" else "RECOVER_FULL_EXPORT"
        else:
            need(r["status"] in ("queued","in_progress","waiting","pending","requested") and r["conclusion"] is None,
                 "unknown export run state")
            action="WAIT_EXISTING_FULL_EXPORT"
        return result|{"status":"EXACT_EXPORT_SUCCESSOR_OBSERVED","action":action,
                       "provider_status":r["status"],"provider_conclusion":r["conclusion"],
                       "scope_verified":False,"full_inventory_verified":False}
    except Exception as exc:
        return result|{"reason":str(exc) if isinstance(exc,ValueError) else type(exc).__name__}


def compare_complete_focused(historical, receipt, raw, checkout):
    """Cross-check full export against the original target identities, not omissions."""
    need(historical["status"]=="TARGET_ID_COMPARISON"
         and historical["report_kind"]=="LEGACY_NON_KILLED_LISTING"
         and historical["old_checkout"]==FOCUSED_OLD["checkout"]
         and historical["new_checkout"]==FOCUSED_NEW["checkout"]
         and historical["authority"]=="DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH"
         and historical["acceptance"]=="REVIEW_REQUIRED"
         and historical["baseline_comparable"] is None,"unverified historical cohort")
    identity=receipt["identity"]
    need(receipt["schema"]==1 and receipt["authority"]=="FOCUSED_EXECUTION_DIAGNOSTIC_ONLY"
         and receipt["acceptance"]=="REVIEW_REQUIRED" and receipt["baseline_comparable"] is None
         and identity["checkout"]==checkout and SHA.fullmatch(checkout)
         and identity["mutmut"]=="3.8.0" and isinstance(identity["python"],str)
         and all(HEX.fullmatch(identity[k]) for k in ("config_sha256","requirements_sha256",
                   "qa_requirements_sha256","environment_sha256"))
         and type(receipt["exit_code"]) is int and receipt["exit_code"]==0,"full receipt identity mismatch")
    current=focused_inventory(raw)
    need(receipt["inventory"]==current and receipt["total"]==len(current)
         and receipt["inventory_sha256"]==digest_ids(current),"full inventory mismatch")
    families={}
    need(set(historical["families"])==set(FOCUSED_FAMILIES),"historical family mismatch")
    for family,expected in FOCUSED_FAMILIES.items():
        h=historical["families"][family]
        target={k for k in current if re.fullmatch(re.escape(family)+r"__mutmut_[0-9]+",k)}
        prior=h["individual_outcomes"]
        need(len(target)==h["target_inventory"] and digest_ids(target)==h["target_ids_sha256"]
             and len(prior)==expected==h["historical_survived"]
             and digest_ids(prior)==h["historical_survivor_ids_sha256"] and set(prior)<=target,
             "target universe differs from original preflight")
        outcomes={k:current[k] for k in sorted(prior)}
        counts=dict(Counter(outcomes.values()))
        families[family]={"historical_survived":expected,"target_inventory":len(target),
            "same_id_killed":counts.get("killed",0),"still_survived":counts.get("survived",0),
            "other_or_unobserved":expected-counts.get("killed",0)-counts.get("survived",0),
            "all_target_terminal":all(current[k] in TERMINAL for k in target),
            "outcomes":counts,"individual_outcomes":outcomes,
            "historical_survivor_ids_sha256":digest_ids(prior)}
    return {"families":families,"full_inventory_count":len(current),
            "target_identity_verified":True,
            "environment_hash_matches_historical":identity["environment_sha256"]==historical["historical_environment_sha256"]}



# Exact reviewed native receipts. Test-only successors retain all earlier
# scope checks. These are provenance pins, never a new acceptance baseline.
FOCUSED_RECEIPT_PINS=(
    FOCUSED_EXPORT_SUCCESSOR|{"checkout":"1e595f83d057b417982b775a08596b7df1bcfc2c",
        "job":144984638096,"scope_job":144984199893,"test_blob":"a99aa1d61f2f5a47f7aaebe3ca6301d0312f990d",
        "artifact":15839201525,"digest":"sha256:e5100ce5f87db31051a34875eb07218a08b30a81bc66c157f6ebd24aecbb22a3"},
    {"pr":75,"run":47341427466,"head":"0227e63bf8ed0620b69ccca5c59cecb8b7b8f07d",
        "base":"3d5047a5a62d997e1c6511c4bb86663eb1224ccd","checkout":"8d6247003b41e402cadf9224fcb7de2ac8842dfd",
        "job":145073596029,"scope_job":145072901248,"test_blob":"4b99196b8f1954a4be42328b3d3fc3b530c3d541",
        "artifact":15857351859,"digest":"sha256:d073903f6bda46477a5c0a579a9aff1bbe6592dd31d938cdbcb8c28a8e7ae41a"},
    {"pr":76,"run":47445490536,"head":"444369a0d14bf2ceff668a283f147fa3b1d021f5",
        "base":"0227e63bf8ed0620b69ccca5c59cecb8b7b8f07d","checkout":"9e783c57b491cac26b9f690c51d29c8624dd13a6",
        "job":145434341620,"scope_job":145433797217,"test_blob":"f06fa2be6f6d0a2944faaf9f22847e99104c7097",
        "artifact":15903342744,"digest":"sha256:ba17a8b8f299a69f745b228ad79d60962853eb69c85575ca2a8c73de9a237d7c"},
    {"pr":78,"run":47471455974,"head":"bb3e06f0b88d78e0022b770da873756c0cf73c7f",
        "base":"444369a0d14bf2ceff668a283f147fa3b1d021f5","checkout":"1108b932b1ddf3f4044d1ed55e3045c3c6ebaf23",
        "reviewed_commits":("381354008c49d3de7a6256bacc8fad5dafe35707","bb3e06f0b88d78e0022b770da873756c0cf73c7f"),
        "job":145521180441,"scope_job":145520775367,"test_blob":"d46d38ec1a5ccffeb74031616265883bec13d95a",
        "artifact":15915767995,"digest":"sha256:797093910e879b5c991890ed1cb75de9fb4492bdeb707c1cbc00355044f2c925"},
)
# Historical compatibility: this pin now denotes an observed, completed receipt.
FOCUSED_PENDING_SUCCESSOR={k:FOCUSED_RECEIPT_PINS[-1][k] for k in ("pr","run","head","base")}


def compare_focused_receipt_pair(before, after):
    """Only compare exact inventories in the same instrumented environment."""
    a,b=before["inventory"],after["inventory"]
    ia,ib=before["identity"],after["identity"]
    keys={"checkout","mutmut","python","config_sha256","requirements_sha256",
          "qa_requirements_sha256","environment_sha256"}
    need(set(ia)==set(ib)==keys and ia["checkout"]!=ib["checkout"]
         and all(ia[k]==ib[k] for k in keys-{"checkout"}),"focused environment mismatch")
    need(before["total"]==after["total"]==len(a)==len(b)==7769
         and before["inventory_sha256"]==after["inventory_sha256"] and set(a)==set(b),
         "focused successor inventory mismatch")
    counts=Counter((a[k],b[k]) for k in a)
    regressions={k:{"before":a[k],"after":b[k]} for k in sorted(a) if a[k]=="killed" and b[k]!="killed"}
    return {"same_environment":True,"inventory_count":len(a),
            "transitions":[{"before":x,"after":y,"count":n} for (x,y),n in sorted(counts.items())],
            "regressions":regressions,"survived_to_killed":counts[("survived","killed")]}


def observe_pending_focused_successor(get=get_json):
    pin=FOCUSED_PENDING_SUCCESSOR
    result={"status":"UNKNOWN","pr":pin["pr"],"run":pin["run"],"head":pin["head"],
            "authority":"ADVISORY_ONLY_NO_EXECUTION_NO_PASS_NO_REUSE"}
    try:
        def g(path):return get(REPO,path)
        r=g("actions/runs/"+str(pin["run"]))
        need(r["id"]==pin["run"] and r["head_sha"]==pin["head"]
             and r["repository"]["full_name"]==REPO and r["workflow_id"]==364807671
             and r["path"].split("@")[0]==WORKFLOW and r["event"]=="pull_request"
             and r["run_attempt"]==1,"focused successor run mismatch")
        historical_pr_reference(g,r,pin)
        p=g("pulls/"+str(pin["pr"]))
        need(p["state"]=="open" and p["head"]["sha"]==pin["head"] and p["base"]["sha"]==pin["base"],
             "focused successor PR moved")
        if r["status"]=="completed":
            action="REVIEW_RESULT" if r["conclusion"]=="success" else "RECOVER_RESULT"
        else:
            need(r["status"] in ("queued","in_progress","waiting","pending","requested")
                 and r["conclusion"] is None,"focused successor state unknown")
            action="WAIT_EXISTING"
        return result|{"status":"EXACT_SUCCESSOR_OBSERVED","action":action}
    except Exception as exc:
        return result|{"reason":str(exc) if isinstance(exc,ValueError) else type(exc).__name__}



def verify_focused_test_successor(pin,cmp):
    """Exact, linear reviewed commits and only the native witness file."""
    need(pin in FOCUSED_RECEIPT_PINS[1:],"unreviewed focused successor")
    commits=pin.get("reviewed_commits",(pin["head"],))
    need(cmp["merge_base_commit"]["sha"]==pin["base"] and cmp["behind_by"]==0
         and cmp["ahead_by"]==len(commits) and cmp["total_commits"]==len(commits)
         and len(cmp["commits"])==len(commits)
         and [r["sha"] for r in cmp["commits"]]==list(commits)
         and all([p["sha"] for p in row["parents"]]==[parent]
                 for row,parent in zip(cmp["commits"],(pin["base"],)+commits[:-1]))
         and len(cmp["files"])==1 and cmp["files"][0]["filename"]=="backend/tests/test_solve.py"
         and cmp["files"][0]["status"]=="modified","not exact test-only successor")


def focused_full_comparison(historical,successor,get=get_json,fetch=get_bytes,*,receipt_pin=None,include_receipt=False):
    pin=FOCUSED_RECEIPT_PINS[0] if receipt_pin is None else receipt_pin
    result={"authority":"DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH","status":"UNKNOWN",
            "acceptance":"REVIEW_REQUIRED","baseline_comparable":None,"run":pin["run"],"head":pin["head"]}
    if receipt_pin is None and successor.get("action")!="REVIEW_FULL_EXPORT":
        return result|{"reason":"Full export not completed successfully"}
    try:
        def g(path):return get(REPO,path)
        def f(path):return fetch(REPO,path)
        run=g("actions/runs/"+str(pin["run"]))
        need(run["id"]==pin["run"] and run["head_sha"]==pin["head"]
             and run["repository"]["full_name"]==REPO and run["workflow_id"]==364807671
             and run["path"].split("@")[0]==WORKFLOW and run["event"]=="pull_request"
             and run["run_attempt"]==1 and run["status"]=="completed" and run["conclusion"]=="success",
             "full export run mismatch")
        historical_pr_reference(g,run,pin)
        if receipt_pin is not None:
            need(pin in FOCUSED_RECEIPT_PINS[1:],"unreviewed focused successor")
            cmp=g("compare/"+pin["base"]+"..."+pin["head"])
            verify_focused_test_successor(pin,cmp)
        jobs=g("actions/runs/"+str(pin["run"])+"/attempts/1/jobs?per_page=100")
        by={j["name"]:j for j in jobs["jobs"]}
        need(jobs["total_count"]==len(jobs["jobs"])==len(by),"incomplete export jobs")
        job=by["plus-backend-mutmut-focused"]
        need(job["id"]==pin["job"] and job["status"]=="completed" and job["conclusion"]=="success"
             and by["plus-backend-mutmut"]["conclusion"]=="success"
             and all(by[n]["conclusion"]=="skipped" for n in ("lite-frontend-stryker","plus-frontend-stryker",
                       "plus-backend-mutmut-preflight","plus-backend-mutmut-shard")),"export scope mismatch")
        scope=by["change-scope"]
        need(scope["id"]==pin["scope_job"] and scope["conclusion"]=="success","export scope job mismatch")
        sl=f("actions/jobs/"+str(scope["id"])+"/logs").decode()
        need([m.group(1) for line in sl.splitlines() if (m:=re.fullmatch(r"\S+ S19 mutation scope: (full|focused|docs-only)",line))]==["focused"],"scope not focused")
        log=f("actions/jobs/"+str(job["id"])+"/logs").decode()
        lines=log.splitlines()
        checkouts=[lines[i+1].split()[-1] for i,x in enumerate(lines[:-1]) if "git log -1 --format=%H" in x]
        need(len(checkouts)==1 and SHA.fullmatch(checkouts[0]),"actual export checkout unknown")
        checkout=checkouts[0]
        need(checkout==pin["checkout"],"export checkout pin mismatch")
        commit=g("git/commits/"+checkout)
        need(commit["sha"]==checkout and [p["sha"] for p in commit["parents"]]==[pin["base"],pin["head"]],
             "export checkout lineage mismatch")
        tree=g("git/trees/"+commit["tree"]["sha"]+"?recursive=1")
        blobs={x["path"]:x["sha"] for x in tree["tree"] if x["type"]=="blob"}
        need(tree["truncated"] is False and all(blobs.get(k)==v for k,v in FOCUSED_BLOBS.items())
             and blobs.get("backend/tests/test_solve.py")==pin["test_blob"]
             and blobs.get(WORKFLOW)=="da81232b172a2de2e2824f99e8e2540a2caf6986","export source drift")
        page=g("actions/runs/"+str(pin["run"])+"/artifacts?name=s19-plus-backend-mutmut-focused&per_page=100")
        need(page["total_count"]==len(page["artifacts"])==1,"missing or ambiguous focused archive")
        a=page["artifacts"][0];w=a["workflow_run"]
        need(a["id"]==pin["artifact"] and a["digest"]==pin["digest"]
             and a["name"]=="s19-plus-backend-mutmut-focused" and not a["expired"]
             and w["id"]==pin["run"] and w["head_sha"]==pin["head"]
             and "Artifact ID "+str(a["id"]) in log
             and "SHA256 digest of uploaded artifact zip is "+a["digest"].removeprefix("sha256:") in log,
             "export artifact provenance mismatch")
        raw=f("actions/artifacts/"+str(a["id"])+"/zip");digest=a["digest"]
        receipt=read_archive(raw,digest,["focused-inventory.json"])["focused-inventory.json"]
        need(archive_text(raw,digest,"mutmut-exit-code.txt").strip()=="0","nonzero export exit")
        comparison=compare_complete_focused(historical,receipt,archive_text(raw,digest,"mutmut-results-all.txt"),checkout)
        return result|comparison|{"status":"FULL_TARGET_ID_COMPARISON","checkout":checkout,
            "artifact":a["id"],"digest":digest,"job":job["id"],
            "limits":"Diagnostic same-ID outcomes only. Not causal attribution, global score or baseline acceptance."}|({"_receipt":receipt} if include_receipt else {})
    except Exception as exc:
        return result|{"reason":str(exc) if isinstance(exc,ValueError) else type(exc).__name__}


def focused_successor_chain(historical,baseline,get=get_json,fetch=get_bytes):
    result={"authority":"DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH",
            "acceptance":"REVIEW_REQUIRED","baseline_comparable":None,"status":"UNKNOWN"}
    try:
        need(baseline["status"]=="FULL_TARGET_ID_COMPARISON","baseline receipt unavailable")
        prior=baseline["_receipt"]
        stages=[]
        tracked=set()
        for pin in FOCUSED_RECEIPT_PINS[1:]:
            current=focused_full_comparison(historical,{},get,fetch,receipt_pin=pin,include_receipt=True)
            need(current["status"]=="FULL_TARGET_ID_COMPARISON",current.get("reason","successor receipt unavailable"))
            raw=current.pop("_receipt")
            stage=compare_focused_receipt_pair(prior,raw)
            stages.append({k:current[k] for k in ("head","run","checkout","artifact","digest","job")}|stage)
            tracked.update(stage["regressions"])
            prior=raw
        return result|{"status":"FOCUSED_SUCCESSORS_VERIFIED","latest":current,"stages":stages,
                       "tracked_regression_outcomes":{k:prior["inventory"][k] for k in sorted(tracked)},
                       "final_inventory_counts":dict(Counter(prior["inventory"].values()))}
    except Exception as exc:
        return result|{"reason":str(exc) if isinstance(exc,ValueError) else type(exc).__name__}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description="Read-only S19 observation of one explicit PR")
    parser.add_argument("--pr",type=int,default=CURRENT_REVIEWED_PR)
    args=parser.parse_args()
    try:result=get_observation(pr_number=args.pr)
    except Exception as exc:
        result={"authority":"ADVISORY_ONLY_NO_EXECUTION_NO_PASS_NO_REUSE","status":"UNKNOWN",
                "pr":args.pr,"reason":str(exc) if isinstance(exc,ValueError) else type(exc).__name__}
    if args.pr==CURRENT_REVIEWED_PR:
        result["reviewed_campaigns"]=reviewed_campaigns()
        result["focused_comparison"]=focused_comparison()
        result["focused_export_successor"]=observe_focused_export_successor()
        result["focused_full_comparison"]=focused_full_comparison(result["focused_comparison"],result["focused_export_successor"],include_receipt=True)
        result["focused_successor_chain"]=focused_successor_chain(result["focused_comparison"],result["focused_full_comparison"])
        result["focused_full_comparison"].pop("_receipt",None)
    print(json.dumps(result,ensure_ascii=False,indent=2))
