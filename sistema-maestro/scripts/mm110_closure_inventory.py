"""Read-only closure inventory for the current MM110 design, not a gate ledger.
Preserve historical depth labels; neither a declared CI label nor a successful
contract suite proves academic, empirical, manual or source acceptance.
"""
import json
import re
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

# Fixed mapping from current family depth claims to specific executed browser
# assertions. F06/F07 share one combined test and marker; not two executions.
# F16 marker follows six discriminant prediction/geometry assertions in its method.
DEPTH_BROWSER_SPECS = {
    "F06": ("test_m1_browser.BrowserM1.test_depth_factor_and_synthetic_construction", "MM110_M1_DEPTH 3 trinomials 6 valid pair orders 12 exact synthetic cells 0 formative credits"),
    "F07": ("test_m1_browser.BrowserM1.test_depth_factor_and_synthetic_construction", "MM110_M1_DEPTH 3 trinomials 6 valid pair orders 12 exact synthetic cells 0 formative credits"),
    "F10": ("test_m2_f10_f11_browser.BrowserF10F11.test_bridges", "MM110_F10_DEPTH 3 minimal denominator constructions 6 negative cases"),
    "F12": ("test_m2_f12_f13_browser.BrowserF12F13.test_radical_bridges", "MM110_F12_DEPTH 7 exponent cases 14 negative checks"),
    "F16": ("test_m3_f15_f16_browser.QuadraticBrowser.test_quadratic_bridges", "F16_AXE 24 [] []"),
    "F17": ("test_m3_f17_f18_browser.RationalHigherBrowser.test_domain_and_substitution_bridges", "MM110_F17_DEPTH 4 exact domain/LCD/polynomial/candidate/filter constructions; 20 negative checks"),
    "F18": ("test_m3_f17_f18_browser.RationalHigherBrowser.test_domain_and_substitution_bridges", "MM110_F18_DEPTH 4 complete bicuadratic sets 8 negative checks"),
    "F19": ("test_m3_f19_f20_browser.RadicalAbsoluteBrowser.test_radical_and_distance_bridges", "MM110_F19_DEPTH 4 equations 7 exact candidate checks 7 incorrect predictions"),
    "F21": ("test_m3_f21_browser.ModelBrowser.test_model_bridge", "MM110_F21_CONTEXT_DEPTH 4 cases, exact quantities, unit checks and physical admissibility"),
    "F25": ("test_m4_f25_browser.SignBrowser.test_sign_table_and_resume", "MM110_F25_DEPTH 3 exact sign sets 6 negative checks"),
    "F26": ("test_m4_f26_browser.RationalSignBrowser.test_pole_hole_and_resume", "MM110_F26_DEPTH 3 exact sign sets 6 negative checks"),
    "F28": ("test_m4_f28_browser.ContextBrowser.test_contextual_tutor", "MM110_F28_FEASIBLE_DEPTH 4 models, 24 negative checks, no credit"),
    "F31": ("test_m5_organizers_browser.M5Organizers.test_seven_organizers_and_tutor", "MM110_F31_DEPTH 3 reconstructed endpoints 3 negative cases"),
    "F34": ("test_m5_organizers_browser.M5Organizers.test_seven_organizers_and_tutor", "MM110_F34_BISECTOR_DEPTH 4 segment cases, exact construction and equidistance"),
    "F35": ("test_m5_organizers_browser.M5Organizers.test_seven_organizers_and_tutor", "MM110_F35_DEPTH 4 exact models and queries 12 negative checks"),
    "F38": ("test_m6_organizers_browser.M6Browser.test_eight_organizers_and_tutor", "MM110_F38_DEPTH 4 domains 4 negative cases"),
    "F40": ("test_m6_organizers_browser.M6Browser.test_eight_organizers_and_tutor", "MM110_F40_DEPTH 4 extrema and rate cases 8 negative checks"),
    "F43": ("test_m6_organizers_browser.M6Browser.test_eight_organizers_and_tutor", "MM110_F43_CONTEXT_DEPTH 4 original models, 24 negative checks, no credit"),
    "F44": ("test_m7_organizers_browser.M7Browser.test_eight_organizers_and_tutor", "MM110_M7_DEPTH_EXTENSION 44 2 paired decisions and independent negative checks"),
    "F45": ("test_m7_organizers_browser.M7Browser.test_eight_organizers_and_tutor", "MM110_M7_DEPTH_EXTENSION 45 2 paired decisions and independent negative checks"),
    "F46": ("test_m7_organizers_browser.M7Browser.test_eight_organizers_and_tutor", "MM110_F46_COMPLETE_SEARCH 4 constructed candidate sets, 12 negative checks, no credit"),
    "F47": ("test_m7_organizers_browser.M7Browser.test_eight_organizers_and_tutor", "MM110_M7_DEPTH_EXTENSION 47 2 paired decisions and independent negative checks"),
    "F48": ("test_m7_organizers_browser.M7Browser.test_eight_organizers_and_tutor", "MM110_M7_DEPTH 48 3 cases; wrong type and wrong proof rejected"),
    "F49": ("test_m7_organizers_browser.M7Browser.test_eight_organizers_and_tutor", "MM110_M7_DEPTH 49 4 cases; wrong type and wrong proof rejected"),
    "F50": ("test_m7_organizers_browser.M7Browser.test_eight_organizers_and_tutor", "MM110_M7_DEPTH_EXTENSION 50 2 paired decisions and independent negative checks"),
    "F51": ("test_m7_organizers_browser.M7Browser.test_eight_organizers_and_tutor", "MM110_M7_DEPTH_EXTENSION 51 2 paired decisions and independent negative checks"),
    "F54": ("test_m8_organizers_browser.M8Browser.test_eight_organizers_and_tutor", "MM110_M8_DEPTH 54 2 paired decisions; negative checks"),
    "F55": ("test_m8_organizers_browser.M8Browser.test_eight_organizers_and_tutor", "MM110_M8_DEPTH 55 2 paired decisions; negative checks"),
    "F58": ("test_m8_organizers_browser.M8Browser.test_eight_organizers_and_tutor", "MM110_F58_DEPTH 4 exact inverse-domain cases; 20 negative checks; no credit"),
    "F64": ("test_m9_organizers_browser.M9Browser.test_eight_organizers_and_tutor", "MM110_M9_DEPTH 64 2 paired decisions; negative checks"),
    "F66": ("test_m9_organizers_browser.M9Browser.test_eight_organizers_and_tutor", "MM110_M9_DEPTH 66 2 paired decisions; negative checks"),
}
CI_DEPTH_STATES = {"NEW_INTERACTION_PENDING_CI","PRIOR_INTERACTION_CI_VERIFIED","FORMATIVE_INTERACTION_CI_VERIFIED"}
STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\S+Z\s+")
TEST_END = re.compile(r"^test\w+ \(test[^\n]+\) \.\.\. ok$")

