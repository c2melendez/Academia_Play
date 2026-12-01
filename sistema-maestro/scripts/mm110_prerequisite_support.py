"""Advisory recovery from independently observed skills, not access or mastery.
Mapping is a candidate operationalization of approved foundation/bridge clauses.
No inferred learner deficit from a missing observation; no exam disclosure.
"""
import json
from urllib.parse import quote
from pathlib import Path
SPEC=json.loads((Path(__file__).resolve().parents[1]/"docs/mm110/MM110_PREREQUISITE_SUPPORT.json").read_text(encoding="utf8"))
TARGETS=SPEC["targets"]
MODULES={t["target"]:t["module_id"] for t in TARGETS}

def recommendation(edge,views,foundation_options,probes=None):
    if edge.get("probe_group"):
        group=edge["probe_group"]
        report=(probes or {}).get(group)
        state=report["state"] if report else "DIRECT_EVIDENCE_UNAVAILABLE"
        action="NONE" if state=="OBSERVED" else "DIRECT_PROBE" if state in ("NOT_OBSERVED","REVIEW_AFTER_ATTEMPT") else "REVIEW_ONLY"
        return {**edge,"state":state,"action":action,"href":None if action=="NONE" else "/diagnostico#"+group,
                "components":report["components"] if report else []}
    source,skill=edge["source"],edge["skill"]
    view=views.get(source,{})
    c=view.get("coverage",view.get("subskill_coverage",{}))
    href="/f01" if source=="F01" else "/m1#"+source if MODULES[source]=="M1" else "/"+MODULES[source].lower()+"-"+source.lower()
    if skill is None or skill not in c.get("required",[]):
        state="DIRECT_EVIDENCE_UNAVAILABLE"
    elif skill in c.get("observed",[]):
        state="OBSERVED"
    elif skill in c.get("exhausted",[]):
        state="EXHAUSTED"
    elif skill in c.get("review_after_attempt",[]):
        state="REVIEW_AFTER_ATTEMPT"
    else:
        state="NOT_OBSERVED"
    action="NONE" if state=="OBSERVED" else "REVIEW_ONLY" if state in ("EXHAUSTED","DIRECT_EVIDENCE_UNAVAILABLE") else "PRACTICE"
    if action!="NONE":
        if source=="F01" and skill in foundation_options:
            item=foundation_options[skill]
            if item and action=="PRACTICE":
                href+="#"+item
            else:
                action="REVIEW_ONLY"
        elif source=="F01":
            action="REVIEW_ONLY"
            href+="#tutor" if skill=="inverse" else ""
        elif state=="DIRECT_EVIDENCE_UNAVAILABLE":
            action="REVIEW_ONLY"
        elif view.get("status") not in ("COMPLETE","EVIDENCE_COLLECTED") and action=="PRACTICE":
            action="REVIEW_THEN_ROUTE"
        else:
            if action=="PRACTICE":
                action="TARGETED_COVERAGE"
                href+=("/" if int(source[1:])<8 else "#")+quote(skill,safe="")
    return {**edge,"state":state,"action":action,"href":href if action!="NONE" else None}

def recovery_plan(views,foundation_options,probes=None):
    return {"scope":SPEC["scope"],"authority":"ADVISORY_ONLY",
            "targets":[{"target":t["target"],"module_id":t["module_id"],"title":t["title"],"supports":[recommendation(e,views,foundation_options,probes)
                       for e in t["supports"]]} for t in TARGETS]}
