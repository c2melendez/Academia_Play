"""Read-only closure inventory for the current MM110 design, not a gate ledger.
Preserve historical depth labels; neither a declared CI label nor a successful
contract suite proves academic, empirical, manual or source acceptance.
"""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEPTH_NAMES = ("M0_M1","M2","M3","M4","M5","M6","M7","M8","M9")
DEPTH_STATES = {"EXISTING_FOUNDATION","EXISTING_CORE","EXISTING_CORE_WITH_TRANSFER_GAPS",
                "NEW_INTERACTION_PENDING_CI","PRIOR_INTERACTION_CI_VERIFIED",
                "FORMATIVE_INTERACTION_CI_VERIFIED"}

def require(ok,message):
    if not ok:
        raise ValueError(message)

def indexed(rows,key):
    result={r[key]:r for r in rows}
    require(len(result)==len(rows),"duplicate "+key)
    return result

def closure_inventory(manifest,trace,scope,lab,depths):
    objectives=indexed(manifest["objectives"],"objective_id")
    expected={f"mm110-f{i:02d}" for i in range(1,68)}
    require(set(objectives)==expected,"current design inventory changed")
    course=indexed(manifest["courses"],"course_id")["unah-mm110"]
    require(len(course["objective_ids"])==67 and set(course["objective_ids"])==expected,"course scope mismatch")
    require(course["review_status"]=="REVIEW_REQUIRED","course review status needs separate review")
    require(scope["official_denominator"]=="UNKNOWN" and scope["adoption_status"]=="PENDING_HUMAN_APPROVAL","scope authority changed; reconcile before use")
    require(lab["authority"]=="APPLICABILITY_CANDIDATE_NO_GATE_PROMOTION","lab authority mismatch")
    owner={}
    for m in manifest["modules"]:
        for o in m["objective_ids"]:
            require(o not in owner,"duplicate module owner")
            owner[o]=m["module_id"]
    require(set(owner)==expected,"module scope mismatch")
    tr=indexed(trace["families"],"objective_id")
    sc=indexed(scope["families"],"objective_id")
    lb=indexed(lab["families"],"objective_id")
    require(set(tr)==set(sc)==set(lb)==expected,"trace/scope/lab join mismatch")
    dd={}
    for batch in depths:
        require(batch["authority"]=="INITIAL_BODY_REVIEW_NO_GATE_PROMOTION","depth authority mismatch")
        for f in batch["families"]:
            o="mm110-"+f["family"].lower()
            require(o in expected and o not in dd,"duplicate or foreign depth family")
            require(owner[o] in batch["module_batch"],"depth module mismatch")
            require(f["status"] in DEPTH_STATES and bool(f["anchors"].strip()) and bool(f["finding"].strip()),"invalid depth record")
            dd[o]=f
    questions=indexed(scope["scope_questions"],"id")
    require(set(questions)=={"C5-COMPLEX","C5-SYSTEMS","C5-CURRENT"},"scope question inventory changed")
    for q in questions.values():
        require(q["status"]=="REVIEW_REQUIRED" and q["official_scope"]=="UNKNOWN" and set(q["related_objectives"])<=expected,"scope authority mismatch")
    rows=[]
    for o in sorted(expected):
        t,s,l=tr[o],sc[o],lb[o]
        require(t["module_id"]==s["module_id"]==l["module_id"]==owner[o],"family module mismatch")
        require(l["family"]==o[-3:].upper() and l["status"]=="REVIEW_REQUIRED" and l["certification_transfer"] is False,"lab authority mismatch")
        require(s["depth_status"]=="REVIEW_REQUIRED","scope depth review changed")
        require(all(t["assessment"].get(k)=="REVIEW_REQUIRED" for k in ("academic","empirical","manual_accessibility","lab_applicability")),"review state changed; inspect evidence")
        d=dd.get(o)
        status=d["status"] if d else "MISSING_RECORD"
        related=[k for k,q in questions.items() if o in q["related_objectives"] or k=="C5-CURRENT"]
        rows.append({"objective_id":o,"family":l["family"],"module_id":owner[o],
                     "depth_record":status,"bibliographic_review":"REVIEW_REQUIRED",
                     "book_anchors":d["anchors"] if d else None,
                     "scope_questions":sorted(related),
                     "lab_scenario_ids":l["scenario_ids"],
                     "lab_review":"REVIEW_REQUIRED","academic":"REVIEW_REQUIRED",
                     "empirical":"REVIEW_REQUIRED","manual_accessibility":"REVIEW_REQUIRED",
                     "acceptance":"UNKNOWN","gate_authority":"NONE"})
    counts=Counter(r["depth_record"] for r in rows)
    return {"authority":"DIAGNOSTIC_ONLY_NO_PASS","scope":"CURRENT_DESIGN_NOT_OFFICIAL_SYLLABUS",
            "families":rows,"registered_families":len(rows),
            "depth_records_present":len(dd),"depth_missing":[r["family"] for r in rows if r["depth_record"]=="MISSING_RECORD"],
            "depth_record_states":dict(counts),"lab_review_required":len(rows),
            "scope_questions_open":sorted(questions),"accepted_curricular_units":None,
            "approved_competency_denominator":None,"portfolio_denominator":None,
            "limitations":"Historical labels are not current SHA receipts; review requirements are not a second gate ledger."}

def inputs():
    def read(name):
        return json.loads((ROOT/"docs/mm110"/("MM110_"+name+".json")).read_text(encoding="utf8"))
    return [read(n) for n in ("MANIFEST","DESIGN_TRACE","P11_SCOPE_RECONCILIATION","LAB_APPLICABILITY")]+[[read("P11_DEPTH_"+n) for n in DEPTH_NAMES]]

if __name__=="__main__":
    print(json.dumps(closure_inventory(*inputs()),ensure_ascii=False,indent=2))
