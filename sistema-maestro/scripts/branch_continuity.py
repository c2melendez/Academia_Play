"""Read-only STEM-06 extension to provider reconciliation (branch-local evidence).
Never updates checkpoints, merges, deploys, skips tests or assigns PASS.
"""
import argparse
import base64
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, urlencode
from provider_evidence import REPOSITORY, get_json
from validate_academia_play import validate_continuity
from stem_continuity import FIELD, checkpoint_summary, git_blob

sys.path.append(str(Path(__file__).resolve().parents[1] / "stem"))
from pace import summarize

BRANCHES=("main","curriculum/mm110")
SHA=re.compile(r"[0-9a-f]{40}")
CONTRACTS=".github/workflows/academia-play-contracts.yml"
CURRICULUM_WORKFLOWS=(CONTRACTS,".github/workflows/f01-browser.yml",".github/workflows/f01-postgres-qa.yml")

def valid_sha(value):
    if not isinstance(value,str) or not SHA.fullmatch(value):
        raise ValueError("invalid observed SHA")
    return value

def branch_head(get,branch):
    return valid_sha(get("git/ref/heads/"+quote(branch,safe="/"))["object"]["sha"])

def checkpoint(get,sha):
    item=get("contents/continuity.json?"+urlencode({"ref":sha}))
    if item["encoding"]!="base64":
        raise ValueError("unsupported checkpoint encoding")
    raw=base64.b64decode("".join(item["content"].split()),validate=True)
    data=json.loads(raw.decode("utf-8"))
    if FIELD in data and item.get("sha")!=git_blob(raw):
        raise ValueError("STEM continuity checkpoint blob identity mismatch")
    if validate_continuity(data) or data["repository_full_name"]!=REPOSITORY:
        raise ValueError("invalid checkpoint identity")
    return data

def run_report(get,sha,branch):
    payload=get("actions/runs?"+urlencode({"head_sha":sha,"per_page":100}))
    rows=payload["workflow_runs"]
    if payload["total_count"]>len(rows):
        raise ValueError("incomplete workflow run page")
    required=(CONTRACTS,) if branch=="main" else CURRICULUM_WORKFLOWS
    results=[]
    for path in required:
        candidates=[r for r in rows if r.get("head_sha")==sha and r.get("head_branch")==branch and r.get("path","").split("@",1)[0]==path and r.get("event") in ("push","pull_request","workflow_dispatch") and (r.get("repository") or {}).get("full_name")==REPOSITORY]
        candidates.sort(key=lambda r:(r.get("created_at",""),r["id"]),reverse=True)
        if not candidates:
            results.append({"workflow":path,"state":"NO_CURRENT_RUN"})
            continue
        r=candidates[0]
        status=r.get("status")
        conclusion=r.get("conclusion")
        state=("PENDING" if status!="completed" else "FAILED_OR_NON_SUCCESS" if conclusion!="success" else "PR_RESULT_REQUIRES_CHECKOUT_VERIFICATION" if r["event"]=="pull_request" else "SUCCESS_REPORTED_REQUIRES_STEP_VERIFICATION")
        results.append({"workflow":path,"run_id":r["id"],"attempt":r.get("run_attempt"),"event":r["event"],"state":state})
    return results


# Read the real curricular dossier, manifest and limited approval from the
# curricular HEAD, not from main or the historical reuse snapshot.
UNI_ROOT="sistema-maestro/docs/mm110/"
UNI_PATHS={"dossier":UNI_ROOT+"MM110_RECONSTRUCCION_CURRICULAR.json",
           "manifest":UNI_ROOT+"MM110_MANIFEST.json",
           "approval":UNI_ROOT+"MM110_REVISION_F01.json"}

def read_pinned_json(get,sha,path):
    item=get("contents/"+path+"?"+urlencode({"ref":sha}))
    if item.get("encoding")!="base64":
        raise ValueError("unsupported curricular file encoding")
    raw=base64.b64decode("".join(item["content"].split()),validate=True)
    blob=hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest()
    if item.get("sha")!=blob:
        raise ValueError("curricular blob identity mismatch")
    return json.loads(raw),blob

def unique_rows(rows,key):
    result={}
    if not isinstance(rows,list):
        raise ValueError("invalid curricular rows")
    for row in rows:
        value=row.get(key)
        if not isinstance(value,str) or not value.strip() or value in result:
            raise ValueError("invalid or duplicate curricular identifier")
        result[value]=row
    return result

