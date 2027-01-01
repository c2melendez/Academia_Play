"""STEM-05/06: append-only observational checkpoints in continuity.json.

The schema is optional on legacy branches. A digest binds a checkpoint's bytes;
it is not proof of provider authenticity. Callers authenticate the source archive
and use a real expected-head Git ref CAS for publication. A candidate observation
never becomes an accepted main record, product PASS, REUSE or dispatch.
"""
import hashlib
import json
import re
from copy import deepcopy
from datetime import datetime

FIELD = "stem_vigence_checkpoint"
SCHEMA = "STEM_CONTINUITY_1"
AP = "c2melendez/Academia_Play"
REPOS = {"PLAY":"c2melendez/desafio-gramatical","SIM":"c2melendez/academia-paa-phuma"}
AUTHORITY = {"pull_request":"CANDIDATE_OBSERVATION_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH",
             "push":"MAIN_OBSERVATION_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH"}
STATES = {"IMPLEMENTADO","IMPLEMENTADO — VIGENTE","REVALIDACIÓN PENDIENTE","REABIERTO POR REGRESIÓN",
          "NO_VERIFICADO","PENDIENTE","PARCIAL","EN_VALIDACION","BLOQUEADO","NO_APLICA"}
GRAPH_STATES = {"TRACKED_CHANGE","UNCLASSIFIED_TRACKED_CHANGE_REVIEW","NO_TRACKED_CHANGE_OBSERVED",
                "FIRST_NATIVE_TRACKED_BASELINE","UNKNOWN","NOT_ADAPTED"}
ADM_KEYS = {(r,f"STEM-{n:02d}") for r in REPOS.values() for n in range(1,9)}
KEYS = {(r,s) for r in REPOS.values() for s in ("STEM-01","STEM-04")}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def exact(obj, keys):
    need(isinstance(obj,dict) and set(obj)==set(keys.split()),"unexpected checkpoint fields")


def sha(value):
    return isinstance(value,str) and re.fullmatch(r"[0-9a-f]{40}",value) is not None


def hex256(value):
    return isinstance(value,str) and re.fullmatch(r"[0-9a-f]{64}",value) is not None


def archive_digest(value):
    return isinstance(value,str) and value.startswith("sha256:") and hex256(value[7:])


def positive(value):
    return type(value) is int and value>0


def nonempty(value):
    return isinstance(value,str) and bool(value.strip())


def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),
                                     ensure_ascii=False,allow_nan=False).encode()).hexdigest()


def git_blob(raw):
    need(isinstance(raw,bytes),"checkpoint must be exact Git bytes")
    return hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest()


def timestamp(value):
    need(nonempty(value),"missing observation timestamp")
    t=datetime.fromisoformat(value.replace("Z","+00:00"))
    need(t.tzinfo is not None,"observation timestamp missing timezone")
    return t


def receipt(obj, checkout):
    exact(obj,"run_id job_id artifact_id checkout digest")
    need(all(positive(obj[k]) for k in ("run_id","job_id","artifact_id")) and
         sha(checkout) and obj["checkout"]==checkout and archive_digest(obj["digest"]),
         "invalid checkpoint receipt identity")


def record(obj,row):
    if obj is None:return
    need(isinstance(obj,dict),"invalid historical record")
    keys="repository stem scope head coordinator_head evidence_sha256 origin"
    if obj.get("origin")=="REVIEWED_HISTORICAL_AUDIT":
        exact(obj,keys+" source")
        receipt(obj["source"],obj["coordinator_head"])
    else:
        exact(obj,keys)
        need(obj["origin"]=="NATIVE_SCOPE_REVIEW","unknown record authority")
    need(all(obj[k]==row[k] for k in ("repository","stem","scope")) and
         sha(obj["head"]) and sha(obj["coordinator_head"]) and hex256(obj["evidence_sha256"]),
         "record identity differs from checkpoint scope")


