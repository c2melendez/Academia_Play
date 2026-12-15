"""Read-only workflow overlap audit. Never skips, dispatches or certifies a gate."""
import argparse
from collections import defaultdict
from datetime import datetime
import hashlib
import json
from pathlib import Path
import yaml

SNAPSHOT=Path(__file__).with_name("workflow-observations.json")
COMMANDS=("npm ci","npm run typecheck","npm test","npm run build")

def seconds(step):
    if step.get("conclusion")!="success" or not step.get("started_at") or not step.get("completed_at"):
        return None
    a,b=(datetime.fromisoformat(step[k].replace("Z","+00:00")) for k in ("started_at","completed_at"))
    if a.tzinfo is None or b.tzinfo is None or b<a:
        raise ValueError("invalid step timestamps")
    return int((b-a).total_seconds())

def inventory(observations):
    rows=[]
    seen=set()
    for obs in observations:
        raw=obs["workflow_yaml"].encode("utf-8")
        blob=hashlib.sha1(("blob %d"%len(raw)).encode()+bytes([0])+raw).hexdigest()
        if blob!=obs["blob"]:
            raise ValueError("workflow Git blob mismatch")
        key=(obs["repository"],obs["run_id"])
        if key in seen:
            raise ValueError("duplicate run")
        seen.add(key)
        doc=yaml.load(obs["workflow_yaml"], Loader=yaml.BaseLoader)
        for job in obs["jobs"]:
            spec=doc["jobs"].get(job["name"])
            if not spec:
                raise ValueError("unsupported job naming: "+job["name"])
            runtime=next((s for s in spec["steps"] if str(s.get("uses","")).startswith("actions/setup-node@")),None)
            checkout=next((s for s in spec["steps"] if str(s.get("uses","")).startswith("actions/checkout@")),None)
            if not runtime or not checkout:
                continue
            by_name={s["name"]:s for s in job["steps"]}
            for step in spec["steps"]:
                command=step.get("run")
                if command not in COMMANDS:
                    continue
                if step.get("name") not in by_name:
                    continue
                observed=by_name[step["name"]]
                directory=step.get("working-directory",spec.get("defaults",{}).get("run",{}).get("working-directory","."))
                context={"runner":spec.get("runs-on"),"directory":directory,"setup_node":runtime.get("uses"),"setup_with":runtime.get("with",{}),"checkout":checkout.get("uses"),"checkout_with":checkout.get("with",{}),"workflow_env":doc.get("env",{}),"job_env":spec.get("env",{}),"step_env":step.get("env",{}),"shell":step.get("shell",spec.get("defaults",{}).get("run",{}).get("shell"))}
                rows.append({"repository":obs["repository"],"commit":obs["commit"],"workflow":obs["path"],"run_id":obs["run_id"],"job_id":job["id"],"command":command,"context":context,"condition":step.get("if"),"seconds":seconds(observed),"job_conclusion":job["conclusion"]})
    return rows

def audit(observations):
    groups=defaultdict(list)
    for row in inventory(observations):
        groups[(row["repository"],row["commit"],row["command"],row["context"]["directory"])].append(row)
    candidates=[]
    for key,rows in sorted(groups.items()):
        if len({r["workflow"] for r in rows})<2:
            continue
        # A matching command does not establish equivalent acceptance, including
        # earlier steps, action versions, lockfiles, guards and generated inputs.
        matching=all(r["context"]==rows[0]["context"] for r in rows)
        measured=[r["seconds"] for r in rows if r["seconds"] is not None and r["job_conclusion"]=="success"]
        candidates.append({"repository":key[0],"commit":key[1],"command":key[2],"directory":key[3],"classification":"SAME_DECLARED_CONTEXT_REVIEW" if matching else "CONTEXT_DIFF_REVIEW","observations":rows,"paired_runner_seconds_lower_bound":min(measured) if len(rows)==2 and len(measured)==2 else None,"reuse_authorized":False})
    return {"status":"DIAGNOSTIC_ONLY","candidates":candidates,"paired_runner_seconds_lower_bound":sum(c["paired_runner_seconds_lower_bound"] or 0 for c in candidates),"reuse_authorized":False}