def uni_projection(dossier,manifest,approval,cp):
    if dossier.get("course_code")!="MM-110" or dossier.get("provenance")!="RECONSTRUCTED_PROPOSED":
        raise ValueError("unexpected curricular dossier authority")
    if cp.get("active_course_id")!="unah-mm110" or cp.get("active_branch")!="curriculum/mm110":
        raise ValueError("curricular checkpoint identity mismatch")
    revision=cp.get("approved_design_revision")
    if (cp.get("course_design_status")!="DESIGN_APPROVED" or not isinstance(revision,str)
            or not re.fullmatch(r"[0-9a-f]{64}",revision) or approval.get("design_revision_id")!=revision
            or approval.get("approval_status")!="HUMAN_APPROVED"
            or approval.get("approval",{}).get("approved_revision_id")!=revision):
        raise ValueError("design approval revision mismatch")
    units=unique_rows(dossier["units"],"unit_id")
    if not units or any(not re.fullmatch(r"M[0-9]+",i) for i in units):
        raise ValueError("invalid proposed module inventory")
    courses=unique_rows(manifest["courses"],"course_id")
    course=courses["unah-mm110"]
    objectives=unique_rows(manifest["objectives"],"objective_id")
    routes=unique_rows(manifest["routes"],"route_id")
    declared=course["objective_ids"];declared_routes=course["route_ids"]
    if (not isinstance(declared,list) or not isinstance(declared_routes,list)
            or len(declared)!=len(set(declared)) or len(declared_routes)!=len(set(declared_routes))
            or set(declared)!={i for i,r in objectives.items() if r.get("course_id")=="unah-mm110"}
            or not set(declared_routes)<=set(routes)):
        raise ValueError("manifest course inventory mismatch")
    # Only F01 has explicit design approval in this receipt. F02–F07 are
    # registered objectives, not an approved course denominator or accepted IDs.
    if "mm110-f01" not in declared:
        raise ValueError("approved pilot objective missing")
    states=cp["module_states"]
    if not isinstance(states,dict) or not set(states)<=set(units):
        raise ValueError("checkpoint module absent from dossier")
    return {"authority":"OBSERVATION_ONLY_NO_PASS_NO_REUSE","status":"UNKNOWN",
            "course":"unah-mm110","dossier_status":dossier.get("adoption_status"),
            "proposed_modules":len(units),"registered_objectives":len(declared),
            "registered_routes":len(declared_routes),"approved_design_revision":revision,
            "approval_scope":approval.get("scope"),"approved_competency_denominator":None,
            "accepted_competencies":None,"remaining":None,"percentage":None,
            "modules":[{"id":i,"title":r["title"],"checkpoint_status":states.get(i,"UNKNOWN")}
                       for i,r in units.items()],
            "unresolved_questions":dossier.get("unresolved_questions",[]),
            "portfolio_denominator":None,"decision":"MEASURE",
            "limits":"Proposed modules and registered objectives are not accepted competencies. No teacher, empirical or publication inference."}

def observe_uni(get,sha,cp):
    try:
        data={};blobs={}
        for key,path in UNI_PATHS.items():
            data[key],blobs[path]=read_pinned_json(get,sha,path)
        result=uni_projection(data["dossier"],data["manifest"],data["approval"],cp)
        return {**result,"checkout":sha,"source_blobs":blobs,"checkpoint_pointer":cp["repo_head_sha"]}
    except Exception as exc:
        return {"status":"UNKNOWN","checkout":sha,"reason":str(exc) if isinstance(exc,ValueError) else type(exc).__name__,
                "approved_competency_denominator":None,"accepted_competencies":None,"decision":"MEASURE"}

def uni_work_selection(head, macro, reviewed_pace=None):
    """Select advisory UNI work from reviewed windows, without adjudicating them."""
    result = {"checkout": head, "course": "unah-mm110", "dispatch_authorized": False,
              "authority": "DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH"}
    try:
        if reviewed_pace is None:
            reviewed_pace = {"windows": []}
        windows = reviewed_pace["windows"]
        if not isinstance(windows, list) or any(
            w.get("line") != "UNI" or w.get("repository") != REPOSITORY
            or w.get("scope") != result["course"] for w in windows
        ):
            raise ValueError("ventanas ajenas al alcance UNI de MM-110")
        diagnosis = summarize(reviewed_pace)
        if any(report["after_sha"] != head for report in diagnosis["members"]):
            raise ValueError("la ventana más reciente no termina en el HEAD curricular")
        if windows:
            blobs = macro.get("source_blobs") if isinstance(macro, dict) else None
            if (not isinstance(blobs, dict) or set(blobs) != set(UNI_PATHS.values())
                    or any(not isinstance(v, str) or not SHA.fullmatch(v) for v in blobs.values())
                    or macro.get("checkout") != head
                    or macro.get("authority") != "OBSERVATION_ONLY_NO_PASS_NO_REUSE"):
                raise ValueError("identidad curricular sin verificar")
        actions = diagnosis["sac"]
        if any(row["action"] not in {"CONTINUE", "MEASURE_AND_CONTINUE"} for row in actions):
            action = "REVIEW_SAC"
        elif not actions or any(row["action"] == "MEASURE_AND_CONTINUE" for row in actions):
            action = "MEASURE_AND_CONTINUE"
        else:
            action = "CONTINUE"
        return {**result, "action": action, "sac": actions, "pace_decision": diagnosis["decision"]}
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        return {**result, "action": "REVIEW_INPUT", "sac": [],
                "reason": str(exc) if isinstance(exc, ValueError) else type(exc).__name__}


