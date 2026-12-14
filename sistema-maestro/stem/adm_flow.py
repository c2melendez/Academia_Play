"""RE-01/04/05/06/07: actual CI flow observations, including unsuccessful runs.
Distinct from semantic productivity, publication and academic active hours.
"""
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.parse import urlencode
from adm_evidence import get_json, PLAY, SIM, COORDINATOR, WORKFLOWS, COORDINATOR_WORKFLOW, need
from pace import when, SHA

REPOS={**WORKFLOWS,COORDINATOR:COORDINATOR_WORKFLOW}
OUTCOMES={"success","failure","cancelled","timed_out","action_required","neutral","skipped","stale","startup_failure"}
def span(a,b):
    a,b=when(a),when(b)
    need(a<=b,"invalid time interval")
    return a,b

def union_seconds(intervals):
    merged=[]
    for a,b in sorted(intervals):
        if merged and a<=merged[-1][1]:
            merged[-1]=(merged[-1][0],max(merged[-1][1],b))
        else: merged.append((a,b))
    return sum((b-a).total_seconds() for a,b in merged)

def overlap_seconds(a,b):
    intersections=[(max(x,u),min(y,v)) for x,y in a for u,v in b if max(x,u)<min(y,v)]
    return union_seconds(intersections)

def measure_run(repo,run,jobs,*,attempt_run=None):
    need(repo in REPOS and run["workflow_id"]==REPOS[repo] and run["repository"]["full_name"]==repo,"run scope")
    need(run["event"] in ("push","pull_request") and run["status"]=="completed" and run["conclusion"] in OUTCOMES,"run not complete")
    need(type(run["id"]) is int and run["id"]>0 and type(run["run_attempt"]) is int and run["run_attempt"]>0 and SHA.fullmatch(run["head_sha"]),"run identity")
    created,ended=span(run["created_at"],run["updated_at"])
    attempt_created=created
    retry_started=None
    if run["run_attempt"]>1:
        identity=("id","run_attempt","workflow_id","head_sha","event","status","conclusion")
        need(attempt_run is not None and all(attempt_run.get(k)==run[k] for k in identity)
             and (attempt_run.get("repository") or {}).get("full_name")==repo,"retry attempt identity")
        retry_started,attempt_ended=span(attempt_run["run_started_at"],attempt_run["updated_at"])
        attempt_created=when(attempt_run["created_at"])
        need(created<=retry_started<=attempt_ended<=ended and created<=attempt_created<=attempt_ended,
             "retry interval outside run")
        ended=attempt_ended
    rows=[];ids=set();inherited_jobs=0
    for j in jobs:
        need(j["run_id"]==run["id"] and j["run_attempt"]==run["run_attempt"] and j["head_sha"]==run["head_sha"],"job provenance")
        need(type(j["id"]) is int and j["id"]>0 and j["id"] not in ids,"duplicate job")
        ids.add(j["id"])
        need(j["status"]=="completed" and j["conclusion"] in OUTCOMES,"incomplete job")
        if not j.get("started_at") and not j.get("completed_at") and j["conclusion"]=="skipped":continue
        a,b=span(j["started_at"],j["completed_at"])
        need(created<=a<=b<=ended,"job outside run")
        if retry_started is not None and a<retry_started:
            # A partial rerun can list a carried-forward job under the new
            # attempt number even though its execution ended before the retry.
            need(b<=retry_started,"job crosses retry boundary")
            inherited_jobs+=1
            continue
        rows.append({"job_id":j["id"],"name":j["name"],"conclusion":j["conclusion"],"start":j["started_at"],"end":j["completed_at"],"runner_seconds":(b-a).total_seconds()})
    need(bool(rows),"no measured jobs")
    intervals=[span(j["start"],j["end"]) for j in rows]
    first_job=min(a for a,b in intervals)
    return {"repository":repo,"run_id":run["id"],"attempt":run["run_attempt"],"head_sha":run["head_sha"],"event":run["event"],"conclusion":run["conclusion"],"created_at":run["created_at"],"updated_at":run["updated_at"],"jobs":rows,
            "attempt_created_at":attempt_run["created_at"] if retry_started is not None else run["created_at"],
            "inherited_jobs":inherited_jobs,
            "time_to_first_job_seconds":(first_job-attempt_created).total_seconds() if first_job>=attempt_created else None,
            "runner_seconds":sum(j["runner_seconds"] for j in rows),"job_union_seconds":union_seconds(intervals),
            "failed_job_seconds":sum(j["runner_seconds"] for j in rows if j["conclusion"] in ("failure","timed_out")),
            "academic_active_hours":None}