def project_depth_receipts(depths, receipt, checkout, log):
    """Advisory observation of the pinned revision, never rewrite historical labels.

    The caller must authenticate receipt and log against the same provider job.
    An exact family marker AND exact method OK are required; a green suite alone
    is not evidence of a specific subcase. Unknown claims remain open.
    """
    from mm110_acceptance_receipts import validate_receipt
    complete=validate_receipt(receipt,checkout)
    require(receipt["suite"]=="browser","depth needs browser receipt")
    require(isinstance(log,str),"missing browser log")
    lines=[STAMP.sub("",line).strip() for line in log.splitlines()]
    families=indexed([f for batch in depths for f in batch["families"]],"family")
    require(set(families)=={f"F{i:02d}" for i in range(1,68)},"incomplete depth inventory")
    rows=[]
    for family,d in sorted(families.items()):
        state=d["status"]
        require(state in DEPTH_STATES,"unknown depth state")
        claim=state in CI_DEPTH_STATES
        spec=DEPTH_BROWSER_SPECS.get(family) if claim else None
        row={"family":family,"historical_state":state,"observation":"NOT_CLAIMED",
             "test_id":None,"marker":None,"gate_authority":"NONE"}
        if claim:
            row["observation"]="OPEN_UNMAPPED"
            if spec:
                ident,marker=spec
                row.update(test_id=ident,marker=marker,observation="OPEN")
                ends=[i for i,line in enumerate(lines) if line==ident.rsplit(".",1)[1]+" ("+ident+") ... ok"]
                hits=[i for i,line in enumerate(lines) if line==marker]
                bound=(len(ends)==len(hits)==1 and hits[0]<ends[0]
                       and not any(TEST_END.fullmatch(line) for line in lines[hits[0]+1:ends[0]]))
                if (complete and ident in receipt["planned_tests"]
                    and receipt["tests"].get(ident)=="OK" and bound):
                    row["observation"]="EXACT_MARKER_AND_TEST_OBSERVED"
        rows.append(row)
    counts=Counter(r["observation"] for r in rows)
    return {"authority":"DIAGNOSTIC_ONLY_NO_PASS","checkout":checkout,"families":rows,
            "claims_total":sum(f["status"] in CI_DEPTH_STATES for f in families.values()),
            "historical_pending":sum(f["status"]=="NEW_INTERACTION_PENDING_CI" for f in families.values()),
            "historical_pending_observed":sum(r["historical_state"]=="NEW_INTERACTION_PENDING_CI" and r["observation"]=="EXACT_MARKER_AND_TEST_OBSERVED" for r in rows),
            "observations":dict(counts),"accepted_curricular_units":None,
            "limitations":"Exact formative assertions only, not autonomous transfer, source adoption, academic, empirical or manual acceptance."}

def inputs():
    def read(name):
        return json.loads((ROOT/"docs/mm110"/("MM110_"+name+".json")).read_text(encoding="utf8"))
    return [read(n) for n in ("MANIFEST","DESIGN_TRACE","P11_SCOPE_RECONCILIATION","LAB_APPLICABILITY")]+[[read("P11_DEPTH_"+n) for n in DEPTH_NAMES]]

if __name__=="__main__":
    print(json.dumps(closure_inventory(*inputs()),ensure_ascii=False,indent=2))