def audit_backend_pairs(pairs):
    """Compare real paired Python suite observations, never adjudicate reuse.

    Counts can agree without identity or environment equivalence. Retain the
    distinct gate's fixture, guard, timeout, coverage and security obligations.
    Durations are reported by pytest, not wall time, cost, or measured savings.
    """
    import math
    import re
    sha=lambda x:isinstance(x,str) and re.fullmatch(r"[0-9a-f]{40}",x) is not None
    input_paths={"backend/pyproject.toml","backend/requirements.txt","backend/requirements-qa.txt"}
    setup_keys={"runner_version","image","image_version","provisioner","python","checkout_action","python_action"}
    summary_keys={"passed","skipped","xfailed","warnings"}
    workflow_paths={"CI":".github/workflows/ci.yml","CUMULATIVE":".github/workflows/in625-cumulative-certification.yml"}
    def need(ok,msg):
        if not ok:raise ValueError(msg)
    observed=[];seen=set();runs=set();jobs=set()
    for pair in pairs:
        key=(pair["repository"],pair["checkout"])
        need(pair["repository"]=="c2melendez/precision-lab-plus" and sha(pair["checkout"]) and sha(pair["head"])
             and pair["event"] in ("push","pull_request") and (pair["event"]!="push" or pair["checkout"]==pair["head"])
             and key not in seen,"invalid or duplicate checkout pair")
        seen.add(key)
        need(set(pair["inputs"])==input_paths and all(sha(v) for v in pair["inputs"].values()),"incomplete tracked inputs")
        rows=pair["observations"]
        need(len(rows)==2 and {r["kind"] for r in rows}==set(workflow_paths),"incomplete pair")
        by_kind={r["kind"]:r for r in rows}
        for row in rows:
            need(row["path"]==workflow_paths[row["kind"]] and sha(row["workflow_blob"]) and row["checkout"]==pair["checkout"]
                 and row["conclusion"]=="success","wrong workflow or checkout")
            need(type(row["run_id"]) is int and row["run_id"]>0 and row["run_id"] not in runs
                 and type(row["job_id"]) is int and row["job_id"]>0 and row["job_id"] not in jobs,"duplicate or invalid run/job")
            runs.add(row["run_id"]);jobs.add(row["job_id"])
            need(set(row["setup"])==setup_keys and all(isinstance(v,str) and v.strip() for v in row["setup"].values())
                 and sha(row["setup"]["checkout_action"]) and sha(row["setup"]["python_action"]),"incomplete observed setup")
            need(set(row["summary"])==summary_keys and all(type(v) is int and v>=0 for v in row["summary"].values())
                 and row["summary"]["passed"]>0,"invalid pytest result")
            need(type(row["seconds"]) in (int,float) and math.isfinite(row["seconds"]) and row["seconds"]>0,"invalid suite duration")
            need(isinstance(row["install"],str) and row["install"].startswith("pip install ")
                 and isinstance(row["command"],str) and row["command"].startswith("pytest ")
                 and "--cov-fail-under=75" in row["command"].split(),"unsupported observed commands")
        ci,gate=by_kind["CI"],by_kind["CUMULATIVE"]
        changed=[k for k in ("install","command","setup","summary") if ci[k]!=gate[k]]
        observed.append({"checkout":pair["checkout"],"head":pair["head"],"runs":[ci["run_id"],gate["run_id"]],
                         "jobs":[ci["job_id"],gate["job_id"]],"classification":"CONTEXT_DIFF_REVIEW" if changed else "SAME_OBSERVED_CONTEXT_REVIEW",
                         "different_fields":changed,"result_counts_equal":ci["summary"]==gate["summary"],
                         "paired_suite_seconds":round(min(ci["seconds"],gate["seconds"]),2),
                         "reuse_authorized":False})
    return {"authority":"DIAGNOSTIC_ONLY_NO_REUSE_NO_GATE_CHANGE","pairs":observed,
            "pair_count":len(observed),"paired_suite_seconds":round(sum(r["paired_suite_seconds"] for r in observed),2),
            "equivalence_proven":False,"reuse_authorized":False,"savings_seconds":None,
            "residual":["exact_test_identity_and_selection","resolved_dependency_bytes_and_effective_environment","distinct_gate_obligations"]}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("snapshot",nargs="?",type=Path,default=SNAPSHOT)
    args=parser.parse_args()
    snapshot=json.loads(args.snapshot.read_text(encoding="utf-8"))
    result=audit(snapshot["observations"])
    result["backend_overlap"]=audit_backend_pairs(snapshot.get("backend_pairs",[]))
    print(json.dumps(result,indent=2,ensure_ascii=False))