def observe(repo,get=get_json,limit=5):
    need(type(limit) is int and 1<=limit<=5,"bounded history")
    payload=get(repo,"actions/workflows/"+str(REPOS[repo])+"/runs?"+urlencode({"per_page":20}))
    by_run={}
    for index,r in enumerate(payload["workflow_runs"]):
        if r.get("status")!="completed" or r.get("event") not in ("push","pull_request"):
            continue
        run_id=r.get("id")
        key=run_id if type(run_id) is int and run_id>0 else ("invalid",index)
        by_run.setdefault(key,[]).append(r)
    rows=[];errors=[]
    for candidates in list(by_run.values())[:limit]:
        r=candidates[0]
        if len(candidates)!=1:
            errors.append({"run_id":r["id"],"status":"UNKNOWN","reason":"ambiguous workflow run listing",
                           "attempts":[candidate.get("run_attempt") for candidate in candidates]})
            continue
        try:
            # Latest attempt only; do not claim completeness of earlier reruns.
            path=f"actions/runs/{r['id']}/attempts/{r['run_attempt']}"
            attempt=get(repo,path) if r["run_attempt"]>1 else None
            data=get(repo,path+"/jobs?per_page=100")
            need(data["total_count"]==len(data["jobs"]),"incomplete jobs page")
            rows.append(measure_run(repo,r,data["jobs"],attempt_run=attempt))
        except Exception as exc:
            errors.append({"run_id":r.get("id"),"attempt":r.get("run_attempt"),"status":"UNKNOWN",
                           "reason":str(exc) if isinstance(exc,ValueError) else "provider unavailable or inconsistent"})
    return {"runs":rows,"errors":errors}

def publication_snapshot(audit):
    """Consume the preceding audit's technical observations, never infer acceptance.

    The snapshot is as of the audit, not the end of the flow report. Missing
    or inconsistent evidence stays UNKNOWN; it is not a failed publication.
    """
    members={}
    valid={}
    for member,repo in (("PLAY",PLAY),("SIM",SIM)):
        unknown={"status":"UNKNOWN","technical_publication_verified":None}
        members[repo]=unknown
        try:
            need(audit["authority"]=="OBSERVATION_ONLY_NO_PASS_NO_REUSE","audit authority")
            observed=when(audit["observed_at"])
            checkout=audit["heads"][member]
            need(isinstance(checkout,str) and SHA.fullmatch(checkout),"audit checkout")
            need(not any(k in audit["errors"] for k in (member,member+"_HEAD",member+"_RUNS")),"invalid audit snapshot")
            p=audit["adm_pages_publication"][member]
            need(p["authority"]=="OBSERVATION_ONLY_NO_PASS_NO_REUSE" and p["provider"]=="GITHUB_PAGES","publication authority")
            need(p["status"]=="PAGES_NATIVE_CI_AND_MARKER_SHA_MATCH" and p["current_live_verified"] is True
                 and p["checkout"]==checkout and p["certification_transfer"] is False
                 and p["closure_authorized"] is False,"publication identity or authority")
            ids=("run_id","pages_run","pages_attempt","deploy_job")
            need(all(type(p[k]) is int and p[k]>0 for k in ids) and p["run_id"]!=p["pages_run"],"invalid publication identity")
            valid[repo]=(p["run_id"],p["pages_run"],p["deploy_job"])
            members[repo]={"status":"VERIFIED_AT_AUDIT_SNAPSHOT","technical_publication_verified":True,
                           "observed_at":observed.isoformat(),"checkout":checkout,**{k:p[k] for k in ids}}
        except (ValueError,TypeError,KeyError,AttributeError):
            continue
    # Do not count a producer copied from the other member as independent evidence.
    if len(valid)==2 and (set(valid[PLAY][:2])&set(valid[SIM][:2]) or valid[PLAY][2]==valid[SIM][2]):
        for repo in (PLAY,SIM):
            members[repo]={"status":"UNKNOWN","technical_publication_verified":None}
    verified=sum(v["technical_publication_verified"] is True for v in members.values())
    return {"authority":"TECHNICAL_SNAPSHOT_ONLY_NO_PASS_NO_REUSE","members":members,
            "verified_members":verified,"unknown_members":2-verified,
            "accepted_positions":None,"published_positions":None,"conversion_rate":None,
            "causal_savings_seconds":None,"closure_authorized":False}