def audit(get, reviewed_uni_pace=None):
    heads={b:branch_head(get,b) for b in BRANCHES}
    main,work=(heads[b] for b in BRANCHES)
    compare=get("compare/"+main+"..."+work)
    ahead,behind=compare["ahead_by"],compare["behind_by"]
    if type(ahead) is not int or type(behind) is not int or min(ahead,behind)<0 or compare["base_commit"]["sha"]!=main:
        raise ValueError("invalid comparison")
    valid_sha(compare["merge_base_commit"]["sha"])
    branch_reports=[]
    uni=None;stem=None
    for branch,sha in heads.items():
        cp=checkpoint(get,sha)
        if branch=="curriculum/mm110":uni=observe_uni(get,sha,cp)
        elif branch=="main":stem=checkpoint_summary(cp)
        branch_reports.append({"branch":branch,"head":sha,"checkpoint_branch":cp["active_branch"],"checkpoint_sha":cp["repo_head_sha"],"checkpoint_state":"CURRENT_POINTER" if cp["active_branch"]==branch and cp["repo_head_sha"]==sha else "HISTORICAL_OR_STALE_POINTER","qa_evidence_sha":cp["qa_ci_verified_sha"],"qa_pointer_matches_head":cp["qa_ci_verified_sha"]==sha,"deployment_evidence_sha":cp["last_verified_deploy_sha"],"course_design_status":cp["course_design_status"],"active_module_id":cp["active_module_id"],"module_states":cp["module_states"],"runs":run_report(get,sha,branch)})
    if any(branch_head(get,b)!=sha for b,sha in heads.items()):
        return {"status":"INCONCLUSIVE","reason":"branch moved during observation","certification_transfer":False}
    return {"status":"RECONCILE_REQUIRED" if behind else "CURRICULUM_CONTAINS_MAIN","main_commits_missing":behind,"curriculum_commits_ahead":ahead,"branches":branch_reports,"uni_macro":uni,"uni_work_selection":uni_work_selection(work,uni,reviewed_uni_pace),"stem_vigence_checkpoint":stem,"certification_transfer":False,"render_status":"NOT_QUERIED_USE_EXISTING_P0_PROVIDER_RECONCILIATION","observed_at":datetime.now(timezone.utc).isoformat()}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reviewed-uni-pace", type=Path,
                        help="Ventanas UNI y proyecciones SAC previamente revisadas")
    args = parser.parse_args()
    reviewed_pace = None
    input_receipt = {"state": "NOT_SUPPLIED", "sha256": None}
    if args.reviewed_uni_pace is not None:
        try:
            raw = args.reviewed_uni_pace.read_bytes()
            input_receipt["sha256"] = hashlib.sha256(raw).hexdigest()
            reviewed_pace = json.loads(raw.decode("utf-8"))
            input_receipt["state"] = "SUPPLIED"
        except OSError:
            input_receipt["state"] = "UNREADABLE"
            reviewed_pace = {}
        except ValueError:
            input_receipt["state"] = "INVALID"
            reviewed_pace = {}
        if not isinstance(reviewed_pace, dict):
            input_receipt["state"] = "INVALID"
            reviewed_pace = {}
    token=os.environ.get("GITHUB_TOKEN")
    try:
        result=audit(lambda path:get_json("https://api.github.com/repos/"+REPOSITORY+"/"+path,token), reviewed_pace)
    except Exception as exc:
        result={"status":"INCONCLUSIVE","reason":type(exc).__name__,"certification_transfer":False}
    selection = result.get("uni_work_selection")
    if input_receipt["state"] == "SUPPLIED":
        if selection is None:
            input_receipt["state"] = "NOT_EVALUATED"
        elif selection["action"] == "REVIEW_INPUT":
            input_receipt["state"] = "REJECTED"
        else:
            input_receipt["state"] = "CONSUMED" if reviewed_pace["windows"] else "EMPTY"
    if selection is None:
        result["reviewed_uni_input"] = input_receipt
    else:
        selection["reviewed_input"] = input_receipt
    output=json.dumps(result,indent=2,ensure_ascii=False)
    print(output)
    summary=os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary,"a",encoding="utf-8") as stream:
            stream.write("\n### STEM-06 — observación de continuidad (solo lectura)\n\n```json\n"+output+"\n```\n")
    # Advisory: no false gate PASS and no new blocking dependency on provider availability.
    return 0

if __name__=="__main__":
    raise SystemExit(main())