def strings(items):
    return isinstance(items,list) and all(nonempty(x) for x in items) and len(items)==len(set(items))


def validate_event(event, previous):
    exact(event,"authority previous_event_sha256 writer source observed_at heads cells event_sha256")
    need(event["previous_event_sha256"]==(previous["event_sha256"] if previous else None),
         "checkpoint predecessor mismatch")
    need(hex256(event["event_sha256"]) and digest({k:v for k,v in event.items() if k!="event_sha256"})==event["event_sha256"],
         "checkpoint event digest mismatch")
    writer=event["writer"]
    exact(writer,"branch expected_head expected_continuity_blob")
    need(nonempty(writer["branch"]) and sha(writer["expected_head"]) and sha(writer["expected_continuity_blob"]),
         "invalid checkpoint writer CAS identity")
    source=event["source"]
    exact(source,"repository run_id job_id attempt event pr head_sha checkout base_sha artifact_id digest report_sha256")
    kind=source["event"]
    need(kind in AUTHORITY and event["authority"]==AUTHORITY[kind] and source["repository"]==AP,
         "checkpoint authority/source mismatch")
    need(all(positive(source[k]) for k in ("run_id","job_id","attempt","artifact_id")) and
         all(sha(source[k]) for k in ("head_sha","checkout","base_sha")) and
         archive_digest(source["digest"]) and hex256(source["report_sha256"]),"invalid archive identity")
    if kind=="pull_request":
        need(positive(source["pr"]),"missing candidate PR")
    else:
        need(source["pr"] is None and source["head_sha"]==source["checkout"]==source["base_sha"],
             "main observation checkout mismatch")
    heads=event["heads"]
    exact(heads,"AP PLAY SIM")
    need(all(sha(v) for v in heads.values()) and heads["AP"]==source["base_sha"],"observed coordinator mismatch")
    t=timestamp(event["observed_at"])
    if previous:need(t>=timestamp(previous["observed_at"]),"out-of-order observation")
    rows=event["cells"]
    # Four-row records remain immutable. Once expanded, never drop a member or axis.
    expanded = isinstance(rows,list) and len(rows)==len(ADM_KEYS)
    expected = ADM_KEYS if expanded else KEYS
    need(not previous or len(previous["cells"])<=len(expected),"checkpoint scope downgrade")
    need(isinstance(rows,list) and len(rows)==len(expected),"incomplete checkpoint scopes")
    seen=set()
    for row in rows:
        exact(row,"repository stem scope observed_head status initial last_accepted native_current cell_sha256 graph native_receipt next_action")
        key=(row["repository"],row["stem"])
        need(key in expected and key not in seen,"duplicate or unknown checkpoint scope")
        seen.add(key)
        member=next(k for k,r in REPOS.items() if r==row["repository"])
        need(row["observed_head"]==heads[member] and nonempty(row["scope"]) and
             row["status"] in STATES and hex256(row["cell_sha256"]) and nonempty(row["next_action"]),
             "checkpoint cell identity mismatch")
        for k in ("initial","last_accepted","native_current"):record(row[k],row)
        need(row["initial"] is not None or row["last_accepted"] is None,"accepted record without initial record")
        native=row["native_current"]
        if native is not None:
            need(native["head"]==row["observed_head"] and native["coordinator_head"]==heads["AP"] and
                 row["last_accepted"]==native,"native record not bound to observed revision")
        if row["native_receipt"] is not None:
            need(row["stem"]!="STEM-01" and native is not None,"receipt not bound to native review")
            receipt(row["native_receipt"],row["observed_head"])
        if key not in KEYS:
            active=row["status"] in ("IMPLEMENTADO","IMPLEMENTADO — VIGENTE")
            need(active==(native is not None),"unverified ADM implementation")
            need(not active or row["native_receipt"] is not None,"missing ADM execution receipt")
        if row["stem"]=="STEM-04" and native is not None:
            need(row["native_receipt"] is not None,"missing native M0 receipt")
        graph=row["graph"]
        exact(graph,"status baseline_sha256 observed_sha256 affected_groups unresolved_boundary complete_acceptance_boundary")
        need(graph["status"] in GRAPH_STATES and
             all(v is None or hex256(v) for v in (graph["baseline_sha256"],graph["observed_sha256"])) and
             strings(graph["affected_groups"]) and strings(graph["unresolved_boundary"]) and
             graph["complete_acceptance_boundary"] is False,"invalid or overclaimed tracked boundary")
        if graph["status"] not in ("UNKNOWN","NOT_ADAPTED"):
            need(hex256(graph["baseline_sha256"]) and hex256(graph["observed_sha256"]) and
                 bool(graph["unresolved_boundary"]),"missing tracked boundary fingerprints or residual")
    if expanded:
        pair=[r["native_current"] is not None for r in rows if r["stem"]=="STEM-07"]
        need(all(pair) or not any(pair),"unilateral shared capability")
    need(seen==expected,"incomplete checkpoint scope set")


