"""Read-only recovery plan for the active S19 sharded PR.
Historical evidence only. No native execution, acceptance, REUSE or gate changes.
"""
import fnmatch
import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from urllib.parse import urlencode
from adm_evidence import get_json, get_bytes, read_archive, need, SHA, HEX

REPO="c2melendez/precision-lab-plus"
WORKFLOW=".github/workflows/s19-mutation.yml"
PR=49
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

def cancelled_observation(pr, run, head):
    """Preserve a cancelled S19 attempt as incomplete evidence, never UNKNOWN/PASS."""
    need(run.get("status")=="completed" and run.get("conclusion")=="cancelled","invalid cancelled S19 run")
    need(pr.get("head",{}).get("repo",{}).get("full_name")==REPO and pr.get("base",{}).get("repo",{}).get("full_name")==REPO,
         "cancelled run repository provenance mismatch")
    attempt=run.get("run_attempt")
    pull_requests=run.get("pull_requests",[])
    need(pr.get("head",{}).get("sha")==head and run.get("head_sha")==head and run.get("event")=="pull_request" and run.get("path","").split("@",1)[0]==WORKFLOW and len(pull_requests)==1 and pull_requests[0].get("number")==PR,"cancelled run head, workflow, or event mismatch")
    need(SHA.fullmatch(head) and type(run.get("id")) is int and run["id"]>0
         and type(attempt) is int and attempt>=1,"invalid cancelled S19 identity")
    return {"authority":"ADVISORY_ONLY_NO_EXECUTION_NO_PASS_NO_REUSE",
            "status":"REVIEW_REQUIRED","repository":REPO,"pr":PR,
            "run_id":run["id"],"latest_attempt":attempt,"pr_head":head,"workflow_path":WORKFLOW,
            "failure_classification":"CANCELLED_NO_FINAL_RECEIPT",
            "acceptance":"REVIEW_REQUIRED","baseline_comparable":None,
            "limits":"La ejecución fue cancelada; no hay recibo final por mutante, artefacto backend ni base válida para PASS, REUSE o planificación residual."}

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

def get_observation(get=get_json,fetch=get_bytes):
    def g(path):return get(REPO,path)
    def f(path):return fetch(REPO,path)
    pr=g(f"pulls/{PR}")
    need(pr.get("state")=="open" and pr["head"]["repo"]["full_name"]==REPO and pr["base"]["repo"]["full_name"]==REPO,"no active S19 PR")
    head=pr["head"]["sha"];need(SHA.fullmatch(head),"invalid PR head")
    page=g("actions/runs?"+urlencode({"head_sha":head,"event":"pull_request","per_page":100}))
    need(page["total_count"]==len(page["workflow_runs"]),"incomplete S19 runs page")
    runs=[r for r in page["workflow_runs"] if r.get("path","").split("@",1)[0]==WORKFLOW and r["head_sha"]==head and len(r.get("pull_requests",[]))==1 and r["pull_requests"][0].get("number")==PR]
    need(runs,"no S19 run for current PR head")
    def valid_timestamp(value):
        if not isinstance(value,str):
            return False
        try:
            normalized=value[:-1]+"+00:00" if value.endswith("Z") else value
            return datetime.fromisoformat(normalized).tzinfo is not None
        except ValueError:
            return False
    need(all(valid_timestamp(candidate.get("created_at")) for candidate in runs),"invalid S19 run timestamp")
    def timestamp_key(value):
        normalized=value[:-1]+"+00:00" if value.endswith("Z") else value
        return datetime.fromisoformat(normalized).timestamp()
    r=max(runs,key=lambda x:(timestamp_key(x["created_at"]),x["id"]));run=r["id"];attempt=r["run_attempt"]
    if r["status"]=="completed" and r["conclusion"]=="cancelled":
        # A cancelled receipt stays attributable only while the observed PR head
        # is still current. A later push must be observed again from scratch.
        need(g(f"pulls/{PR}")["head"]["sha"]==head,"S19 PR moved during cancelled observation")
        return cancelled_observation(pr,r,head)
    need(r["status"]=="completed" and r["conclusion"]=="failure" and attempt>=2,"S19 is not a completed repeated failure")
    # Attempt 1 generated the retained evidence. The latest attempt proves the
    # parsing failure still persists; it is not a new six-shard execution.
    def jobs(a):
        page=g(f"actions/runs/{run}/attempts/{a}/jobs?per_page=100")
        need(page["total_count"]==len(page["jobs"]),"incomplete S19 jobs")
        result={j["name"]:j for j in page["jobs"]}
        need(len(result)==len(page["jobs"]),"ambiguous S19 job names")
        return result
    original=jobs(1);latest=jobs(attempt)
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
    source_pr=[p for p in r["pull_requests"] if p["number"]==PR][0]
    if g(f"pulls/{PR}")["head"]["sha"]!=head:
        raise ValueError("S19 PR moved during observation")
    return {**result,"repository":REPO,"pr":PR,"run_id":run,"latest_attempt":attempt,
            "failed_job_id":failure["id"],"failure_classification":"INFRA_SHUTDOWN_NO_FINAL_REPORT",
            "pr_head":head,"execution_base":source_pr["base"]["sha"],"current_base":base,
            "current_base_matches_execution":base==source_pr["base"]["sha"],"receipts":receipts,
            "observed_at":datetime.now(timezone.utc).isoformat()}

if __name__=="__main__":
    try:result=get_observation()
    except Exception as exc:
        result={"authority":"ADVISORY_ONLY_NO_EXECUTION_NO_PASS_NO_REUSE","status":"UNKNOWN",
                "reason":str(exc) if isinstance(exc,ValueError) else type(exc).__name__}
    print(json.dumps(result,ensure_ascii=False,indent=2))