def read_publication_audit(path="stem-implementation-audit.json"):
    try:
        with open(path,encoding="utf-8") as f:return json.load(f)
    except (OSError,ValueError):return None

def report(observe_fn=observe,*,publication_audit=None):
    members={};errors={}
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures={repo:pool.submit(observe_fn,repo) for repo in REPOS}
        for repo,f in futures.items():
            try:
                data=f.result()
                members[repo]=data
            except Exception:
                errors[repo]="UNKNOWN_PROVIDER"
    def intervals(repo):
        return [span(j["start"],j["end"]) for r in members.get(repo,{}).get("runs",[]) for j in r["jobs"]]
    def summary(repo):
        member=members.get(repo)
        if member is None:return None
        runs=member["runs"]
        unobserved=len(member["errors"])
        status="UNKNOWN" if not runs else "PARTIAL" if unobserved else "COMPLETE_SAMPLE"
        coverage={"coverage_status":status,"observed_runs":len(runs),"unobserved_runs":unobserved}
        if not runs:return coverage
        run_outcomes=Counter(r["conclusion"] for r in runs)
        job_seconds=Counter()
        for run in runs:
            for job in run["jobs"]:
                job_seconds[job["conclusion"]]+=job["runner_seconds"]
        return {**coverage,"distinct_heads":len({r["head_sha"] for r in runs}),"failed_runs":run_outcomes["failure"],
                "run_outcomes":dict(run_outcomes),"job_runner_seconds_by_outcome":dict(job_seconds),
                "runner_seconds":sum(r["runner_seconds"] for r in runs),"failed_job_seconds":sum(r["failed_job_seconds"] for r in runs),
                "non_success_run_runner_seconds":sum(r["runner_seconds"] for r in runs if r["conclusion"]!="success"),
                "active_academic_hours":None}
    # Compare only the shared observed time envelope, not disjoint sample windows.
    # This is coverage of observations, not continuous runner or academic activity.
    a,b=intervals(PLAY),intervals(SIM)
    common=None
    if a and b:
        start=max(min(x for x,y in a),min(x for x,y in b))
        end=min(max(y for x,y in a),max(y for x,y in b))
        if start<end:
            common=(start,end)
    summaries={r:summary(r) for r in REPOS}
    overlap_coverage="UNKNOWN"
    if common is not None:
        overlap_coverage=("COMPLETE_SAMPLE" if all(summaries[r]["coverage_status"]=="COMPLETE_SAMPLE"
                           for r in (PLAY,SIM)) else "PARTIAL")
    elif a and b:
        overlap_coverage="NO_COMMON_WINDOW"
    return {"schema":1,"authority":"OBSERVED_CI_FLOW_NO_PASS_NO_REUSE","adm_publication_snapshot":publication_snapshot(publication_audit),"observed_at":datetime.now(timezone.utc).isoformat(),"members":members,"errors":errors,"summary":summaries,
            "adm_cross_member_runner_overlap_seconds":overlap_seconds(a,b) if common is not None else None,
            "adm_cross_member_overlap_coverage":overlap_coverage,
            "adm_cross_member_common_window_seconds":(common[1]-common[0]).total_seconds() if common else None,
            "limits":"Latest five completed push/PR runs per repo; newest attempt only, excluding jobs carried over from earlier attempts. Coverage counts apply to this sample. Timing totals and runner overlap use observed jobs only; overlap is unknown without a common observation window and partial when either sample has missing receipts. Time to first job starts at creation of the measured attempt when observable. Academic active time, causal speedup and semantic PASS are outside this report."}

if __name__=="__main__":
    print(json.dumps(report(publication_audit=read_publication_audit()),ensure_ascii=False,indent=2))