def validate_checkpoint(cp):
    if FIELD not in cp:return []
    try:
        journal=cp[FIELD]
        exact(journal,"schema events")
        need(cp.get("repository_full_name")==AP and cp.get("active_branch")=="main",
             "checkpoint must extend coordinator continuity, not curriculum")
        need(journal["schema"]==SCHEMA and isinstance(journal["events"],list) and journal["events"],
             "invalid checkpoint journal")
        prev=None
        seen=set()
        for event in journal["events"]:
            validate_event(event,prev)
            s=event["source"]
            identity=(s["run_id"],s["attempt"],s["artifact_id"])
            need(identity not in seen,"duplicate observation receipt")
            seen.add(identity)
            prev=event
        return []
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError) as exc:
        return ["STEM continuity: "+str(exc)]


def append_checkpoint(raw,event,*,observed_head,observed_branch):
    """Pure write preparation. Publish resulting bytes with non-force ref CAS
    against observed_head; never bypass a changed ref or retry blindly.
    Authentication of the artifact/checkout is a separate precondition.
    """
    cp=json.loads(raw)
    need(not validate_checkpoint(cp),"invalid previous checkpoint")
    w=event["writer"]
    need(sha(observed_head) and w["expected_head"]==observed_head and
         w["branch"]==observed_branch and w["expected_continuity_blob"]==git_blob(raw),
         "checkpoint CAS conflict: reload exact branch and continuity blob")
    result=deepcopy(cp)
    journal=result.setdefault(FIELD,{"schema":SCHEMA,"events":[]})
    journal["events"].append(deepcopy(event))
    need(not validate_checkpoint(result),"invalid append, duplicate receipt or predecessor")
    return result


def checkpoint_summary(cp):
    errors=validate_checkpoint(cp)
    need(not errors,"; ".join(errors))
    if FIELD not in cp:
        return {"status":"NO_DURABLE_STEM_CHECKPOINT","authority":"OBSERVATION_ONLY",
                "reuse_authorized":False,"dispatch_authorized":False}
    events=cp[FIELD]["events"];event=events[-1]
    return {"status":"DURABLE_OBSERVATION_ONLY","events":len(events),
            "event_sha256":event["event_sha256"],"authority":event["authority"],
            "source":deepcopy(event["source"]),"observed_at":event["observed_at"],
            "heads":deepcopy(event["heads"]),
            "scopes":[{"repository":r["repository"],"stem":r["stem"],"scope":r["scope"],
                       "observed_status":r["status"],"observed_head":r["observed_head"],
                       "initial":deepcopy(r["initial"]),"last_accepted_observed":deepcopy(r["last_accepted"]),
                       "native_receipt":deepcopy(r["native_receipt"]),"graph":deepcopy(r["graph"]),
                       "next_action":r["next_action"]} for r in event["cells"]],
            "live_validity_verified":False,"product_pass":False,"reuse_authorized":False,
            "dispatch_authorized":False}
