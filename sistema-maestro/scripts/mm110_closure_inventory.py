"""Read-only closure inventory for the current MM110 design, not a gate ledger.
Preserve historical depth labels; neither a declared CI label nor a successful
contract suite proves academic, empirical, manual or source acceptance.
"""
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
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

def platform_scope_decision(candidate_ids):
    """Project the recorded owner adoption of P19 without rewriting P11 evidence.

    Official scope stays unknown; this grants no acceptance, gate or deployment.
    """
    from mm110_expansion_foundations import design, REVISION
    design()  # fails closed on approval or design drift
    approval=json.loads((ROOT/"docs/mm110/MM110_P193_APPROVAL.json").read_text(encoding="utf8"))
    require(approval["design_revision_id"]==REVISION and approval["authority"]=="DIRECT_USER_APPROVAL"
            and approval["scope"]=="SEVEN_EXPANSIONS_PLATFORM_ONLY"
            and approval["official_syllabus"] is False and approval["deployment_authorized"] is False,
            "platform scope approval mismatch")
    require(len(candidate_ids)==7,"platform scope approval covers exactly seven expansions")
    return {"status":"ADOPTED_PLATFORM_ONLY_NOT_OFFICIAL","design_revision_id":REVISION,
            "date":approval["date_local"],"candidate_ids":sorted(candidate_ids),
            "official_scope":"UNKNOWN","gate_authority":"NONE"}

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
    # Substantive integrity: prerequisites and module dependencies must name
    # real objects, stay acyclic and preserve the approved design identity.
    for oid,obj in objectives.items():
        pids=obj.get("prerequisite_ids",[])
        require(isinstance(pids,list) and len(pids)==len(set(pids))
                and set(pids)<=expected and oid not in pids,"invalid prerequisite reference")
    modules=indexed(manifest["modules"],"module_id")
    graph={mid:set(m.get("depends_on",[])) for mid,m in modules.items()}
    require(all(isinstance(m.get("depends_on",[]),list)
                and len(m.get("depends_on",[]))==len(set(m.get("depends_on",[])))
                and m.get("depends_on",[])==list(m.get("depends_on",[]))
                for m in modules.values())
            and all(d in modules and d!=mid for mid,ds in graph.items() for d in ds),
            "invalid module dependency")
    visiting=set();visited=set()
    def visit(mid):
        require(mid not in visiting,"cyclic module dependency")
        if mid in visited:return
        visiting.add(mid)
        for d in graph[mid]:visit(d)
        visiting.remove(mid);visited.add(mid)
    for mid in graph:visit(mid)
    for mod_row in trace["modules"]:
        require(re.fullmatch(r"[0-9a-f]{64}",mod_row.get("approved_sha256",""))
                and re.fullmatch(r"[0-9a-f]{40}",mod_row.get("design_blob",""))
                and bool(mod_row.get("design_path")) and bool(mod_row.get("approval_receipt")),
                "stale or incomplete design approval identity")
    questions=indexed(scope["scope_questions"],"id")
    require(set(questions)=={"C5-COMPLEX","C5-SYSTEMS","C5-CURRENT"},"scope question inventory changed")
    for q in questions.values():
        require(q["status"]=="REVIEW_REQUIRED" and q["official_scope"]=="UNKNOWN" and set(q["related_objectives"])<=expected,"scope authority mismatch")
    candidates=indexed(scope["scope_candidates"],"id")
    books=indexed(scope["books"],"id")
    seen=set()
    for candidate in candidates.values():
        require(candidate["status"]=="REVIEW_REQUIRED" and candidate["official_scope"]=="UNKNOWN"
                and candidate["gate_authority"]=="NONE" and candidate["runtime_change"]=="NOT_AUTHORIZED",
                "scope candidate authority mismatch")
        require(candidate["classification"] in {"ENRIQUECIMIENTO","NUEVO_ALCANCE"},"invalid scope candidate classification")
        require(candidate["question"] in questions and bool(candidate["boundary"]) and set(candidate["boundary"])<=expected,"invalid scope candidate boundary")
        require(set(candidate["dependency_ids"])<=seen,"scope candidate dependency missing or cyclic")
        require(bool(candidate["anchors"]) and all(a["book_id"] in books and a["section"] and a["printed"] and a["pdf"] for a in candidate["anchors"]),"scope candidate anchor missing")
        require(bool(candidate["finding"].strip()) and bool(candidate["design_candidate"].strip()),"scope candidate rationale missing")
        seen.add(candidate["id"])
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
            "scope_questions_open":sorted(questions),"scope_candidates":list(candidates.values()),
            "platform_scope_decision":platform_scope_decision(list(candidates)),"accepted_curricular_units":None,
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
# Supplementary P16 assertions are separate from the initial bibliographic
# inventory. A historical marker is not a receipt for a later extension.
# Two new families (F65, F67) have no historical CI-depth claim.
DEPTH_EXTENSION_SPECS = {
    "M5-F32": ("F32", "test_m5_organizers_browser.M5Organizers.test_f32_contextual_transfer_mobile", "MM110_F32_DEPTH signed rise over reversed time interval"),
    "M6-F41": ("F41", "test_m6_organizers_browser.M6Browser.test_contextual_transfer_block_mobile", "MM110_F41_DEPTH symmetric disconnected domain and parity"),
    "M6-F42": ("F42", "test_m6_organizers_browser.M6Browser.test_contextual_transfer_block_mobile", "MM110_F42_DEPTH reflected segment with open endpoint and isolated point"),
    "M9-F61": ("F61", "test_m9_organizers_browser.M9Browser.test_p1412_contextual_transfer_mobile", "MM110_F61_DEPTH positive scale with decreasing base and excluded limit"),
    "M9-F63": ("F63", "test_m9_organizers_browser.M9Browser.test_p1412_contextual_transfer_mobile", "MM110_F63_DEPTH left domain and reflected logarithm"),
    # Specific recovery cases only. A generic transfer log is insufficient.
    "M5-F29": ("F29", "test_m5_organizers_browser.M5Organizers.test_m5_contextual_transfer_block_mobile", "MM110_F29_DEPTH location on vertical axis after invalid input and wrong membership"),
    "M5-F33": ("F33", "test_m5_organizers_browser.M5Organizers.test_m5_contextual_transfer_block_mobile", "MM110_F33_DEPTH horizontal line without x intercept after incorrect cuts"),
    "M6-F36": ("F36", "test_m6_organizers_browser.M6Browser.test_contextual_transfer_block_mobile", "MM110_F36_DEPTH coverage gap after shared endpoint and malformed decisions"),
    "M6-F37": ("F37", "test_m6_organizers_browser.M6Browser.test_contextual_transfer_block_mobile", "MM110_F37_DEPTH shifted rational input after incorrect preimage"),
    "M6-F39": ("F39", "test_m6_organizers_browser.M6Browser.test_contextual_transfer_block_mobile", "MM110_F39_DEPTH zero interval plus two isolated zeros after incomplete set"),
    "M8-F52": ("F52", "test_m8_organizers_browser.M8Browser.test_f52_f53_composition_recovery_mobile", "MM110_F52_DEPTH missing inner input versus defined reverse composition"),
    "M8-F53": ("F53", "test_m8_organizers_browser.M8Browser.test_f52_f53_composition_recovery_mobile", "MM110_F53_DEPTH nontrivial decomposition on disconnected input domain"),
    "M8-F56": ("F56", "test_m8_organizers_browser.M8Browser.test_f56_inverse_relation_mobile", "MM110_F56_DEPTH overlapping images with distinct preimages and complete inverse relation"),
    "M8-F57": ("F57", "test_m8_organizers_browser.M8Browser.test_f57_mobius_disconnected_domain_mobile", "MM110_F57_DEPTH Mobius inverse with two disjoint image intervals"),
    "M8-F59": ("F59", "test_m8_organizers_browser.M8Browser.test_f59_physical_filter_transfer_mobile", "MM110_F59_DEPTH unique admissible time after discarding excluded endpoint"),
    "M9-F60": ("F60", "test_m9_organizers_browser.M9Browser.test_f65_f67_numeric_transfer_mobile", "MM110_F60_DEPTH negative rational exponent and exact positive scale"),
    "M9-F62": ("F62", "test_m9_organizers_browser.M9Browser.test_f62_f64_log_diversity_mobile", "MM110_F62_DEPTH equivalent ratios of logarithms for a decreasing base"),
    "M1-F02": ("F02", "test_m1_browser.BrowserM1.test_reserved_f02", "MM110_F02_DEPTH reduced degree, linear coefficient and constant difference; unaided retry after reload"),
    "P15.6-F01": ("F01", "test_f01_browser.BrowserF01.test_inverse_and_signed_transfer_without_review", "MM110_P156_F01_BROWSER inverse form rejected, signed net verified, review withdrawn"),
    "P20.19-F27": ("F27", "test_mm110_course_browser.CourseBrowser.test_guided_bridge_build_and_withdraw_mobile", "MM110_P2019_F27_BROWSER negative coefficient, branch intersection and union, independent withdrawal"),
    "P20.18-F23": ("F23", "test_mm110_course_browser.CourseBrowser.test_guided_bridge_build_and_withdraw_mobile", "MM110_P2018_F23_BROWSER affine two-sided order, strictness, independent withdrawal"),
    "P20.17-F22": ("F22", "test_mm110_course_browser.CourseBrowser.test_guided_bridge_build_and_withdraw_mobile", "MM110_P2017_F22_BROWSER multi-component sets, shared endpoint, independent withdrawal"),
    "P20.16-F20": ("F20", "test_mm110_course_browser.CourseBrowser.test_guided_bridge_build_and_withdraw_mobile", "MM110_P2016_F20_BROWSER isolate negative exterior, distance cases, independent withdrawal"),
    "P20.15-F15": ("F15", "test_mm110_course_browser.CourseBrowser.test_guided_bridge_build_and_withdraw_mobile", "MM110_P2015_F15_BROWSER zero factor retained, square root branches, independent withdrawal"),
    "P20.13-F14": ("F14", "test_mm110_course_browser.CourseBrowser.test_guided_bridge_build_and_withdraw_mobile", "MM110_P2013_F14_BROWSER constant denominator clearing, three solution classes, independent withdrawal"),
    "P20.12-F13": ("F13", "test_mm110_course_browser.CourseBrowser.test_guided_bridge_build_and_withdraw_mobile", "MM110_P2012_F13_BROWSER simplify like radicals, negative conjugate product, independent withdrawal"),
    "P20.11-F11": ("F11", "test_mm110_course_browser.CourseBrowser.test_guided_bridge_build_and_withdraw_mobile", "MM110_P2011_F11_BROWSER common denominator construction, external zero, independent withdrawal"),
    "P20.9-F08": ("F08", "test_mm110_course_browser.CourseBrowser.test_guided_bridge_build_and_withdraw_mobile", "MM110_P209_F08_BROWSER original exclusions, canceled zero, retained denominator, independent withdrawal"),
    "P20.8-F05": ("F05", "test_mm110_course_browser.CourseBrowser.test_guided_bridge_build_and_withdraw_mobile", "MM110_P208_F05_BROWSER inverse square recognition, false identity residual, independent withdrawal"),
    "P20.7-F04": ("F04", "test_mm110_course_browser.CourseBrowser.test_guided_bridge_build_and_withdraw_mobile", "MM110_P207_F04_BROWSER nine partial products, cubic cancellation, independent withdrawal"),
    "P20.6-F03": ("F03", "test_mm110_course_browser.CourseBrowser.test_guided_bridge_build_and_withdraw_mobile", "MM110_P206_F03_BROWSER inverse polynomial models, coefficient correction, independent withdrawal"),
    "P20.4-F24": ("F24", "test_mm110_course_browser.CourseBrowser.test_guided_bridge_build_and_withdraw_mobile", "MM110_P204_F24_BROWSER negative double inequality, AND/OR correction, exact withdrawal"),
    "P20.1-F09": ("F09", "test_mm110_course_browser.CourseBrowser.test_guided_bridge_build_and_withdraw_mobile", "MM110_P20_F09_BROWSER expanded division, corrected missing exclusions and unaided withdrawal"),
    "P20.2-F30": ("F30", "test_mm110_course_browser.CourseBrowser.test_guided_bridge_build_and_withdraw_mobile", "MM110_P202_F30_BROWSER learner-owned Cartesian construction, correction, withdrawal"),
    "P16.1-F28": ("F28", "test_m4_f28_browser.ContextBrowser.test_contextual_tutor", "MM110_F28_INTEGER_UNION 1 model, 10 negative checks, no credit"),
    "P16.3-F43": ("F43", "test_m6_organizers_browser.M6Browser.test_eight_organizers_and_tutor", "MM110_F43_THREE_RULES 1 isolated-point model, 10 negative checks, no credit"),
    "P16.4-F46": ("F46", "test_m7_organizers_browser.M7Browser.test_eight_organizers_and_tutor", "MM110_F46_MIXED_ROOTS 1 exact factorization, 7 negative checks, no credit"),
    "P16.5-F49": ("F49", "test_m7_organizers_browser.M7Browser.test_eight_organizers_and_tutor", "MM110_F49_TWO_POLES 1 exact division, 7 negative checks, no credit"),
    "P16.6-F54": ("F54", "test_m8_organizers_browser.M8Browser.test_eight_organizers_and_tutor", "MM110_F54_EMPTY_RECIPROCAL 1 exact preimage intersection, 7 negative checks, no credit"),
    "P16.7-F58": ("F58", "test_m8_organizers_browser.M8Browser.test_eight_organizers_and_tutor", "MM110_F58_MOBIUS_EXCLUSIONS 1 inverse pair, 10 negative checks, no credit"),
    "P16.8-F66": ("F66", "test_m9_organizers_browser.M9Browser.test_eight_organizers_and_tutor", "MM110_F66_EXTRANEOUS_CANDIDATE 1 exact filtered equation, 8 negative checks, no credit"),
    "P16.9-F65": ("F65", "test_m9_organizers_browser.M9Browser.test_eight_organizers_and_tutor", "MM110_F65_COMMON_BASE_DEGENERACY 3 exact cases, 9 negative checks, no credit"),
    "P16.10-F67": ("F67", "test_m9_organizers_browser.M9Browser.test_eight_organizers_and_tutor", "MM110_F67_RECOVERY_PREIMAGE 5 exact cases, 15 negative checks, no credit"),
}
CI_DEPTH_STATES = {"NEW_INTERACTION_PENDING_CI","PRIOR_INTERACTION_CI_VERIFIED","FORMATIVE_INTERACTION_CI_VERIFIED"}
STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\S+Z\s+")
TEST_START = re.compile(r"^(?P<method>test\w+) \((?P<ident>test[^)]+)\) \.\.\.(?P<output>.*)$")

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
    def observed(ident,marker):
        if sum(line==marker for line in lines)!=1:
            return False
        starts=[]
        for i,line in enumerate(lines):
            match=TEST_START.match(line)
            if match:
                starts.append((i,match.group("ident"),line))
        matching=[(i,line) for i,test_id,line in starts if test_id==ident]
        if len(matching)!=1:
            return False
        start,header=matching[0]
        next_start=next((i for i,_,_ in starts if i>start),len(lines))
        block=lines[start:next_start]
        marker_after_header=[i for i,line in enumerate(block,start) if line==marker]
        before_window=lines[max(0,start-20):start]
        marker_before_header_positions=[i for i,line in enumerate(before_window,max(0,start-20)) if line==marker]
        marker_before_header=len(marker_before_header_positions)==1
        marker_hits=marker_after_header+[marker_before_header_positions[0]] if marker_before_header else marker_after_header
        if len(marker_hits)!=1:
            return False
        marker_index=marker_hits[0]
        if marker_before_header:
            if any(TEST_START.match(line) for line in lines[marker_index+1:start]):
                return False
        window=before_window+block
        if sum(line==marker for line in window)!=1:
            return False
        if marker_before_header:
            successful=header.endswith(" ... ok")
        else:
            successful=(not header.endswith(" ... ok") and any(
                i>marker_index and line=="ok" for i,line in enumerate(block,start)))
        bound=(marker_before_header or start<=marker_index<next_start) and successful
        return bool(complete and ident in receipt["planned_tests"]
                    and receipt["tests"].get(ident)=="OK" and bound)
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
                if observed(ident,marker):
                    row["observation"]="EXACT_MARKER_AND_TEST_OBSERVED"
        rows.append(row)
    # Do not infer extension evidence from a historical family claim, a
    # successful method alone, or a different extension sharing that method.
    extensions=[]
    by_family={r["family"]:r for r in rows}
    for extension_id,(family,ident,marker) in DEPTH_EXTENSION_SPECS.items():
        require(family in families,"extension outside family inventory")
        extension={"extension_id":extension_id,"family":family,"test_id":ident,
                   "marker":marker,"observation":"EXACT_MARKER_AND_TEST_OBSERVED" if observed(ident,marker) else "OPEN",
                   "gate_authority":"NONE"}
        extensions.append(extension)
        by_family[family].setdefault("extension_observations",[]).append({
            "extension_id":extension_id,"observation":extension["observation"]})
    counts=Counter(r["observation"] for r in rows)
    extension_counts=Counter(e["observation"] for e in extensions)
    observed_families={r["family"] for r in rows if r["observation"]=="EXACT_MARKER_AND_TEST_OBSERVED"}
    observed_families.update(e["family"] for e in extensions if e["observation"]=="EXACT_MARKER_AND_TEST_OBSERVED")
    return {"authority":"DIAGNOSTIC_ONLY_NO_PASS","checkout":checkout,"families":rows,
            "claims_total":sum(f["status"] in CI_DEPTH_STATES for f in families.values()),
            "historical_pending":sum(f["status"]=="NEW_INTERACTION_PENDING_CI" for f in families.values()),
            "historical_pending_observed":sum(r["historical_state"]=="NEW_INTERACTION_PENDING_CI" and r["observation"]=="EXACT_MARKER_AND_TEST_OBSERVED" for r in rows),
            "observations":dict(counts),"extensions":extensions,
            "extension_claims_total":len(extensions),"extension_observations":dict(extension_counts),
            "families_with_exact_depth_observation":len(observed_families),
            "families_without_exact_depth_observation":sorted(set(families)-observed_families),
            "accepted_curricular_units":None,
            "limitations":"Exact formative assertions only, not autonomous transfer, source adoption, academic, empirical or manual acceptance."}

def impact_selection(manifest,trace,changes):
    """STEM-10 read-only impact selection from native design/manifest data.

    A material change propagates through source references and module
    prerequisites. An inert editorial edit selects nothing. Unknown or
    ambiguous material scope falls back to the complete module set.
    """
    require(isinstance(changes,list) and changes,"missing change inventory")
    objectives=indexed(manifest["objectives"],"objective_id")
    modules=indexed(manifest["modules"],"module_id")
    sources=indexed(manifest["sources"],"source_id")
    owner={}
    for mid,m in modules.items():
        for oid in m["objective_ids"]:
            require(oid in objectives and oid not in owner,"invalid module objective ownership")
            owner[oid]=mid
    require(set(owner)==set(objectives),"missing module objective ownership")
    source_modules={sid:set() for sid in sources}
    for oid,obj in objectives.items():
        for ref in obj.get("source_refs",[]):
            sid=ref.get("source_id")
            require(sid in sources,"unknown source reference")
            source_modules[sid].add(owner[oid])
    trace_modules=indexed(trace["modules"],"module_id")
    direct={}
    for mid,row in trace_modules.items():
        require(mid in modules,"unknown trace module")
        for path in (row.get("design_path"),row.get("approval_receipt")):
            require(isinstance(path,str) and path.strip(),"missing design identity path")
            direct.setdefault(path,set()).add(mid)
    all_modules=set(modules)
    affected=set();broad=False;rows=[]
    for change in changes:
        require(isinstance(change,dict),"invalid change descriptor")
        target=change.get("target");material=change.get("material")
        require(isinstance(target,str) and target.strip() and type(material) is bool,
                "invalid change target or material flag")
        if not material:
            rows.append({"target":target,"material":False,"affected":[],"reason":"INERT_EDITORIAL"})
            continue
        hit=set()
        if target.startswith("source:"):
            sid=target.removeprefix("source:")
            require(sid in sources,"unknown source change target")
            hit=set(source_modules[sid])
        elif target.startswith("design:"):
            mid=target.removeprefix("design:")
            require(mid in modules,"unknown design change target")
            row=trace_modules.get(mid)
            require(row is not None,"missing trace module for design change")
            hit={mid}
        elif target in direct:
            hit=set(direct[target])
        elif target in ("shared:scope","shared:trace","shared:manifest","shared:labs"):
            hit=set(all_modules)
            broad=True
        else:
            hit=set(all_modules)
            broad=True
            rows.append({"target":target,"material":True,"affected":sorted(hit),"reason":"UNKNOWN_SCOPE_FALLBACK_BROAD"})
            affected.update(hit)
            continue
        # Propagate to consumers whose module prerequisites depend on a hit.
        changed=True
        while changed:
            changed=False
            for mid,m in modules.items():
                if mid not in hit and set(m.get("depends_on",[]))&hit:
                    hit.add(mid);changed=True
        affected.update(hit)
        rows.append({"target":target,"material":True,"affected":sorted(hit),"reason":"DEPENDENCY_MATCH"})
    return {"authority":"OBSERVATION_ONLY_NO_GATE_PROMOTION","scope":"CURRENT_DESIGN_IMPACT_SELECTION",
            "changes":rows,"affected_modules":sorted(affected),"broad_coverage":broad,
            "all_modules":sorted(all_modules),"coverage_complete":broad or affected==all_modules,
            "limits":"Selection uses declared native sources, design paths and prerequisites. Does not authorize skipping gates or certify content."}

def execution_selection(manifest,trace,changes):
    """STEM-04 proportional execution selection from native impact scope.

    Bounded changes select only required tests of affected modules (plus their
    declared shared prerequisites). Unknown material impact selects the full
    required suite and Chromium. Inert edits select nothing.
    """
    from mm110_acceptance_receipts import required_modules
    impact=impact_selection(manifest,trace,changes)
    modules=indexed(manifest["modules"],"module_id")
    selected=impact["all_modules"] if impact["broad_coverage"] else impact["affected_modules"]
    suites={"contracts":set(),"browser":set()}
    for mid in selected:
        require(mid in modules,"unknown selected module")
        for name in required_modules(modules[mid]):
            suite="browser" if name.endswith("_browser") else "contracts"
            suites[suite].add(name)
    result={k:sorted(v) for k,v in suites.items()}
    return {"authority":"DIAGNOSTIC_ONLY_NO_GATE_PROMOTION",
            "scope":"PROPORTIONAL_EXECUTION_SELECTION",
            "affected_modules":selected,"suites":result,
            "requires_browser":bool(result["browser"]),
            "broad_coverage":impact["broad_coverage"],
            "all_changes_inert":not impact["broad_coverage"] and not impact["affected_modules"],
            "impact":impact,
            "limits":"Selection is advisory and never skips required gates. Unknown impact expands to every required module test; browser is selected when any required browser test is selected."}

def inputs():
    def read(name):
        return json.loads((ROOT/"docs/mm110"/("MM110_"+name+".json")).read_text(encoding="utf8"))
    return [read(n) for n in ("MANIFEST","DESIGN_TRACE","P11_SCOPE_RECONCILIATION","LAB_APPLICABILITY")]+[[read("P11_DEPTH_"+n) for n in DEPTH_NAMES]]


def review_packet(manifest,trace,scope,lab,depths,probes,support,guides):
    """Derive a reviewer navigation packet, not a signature or acceptance ledger.

    Source paths and IDs only; no student responses, solutions or assessment keys.
    The caller must pin the inputs to a checkout. Human decisions stay in their
    existing authorized gate records.
    """
    closure=closure_inventory(manifest,trace,scope,lab,depths)
    objectives=indexed(manifest["objectives"],"objective_id")
    activities=indexed(manifest["activities"],"activity_id")
    routes=indexed(manifest["routes"],"route_id")
    source=indexed(manifest["sources"],"source_id")
    design=indexed(trace["modules"],"module_id")
    tr=indexed(trace["families"],"objective_id")
    lbs=indexed(lab["families"],"objective_id")
    diagnostics=indexed(probes["groups"],"objective")
    supports=indexed(support["targets"],"design_objective")
    bases=indexed(guides["groups"],"objective")
    scenarios=indexed(guides["groups"]+guides["supplements"],"family")
    expected=set(objectives)
    require(set(diagnostics)==set(supports)==set(bases)==expected,"review packet family inventory mismatch")
    require(set(design)=={r["module_id"] for r in closure["families"]},"review packet design inventory mismatch")
    seen_variants=set()
    seen_probes=set()
    seen_scenarios=set()
    rows=[]
    for row in closure["families"]:
        oid,family,mod=row["objective_id"],row["family"],row["module_id"]
        o,trc,l=objectives[oid],tr[oid],lbs[oid]
        require(trc["activity_id"] in activities and trc["route_id"] in routes,"missing review activity or route")
        a,route=activities[trc["activity_id"]],routes[trc["route_id"]]
        require(a["objective_ids"]==[oid] and route["objective_id"]==oid,"review activity/route owner mismatch")
        require(a["oracle_id"]==trc["oracle_id"]==l["course_oracle_id"],"review oracle mismatch")
        require(o["source_refs"]==trc["source_refs"]==a["source_refs"],"review source reference mismatch")
        refs=[]
        for ref in o["source_refs"]:
            require(ref["source_id"] in source,"unknown review source")
            src=source[ref["source_id"]]
            require(set(ref["pages"])<=set(src["inspected_pages"]),"uninspected review source page")
            refs.append({"source_id":ref["source_id"],"pages":ref["pages"],
                         "sha256":src["sha256"],"license_status":src["license_status"],
                         "recorded_verification":src["verification"]})
        require(bool(refs),"missing review source references")
        d,sp,base=diagnostics[oid],supports[oid],bases[oid]
        require(d["id"]==family and sp["target"]==family and sp["module_id"]==mod and base["family"]==family,
                "review diagnostic/support/guide owner mismatch")
        require(bool(route.get("diagnostic_oracle_id")),"missing review diagnostic oracle")
        components=[]
        for comp in d["components"]:
            ids=[i["id"] for i in comp["items"]]
            require(bool(ids) and len(ids)==len(set(ids)) and not seen_probes.intersection(ids),"duplicate or empty review probes")
            seen_probes.update(ids)
            components.append({"component_id":comp["id"],"probe_ids":ids})
        require(bool(components) and len({c["component_id"] for c in components})==len(components),"invalid review components")
        variants={}
        for v in a["variants"]:
            item=v["item_id"]
            require(item not in seen_variants,"duplicate review variant")
            seen_variants.add(item)
            variants.setdefault(v["role"],[]).append(item)
        require(bool(variants.get("TRANSFER")) and bool(variants.get("EXAM")),"review assessment role missing")
        ids=l["scenario_ids"]
        require(len(ids)==len(set(ids)) and not seen_scenarios.intersection(ids),"duplicate review scenario")
        require(set(ids)=={sid for sid,g in scenarios.items() if g["objective"]==oid},"review scenario ownership mismatch")
        seen_scenarios.update(ids)
        ds=design[mod]
        require(re.fullmatch(r"[0-9a-f]{64}",ds["approved_sha256"]) and re.fullmatch(r"[0-9a-f]{40}",ds["design_blob"]),
                "invalid design reference identity")
        rows.append({"objective_id":oid,"family":family,"module_id":mod,
                     "objective":o["description"],"design_reference":{k:ds[k] for k in ("design_path","approval_receipt","approved_sha256","design_blob")},
                     "source_refs":refs,"depth_record":row["depth_record"],"book_anchors":row["book_anchors"],
                     "scope_questions":row["scope_questions"],"route_id":route["route_id"],"route_path":l["route"],
                     "oracle_id":a["oracle_id"],"diagnostic_oracle_id":route["diagnostic_oracle_id"],
                     "diagnostic_components":components,
                     "support_links":[{k:x[k] for k in ("source","skill","label")} for x in sp["supports"]],
                     "scenario_ids":ids,"accessible_alternative":l["alternative"],
                     "registered_items_by_role":variants,
                     "required_review":{"source":"REVIEW_REQUIRED","academic":"REVIEW_REQUIRED",
                         "manual_accessibility":"REVIEW_REQUIRED","empirical":"REVIEW_REQUIRED","lab":"REVIEW_REQUIRED"},
                     "acceptance":"UNKNOWN","gate_authority":"NONE"})
    require(seen_scenarios==set(scenarios),"unmapped review scenario")
    require(len(seen_variants)==sum(len(a["variants"]) for a in activities.values()),"unmapped review variant")
    return {"authority":"REVIEW_NAVIGATION_ONLY_NO_PASS","scope":closure["scope"],
            "families":rows,"registered_families":len(rows),"registered_variants":len(seen_variants),
            "diagnostic_items":len(seen_probes),"diagnostic_components":sum(len(r["diagnostic_components"]) for r in rows),
            "support_links":sum(len(r["support_links"]) for r in rows),"scenarios":len(seen_scenarios),
            "accepted_curricular_units":None,"approved_competency_denominator":None,"portfolio_denominator":None,
            "limitations":"Registered item IDs include historical entries. Recorded source/design references are not freshly authenticated signatures or license clearance. No learner data, answer keys, gate authority or academic acceptance."}

def review_inputs():
    def read(name):
        return json.loads((ROOT/"docs/mm110"/("MM110_"+name+".json")).read_text(encoding="utf8"))
    return inputs()+[read(n) for n in ("DIRECT_PROBES","PREREQUISITE_SUPPORT","GUIDED_BRIDGES")]

def active_review_packet(manifest,trace,scope,lab,depths,probes,support,guides,runtime,m0_transfer,m1_reserved):
    """Join reviewer navigation to actual runtime availability and transfer channels.

    The two diversity counters are triage proxies, not a cognitive rubric or
    a rule requiring multiple representations for every mathematical objective.
    No answer, learner data, or gate decision is emitted.
    """
    from mm110_transfer_inventory import transfer_inventory
    packet=review_packet(manifest,trace,scope,lab,depths,probes,support,guides)
    runtime=list(runtime)
    transfer=transfer_inventory(manifest,runtime,m0_transfer,m1_reserved)
    state={}
    for module,items in runtime:
        for i in items:
            require(i["id"] not in state,"duplicate runtime item")
            state[i["id"]]=not i.get("retired_from_new_attempts",False)
    census=indexed(transfer["families"],"objective_id")
    require(set(census)=={f["objective_id"] for f in packet["families"]},"transfer reviewer join mismatch")
    require(not transfer["exact_collision_candidates"] and not transfer["unresolved_ids"],
            "unresolved transfer screen; repair before review export")
    counts=Counter()
    by_module={}
    for f in packet["families"]:
        row=census[f["objective_id"]]
        active={role:[i for i in ids if state[i]] for role,ids in f["registered_items_by_role"].items()}
        retired={role:[i for i in ids if not state[i]] for role,ids in f["registered_items_by_role"].items()}
        require(set(active["TRANSFER"])==set(row["active_ids"]),"active transfer reviewer mismatch")
        require(len(retired["TRANSFER"])==row["retired"],"retired transfer reviewer mismatch")
        candidates=row["autonomous_ids"]
        require(set(candidates)<=set(active["TRANSFER"]),"nonactive autonomous candidate")
        op_count=len(row["autonomous_operations"])
        rep_count=len(row["autonomous_representations"])
        signals=[]
        if len(candidates)<3:signals.append("FEWER_THAN_THREE_AUTONOMOUS_CANDIDATES")
        if op_count<2:signals.append("SINGLE_OR_NO_OPERATION_TAG")
        if rep_count<2:signals.append("SINGLE_OR_NO_REPRESENTATION_TAG")
        counts.update(signals)
        counts["families"]+=1
        counts["registered"]+=sum(len(v) for v in f["registered_items_by_role"].values())
        counts["active"]+=sum(len(v) for v in active.values())
        counts["retired"]+=sum(len(v) for v in retired.values())
        counts["active_exam"]+=len(active.get("EXAM",[]))
        counts["autonomous_candidates"]+=len(candidates)
        mod=by_module.setdefault(f["module_id"],Counter())
        mod.update({"families":1,"active":sum(len(v) for v in active.values()),
                    "retired":sum(len(v) for v in retired.values()),"active_exam":len(active.get("EXAM",[])),
                    "autonomous_candidates":len(candidates)})
        mod.update(signals)
        f.update(active_items_by_role=active,retired_items_by_role=retired,
                 transfer_channels=row["active_channels"],autonomous_candidate_ids=candidates,
                 autonomous_operation_tags=dict(row["autonomous_operations"]),
                 autonomous_representation_tags=dict(row["autonomous_representations"]),
                 review_signals=signals)
    require(counts["registered"]==packet["registered_variants"]==len(state),"review census total mismatch")
    require(counts["active"]+counts["retired"]==counts["registered"],"review census partition mismatch")
    require(counts["autonomous_candidates"]==transfer["autonomous_candidates"],"review candidate count mismatch")
    packet.update(authority="RUNTIME_REVIEW_NAVIGATION_ONLY_NO_PASS",
                  runtime_counts=dict(counts),module_runtime_counts={k:dict(v) for k,v in by_module.items()},
                  transfer_counts={k:transfer[k] for k in ("registered_transfer","active_transfer","retired_transfer","channels","autonomous_candidates","families_with_autonomous_candidates")},
                  limitations="Active/retired and channels are native runtime classifications. Autonomous candidates are not accepted competencies. Operation and representation tags are screening proxies, not proof of cognitive diversity. No source, manual, academic, empirical or gate promotion.")
    return packet

def expansion_runtime_inventory(adopted_design,revision,route_bank,active_bank,retired_ids,exam_bank,formative_bank):
    """Separate, read-only P19 runtime cohort; never count variants as accepted units.

    Caller obtains the design through expansion_foundations.design(), which
    verifies the existing platform-only approval and exact design revision.
    Historical official-scope dossiers and the core F01-F67 packet are untouched.
    """
    families=indexed(adopted_design["families"],"id")
    require(set(families)=={"P19-C1","P19-C2","P19-C3","P19-S1","P19-S2","P19-S3","P19-S4"},
            "expansion design cohort changed")
    classes=Counter(f["classification"] for f in families.values())
    require(classes=={"NUEVO_ALCANCE":6,"ENRIQUECIMIENTO":1},"expansion classification changed")
    registered=indexed(route_bank,"id")
    active=indexed(active_bank,"id")
    exam=indexed(exam_bank,"id")
    formative=indexed(formative_bank,"id")
    retired=set(retired_ids)
    require(retired<=set(registered) and set(active)==set(registered)-retired,"expansion route partition mismatch")
    require(all(registered[k]==v for k,v in active.items()),"expansion active payload drift")
    require(not (set(registered)&set(exam) or set(registered)&set(formative) or set(exam)&set(formative)),
            "expansion channel identity overlap")
    stages=("A","B","C1","C2","T")
    for ident,row in registered.items():
        require(row["family"] in families and row["stage"] in stages and ident.startswith(row["family"]+"-"+row["stage"]+"-"),
                "expansion route owner/stage mismatch")
    for ident,row in exam.items():
        require(row["family"] in families and row["stage"]=="E" and ident.startswith(row["family"]+"-E-"),
                "expansion exam owner/stage mismatch")
    for ident,row in formative.items():
        require(row["family"] in families and ident.startswith(row["family"]+"-"),"expansion formative owner mismatch")
    rows=[]
    for f,design_row in families.items():
        by_stage={s:sorted(i for i,row in active.items() if row["family"]==f and row["stage"]==s) for s in stages}
        e=sorted(i for i,row in exam.items() if row["family"]==f)
        a=sorted(i for i,row in formative.items() if row["family"]==f)
        require(all(by_stage.values()) and e and a,"expansion runtime route or channel missing")
        rows.append({"family":f,"classification":design_row["classification"],"placement":design_row["placement"],
                     "active_route_ids_by_stage":by_stage,"retired_route_ids":sorted(i for i in retired if registered[i]["family"]==f),
                     "exam_ids":e,"formative_only_ids":a,"acceptance":"UNKNOWN","gate_authority":"NONE"})
    return {"authority":"EXPANSION_RUNTIME_INVENTORY_ONLY_NO_PASS","design_revision":revision,
            "scope":"ADOPTED_PLATFORM_ONLY_NOT_OFFICIAL","registered_families":len(families),
            "scope_classifications":dict(classes),"registered_route":len(registered),"active_route":len(active),
            "retired_route":len(retired),"active_autonomous_route_candidates":sum(v["stage"] in ("C1","C2","T") for v in active.values()),
            "active_transfer_candidates":sum(v["stage"]=="T" for v in active.values()),"independent_exam":len(exam),
            "formative_only":len(formative),"accepted_curricular_units":None,"approved_competency_denominator":None,
            "official_denominator":None,"families":rows,
            "limitations":"Separate P19 cohort; one enrichment overlaps the core scope. No additive competency denominator, acceptance, gate promotion or automatic new evidence."}

def _git_head(repo_root):
    result=subprocess.run(["git","rev-parse","HEAD"],cwd=repo_root,text=True,
                          stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False)
    require(result.returncode==0 and re.fullmatch(r"[0-9a-f]{40}",result.stdout.strip()),
            "cannot resolve exact dependency-fingerprint checkout")
    return result.stdout.strip()


def _file_blob_ref(path,repo_root):
    path=Path(path)
    if not path.is_file():
        return None
    raw=path.read_bytes()
    git_blob=hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()
    return {"path":path.relative_to(repo_root).as_posix(),"git_blob_sha":git_blob,
            "sha256":hashlib.sha256(raw).hexdigest(),"size_bytes":len(raw)}


def _dependency_file_index(repo_root):
    roots=(ROOT/"scripts",ROOT/"pilot",ROOT/"tests",ROOT/"docs/mm110",ROOT/"schemas")
    suffixes={".py",".json",".js",".html",".css",".md",".yml",".yaml",".toml",".txt"}
    result=[]
    for root in roots:
        if not root.exists():
            continue
        for path in sorted(root.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in suffixes:
                continue
            if any(part in {".git","__pycache__","node_modules",".venv"} for part in path.parts):
                continue
            ref=_file_blob_ref(path,repo_root)
            if ref is None:
                continue
            try:
                text=path.read_text(encoding="utf8",errors="ignore")
            except OSError:
                text=""
            result.append((path,text,ref))
    return result


def _matched_refs(index,tokens,allowed_roots):
    tokens=tuple(sorted({str(t).lower() for t in tokens if isinstance(t,str) and t}))
    found=[]
    for path,text,ref in index:
        if not any(path.is_relative_to(root) for root in allowed_roots):
            continue
        path_name=path.name.lower()
        lower_text=text.lower()
        if any(token in path_name or token in lower_text for token in tokens):
            found.append(ref)
    return found


def diagnostic_component_binding(row, group, runtime_source):
    """Bind a family to the data-driven diagnostic consumer without token guesses."""
    if not isinstance(group,dict) or not isinstance(runtime_source,str):
        return False
    oracle=row.get("diagnostic_oracle_id")
    if (oracle!="mm110-direct-foundation-exact"
            or 'DIAGNOSTIC_ORACLE_ID="mm110-direct-foundation-exact"' not in runtime_source
            or 'MM110_DIRECT_PROBES.json' not in runtime_source
            or 'GROUPS' not in runtime_source or 'def exact(' not in runtime_source
            or group.get("id")!=row.get("family")
            or group.get("objective")!=row.get("objective_id")):
        return False
    components=group.get("components")
    expected=row.get("diagnostic_components")
    if not isinstance(components,list) or not components or not isinstance(expected,list):
        return False
    try:
        actual=[{"component_id":c["id"],"probe_ids":[i["id"] for i in c["items"]]}
                for c in components]
        ids=[c["component_id"] for c in actual]
        probes=[p for c in actual for p in c["probe_ids"]]
        return (actual==expected and all(c["probe_ids"] for c in actual)
                and len(ids)==len(set(ids)) and len(probes)==len(set(probes)))
    except (KeyError,TypeError):
        return False




def _token_variants(tokens):
    expanded=set()
    for token in tokens:
        if not isinstance(token,str) or not token:
            continue
        expanded.update((token,token.replace("-","_"),token.replace("_","-")))
    return sorted(expanded)

def _canonical_fingerprint(value):
    raw=json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf8")
    return hashlib.sha256(raw).hexdigest()


def dependency_fingerprint_packet(packet,manifest,trace,scope,lab,depths,probes,support,guides,
                                  checkout,baseline_sha,candidate_sha=None,repo_root=None):
    """Fingerprint each UNI family across contract, oracle, fixture, component and environment.

    This is diagnostic dependency evidence, not an acceptance ledger. Missing
    source-to-consumer edges make the graph incomplete and block selective reuse.
    """
    repo_root=Path(repo_root or ROOT.parent).resolve()
    require(re.fullmatch(r"[0-9a-f]{40}",str(checkout or "")) is not None,
            "invalid dependency-fingerprint HEAD")
    require(re.fullmatch(r"[0-9a-f]{40}",str(baseline_sha or "")) is not None,
            "invalid dependency-fingerprint baseline")
    candidate_sha=candidate_sha or os.environ.get("GITHUB_SHA") or checkout
    require(re.fullmatch(r"[0-9a-f]{40}",str(candidate_sha or "")) is not None,
            "invalid dependency-fingerprint candidate")
    objectives=indexed(manifest["objectives"],"objective_id")
    modules=indexed(manifest["modules"],"module_id")
    traces=indexed(trace["families"],"objective_id")
    activities=indexed(manifest["activities"],"activity_id")
    routes=indexed(manifest["routes"],"route_id")
    oracles=indexed(manifest["oracles"],"oracle_id")
    lab_families=indexed(lab.get("families",[]),"objective_id")
    probe_groups=indexed(probes.get("groups",[]),"objective")
    support_targets=indexed(support.get("targets",[]),"design_objective")
    guide_groups=indexed(guides.get("groups",[]),"objective")
    scope_families=indexed(scope.get("families",[]),"objective_id")
    shared_paths=[*(ROOT/"schemas").glob("*.json")]
    for rel in (
        "scripts/mm110_closure_inventory.py","scripts/mm110_acceptance_receipts.py",
        "scripts/mm110_transfer_inventory.py","scripts/mm110_f01_session.py",
        "scripts/mm110_f01_oracle.py","scripts/mm110_f01_oracle_worker.py",
        "scripts/mm110_expansion_foundations.py","scripts/mm110_expansion_route.py",
        "scripts/mm110_expansion_exam.py","scripts/mm110_expansion_oracle.py",
        "scripts/mm110_direct_probes.py","scripts/mm110_guided_bridges.py",
        "scripts/mm110_interval_checks.py","scripts/mm110_rational_checks.py",
        "scripts/mm110_m1_store.py",
        "stem/uni_receipts.py","requirements-dev.txt",
    ):
        shared_paths.append(ROOT/rel)
    shared_paths.extend((repo_root/"infra/requirements-f01.txt",
                         repo_root/".github/workflows/academia-play-contracts.yml",
                         repo_root/".github/workflows/f01-browser.yml"))
    shared=[]
    missing_shared=[]
    for path in sorted({Path(p) for p in shared_paths},key=lambda p:str(p)):
        ref=_file_blob_ref(path,repo_root)
        if ref is None:
            missing_shared.append(str(path))
        else:
            shared.append(ref)
    runtime_environment={"python_version":sys.version.split()[0],
                         "platform":platform.platform(),
                         "runner_os":os.environ.get("RUNNER_OS"),
                         "image_os":os.environ.get("ImageOS"),
                         "image_version":os.environ.get("ImageVersion")}
    shared_fingerprint=_canonical_fingerprint({"files":shared,"environment":runtime_environment})
    index=_dependency_file_index(repo_root)
    indexed_files={ref["path"]:(text,ref) for _,text,ref in index}
    runtime_entry=indexed_files.get("sistema-maestro/scripts/mm110_direct_probes.py")
    bank_entry=indexed_files.get("sistema-maestro/docs/mm110/MM110_DIRECT_PROBES.json")
    # The family payload already fingerprints its exact probe group. Binding the
    # entire bank blob here would invalidate unrelated families on every edit.
    try:
        bank_matches=bank_entry is not None and json.loads(bank_entry[0])==probes
    except (ValueError,TypeError):
        bank_matches=False
    script_roots=(ROOT/"scripts",ROOT/"pilot")
    fixture_roots=(ROOT/"tests",ROOT/"pilot")
    route_roots=(ROOT/"pilot",ROOT/"scripts")
    design_roots=(ROOT/"docs/mm110",ROOT/"docs")
    rows=[]
    for row in packet.get("families",[]):
        oid=row["objective_id"]
        obj=objectives[oid]
        module=modules[row["module_id"]]
        tr=traces[oid]
        activity=activities[tr["activity_id"]]
        route=routes[row["route_id"]]
        oracle=oracles[row["oracle_id"]]
        diagnostic_oracle=oracles.get(row["diagnostic_oracle_id"],{})
        lab_family=lab_families.get(oid,{})
        probe_group=probe_groups.get(oid,{})
        support_target=support_targets.get(oid,{})
        guide_group=guide_groups.get(oid,{})
        guide_supplements=[x for x in guides.get("supplements",[])
                           if x.get("parent_family")==row["family"] or x.get("family")==row["family"]
                           or x.get("objective")==oid]
        scope_family=scope_families.get(oid,{})
        component_ids=[c["component_id"] for c in (row.get("diagnostic_components") or [])]
        fixture_ids=list(oracle.get("fixture_ids",[]))
        scenario_ids=list(row["scenario_ids"])
        item_ids=[item for values in (row.get("registered_items_by_role") or {}).values() for item in values]
        module_tokens=_token_variants([row["module_id"],oid,row["family"]])
        oracle_tokens=_token_variants([row["oracle_id"],row["diagnostic_oracle_id"],oid])
        fixture_tokens=_token_variants(fixture_ids+scenario_ids+item_ids+list(module.get("acceptance_test_ids") or []))
        module_files=_matched_refs(index,module_tokens,(ROOT/"scripts",ROOT/"pilot",ROOT/"tests"))
        oracle_files=_matched_refs(index,oracle_tokens,script_roots)
        oracle_test_files=_matched_refs(index,oracle_tokens,(ROOT/"tests",))
        lab_script_files=_matched_refs(index,_token_variants(["mm110_lab_"]),(ROOT/"scripts",))
        lab_analytical_test_files=_matched_refs(index,_token_variants(["test_mm110_lab_"]),(ROOT/"tests",))
        math_adapter_files=_matched_refs(index,_token_variants(["mm110_amsmath_adapter","mm110_math_adapter",
                                                                 "amsmath_adapter","math_input_adapter",
                                                                 "latex_adapter"]),(ROOT/"scripts",ROOT/"web"))
        math_adapter_equivalence_tests=_matched_refs(index,_token_variants(["test_amsmath_adapter",
                                                                             "test_math_adapter",
                                                                             "test_mm110_amsmath_adapter"]),(ROOT/"tests",))
        math_oracle_files=_matched_refs(index,_token_variants(["mm110_expansion_oracle"]),(ROOT/"scripts",))
        math_oracle_equivalence_tests=_matched_refs(index,_token_variants(["test_mm110_expansion_oracle"]),(ROOT/"tests",))
        math_projection_files=_matched_refs(index,_token_variants(["mm110_acceptance_receipts"]),(ROOT/"scripts",))
        math_projection_tests=_matched_refs(index,_token_variants(["test_uni_amsmath"]),(ROOT/"tests",))
        math_scope_files=_matched_refs(index,_token_variants(["MM110_AMSMATH_SCOPE","amsmath_scope","amsmath-scope"]),
                                       (ROOT/"docs",ROOT/"schemas"))
        # The core oracle engines are shared when an oracle ID is data-driven
        # and therefore is not repeated as a literal in its implementation.
        if not oracle_files:
            oracle_files=[ref for path,_,ref in index
                          if path.parent==ROOT/"scripts" and "oracle" in path.name.lower()]
        fixture_files=_matched_refs(index,fixture_tokens,fixture_roots)
        component_files=([runtime_entry[1]] if runtime_entry and bank_matches
                         and diagnostic_component_binding(row,probe_group,runtime_entry[0])
                         else [])
        route_path=row["route_path"]
        route_tokens=[row["route_id"],route_path]
        if isinstance(route_path,str) and "#" in route_path:
            route_tokens.append(route_path.split("#",1)[0])
        route_files=_matched_refs(index,route_tokens,route_roots)
        design_path=row["design_reference"].get("design_path","")
        design_files=[]
        if design_path:
            design_candidate=Path(design_path)
            candidates=[design_candidate] if design_candidate.is_absolute() else [
                repo_root/design_candidate,ROOT/design_candidate,ROOT/"docs"/design_candidate,
                ROOT/"pilot"/design_candidate]
            for candidate_path in candidates:
                ref=_file_blob_ref(candidate_path,repo_root)
                if ref is not None:
                    design_files=[ref];break
        if not design_files:
            design_blob=row["design_reference"].get("design_blob")
            approved_sha=row["design_reference"].get("approved_sha256")
            if isinstance(design_blob,str) and re.fullmatch(r"[0-9a-f]{40}",design_blob) and isinstance(approved_sha,str):
                blob=subprocess.run(["git","cat-file","blob",design_blob],cwd=repo_root,
                                    stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False)
                if blob.returncode==0 and hashlib.sha256(blob.stdout).hexdigest()==approved_sha:
                    design_files=[{"path":design_path,"git_blob_sha":design_blob,
                                   "sha256":approved_sha,"size_bytes":len(blob.stdout)}]
        missing=[]
        if not module_files:missing.append("module_implementation")
        if not oracle_files:missing.append("oracle_implementation")
        if not fixture_files:missing.append("fixtures_or_scenarios")
        if not component_files:missing.append("diagnostic_components")
        if not row.get("route_id") or not route:missing.append("route_consumer")
        if not design_files:missing.append("approved_design_source")
        if not row.get("source_refs"):missing.append("source_fingerprints")
        if oid=="mm110-f01" and not oracle_test_files:missing.append("independent_oracle_test")
        if not row.get("prerequisite_ids",obj.get("prerequisite_ids",[])) and obj.get("prerequisite_ids"):
            missing.append("prerequisite_edges")
        environment_fingerprint=_canonical_fingerprint(runtime_environment)
        dependency_refs={
            "contract":{"objective_id":oid,"module_id":row["module_id"],
                        "activity_id":tr["activity_id"],"route_id":row["route_id"],
                        "objective_contract_sha256":_canonical_fingerprint(obj),
                        "module_contract_sha256":_canonical_fingerprint(module),
                        "trace_contract_sha256":_canonical_fingerprint(tr),
                        "activity_contract_sha256":_canonical_fingerprint(activity),
                        "route_contract_sha256":_canonical_fingerprint(route),
                        "acceptance_test_ids":list(module.get("acceptance_test_ids") or []),
                        "implementation_files":module_files},
            "oracle":{"oracle_id":row["oracle_id"],
                      "diagnostic_oracle_id":row["diagnostic_oracle_id"],
                      "oracle_contract_sha256":_canonical_fingerprint(oracle),
                      "diagnostic_oracle_contract_sha256":_canonical_fingerprint(diagnostic_oracle) if diagnostic_oracle else None,
                      "files":oracle_files,"independent_test_files":oracle_test_files},
            "fixtures":{"fixture_ids":fixture_ids,"scenario_ids":scenario_ids,
                        "item_ids":item_ids,
                        "acceptance_test_ids":list(module.get("acceptance_test_ids") or []),
                        "files":fixture_files},
            "components":{"component_ids":component_ids,"files":component_files},
            "route":{"route_id":row["route_id"],"route_path":row["route_path"],
                     "files":route_files},
            "design":{"design_reference_sha256":_canonical_fingerprint(row["design_reference"]),
                      "files":design_files},
            "lab":{"family_sha256":_canonical_fingerprint(lab_family) if lab_family else None,
                   "scenario_ids":list(lab_family.get("scenario_ids") or row["scenario_ids"]),
                   "analytical_modules":lab_script_files,
                   "analytical_oracle_files":lab_analytical_test_files,
                   "applicability":{"course_oracle_id":lab_family.get("course_oracle_id"),
                                    "formative_oracle":lab_family.get("formative_oracle"),
                                    "scenario_test":lab_family.get("scenario_test"),
                                    "status":lab_family.get("status"),
                                    "external_lab":lab_family.get("external_lab"),
                                    "certification_transfer":lab_family.get("certification_transfer")}},
            "math_adapter":{"files":math_adapter_files,
                            "equivalence_test_files":math_adapter_equivalence_tests,
                            "oracle_files":math_oracle_files,
                            "oracle_equivalence_test_files":math_oracle_equivalence_tests,
                            "receipt_projection_files":math_projection_files,
                            "receipt_projection_test_files":math_projection_tests,
                            "scope_files":math_scope_files,
                            "projection_function":"mm110_acceptance_receipts.project_amsmath"},
            "probe":{"group_sha256":_canonical_fingerprint(probe_group) if probe_group else None,
                     "group_id":probe_group.get("id") if isinstance(probe_group,dict) else None},
            "support":{"target_sha256":_canonical_fingerprint(support_target) if support_target else None,
                       "support_links":list(row["support_links"])},
            "guide":{"group_sha256":_canonical_fingerprint(guide_group) if guide_group else None,
                     "supplements_sha256":_canonical_fingerprint(guide_supplements)},
            "source":{"source_refs":list(row["source_refs"]),
                      "source_refs_sha256":_canonical_fingerprint(row["source_refs"])},
            "prerequisites":{"prerequisite_ids":list(obj.get("prerequisite_ids",[])),
                             "module_dependencies":list(module.get("depends_on") or []),
                             "module_objective_ids":list(module.get("objective_ids") or [])},
        }
        family_payload={
            "family":row["family"],"objective_id":oid,"module_id":row["module_id"],
            "prerequisite_ids":list(obj.get("prerequisite_ids",[])),
            "module_dependencies":list((module.get("depends_on") or [])),
            "module_objective_ids":list(module.get("objective_ids") or []),
            "acceptance_test_ids":list(module.get("acceptance_test_ids") or []),
            "objective_contract":obj,"module_contract":module,
            "trace_contract":tr,"activity_contract":activity,"route_contract":route,
            "lab_family":lab_family,"probe_group":probe_group,
            "support_target":support_target,"guide_group":guide_group,"guide_supplements":guide_supplements,
            "scope_family":scope_family,
            "activity_id":tr["activity_id"],"activity_variants":(activity.get("variants") or []),
            "route_id":row["route_id"],"route_path":row["route_path"],
            "oracle_id":row["oracle_id"],"oracle_contract":oracle,
            "diagnostic_oracle_id":row["diagnostic_oracle_id"],
            "diagnostic_oracle_contract":diagnostic_oracle,
            "fixture_ids":fixture_ids,"scenario_ids":scenario_ids,
            "component_ids":component_ids,"registered_items_by_role":row["registered_items_by_role"],
            "source_refs":row["source_refs"],"design_reference":row["design_reference"],
            "depth_record":row["depth_record"],"scope_questions":row["scope_questions"],
            "support_links":row["support_links"],
            "files":{"module":module_files,"oracle":oracle_files,"oracle_tests":oracle_test_files,
                     "lab_modules":lab_script_files,"lab_analytical_tests":lab_analytical_test_files,
                     "math_adapter":math_adapter_files,"math_adapter_equivalence_tests":math_adapter_equivalence_tests,
                     "math_oracle":math_oracle_files,"math_oracle_equivalence_tests":math_oracle_equivalence_tests,
                     "math_receipt_projection":math_projection_files,"math_receipt_projection_tests":math_projection_tests,
                     "math_scope":math_scope_files,
                     "fixtures":fixture_files,"components":component_files,"route":route_files,"design":design_files},
            "dependency_refs":dependency_refs,
            "environment_fingerprint_sha256":environment_fingerprint,
            "shared_fingerprint_sha256":shared_fingerprint,
        }
        family_sha=_canonical_fingerprint(family_payload)
        # Keep the full contract in the digest input. The portable fingerprint
        # needs only identities and graph edges, not the underlying activities.
        identity={k:family_payload[k] for k in (
            "family","objective_id","module_id","prerequisite_ids",
            "module_dependencies","module_objective_ids")}
        rows.append({**identity,"fingerprint_sha256":family_sha,
                     "dependency_refs":dependency_refs,
                     "environment_fingerprint_sha256":environment_fingerprint,
                     "complete":not missing and not missing_shared,"missing":missing+(
                         ["shared_contract_or_environment"] if missing_shared else [])})
    require(len(rows)==67 and len({r["objective_id"] for r in rows})==67,
            "dependency fingerprint family inventory mismatch")
    branch=os.environ.get("GITHUB_HEAD_REF") or os.environ.get("GITHUB_REF_NAME")
    return {"schema":"stem-05-dependency-fingerprint/v2",
            "authority":"DEPENDENCY_FINGERPRINT_DIAGNOSTIC_ONLY_NO_PASS",
            "graph_complete":not missing_shared and all(r["complete"] for r in rows),
            "baseline":{"last_verified_checkpoint_sha":baseline_sha,"source":"continuity.qa_ci_verified_sha"},
            "head":{"checkout_sha":checkout,"branch":branch,"source":"git rev-parse HEAD"},
            "candidate":{"checkout_sha":candidate_sha,"branch":branch,"source":"GITHUB_SHA_or_HEAD"},
            "shared_dependencies":shared,"shared_fingerprint_sha256":shared_fingerprint,
            "environment":runtime_environment,"shared_missing":missing_shared,"families":rows,
            "limitations":"A missing edge, unresolved oracle/fixture/component/route/design source or shared dependency makes the graph incomplete; no selective reuse is authorized."}


def compare_dependency_fingerprints(baseline,candidate):
    """Compare two complete 67-family maps and propagate changed prerequisites."""
    if not isinstance(baseline,dict) or not isinstance(candidate,dict):
        return {"complete":False,"status":"UNKNOWN","family_impacts":[],"reason":"missing baseline or candidate map"}
    b=baseline.get("families");c=candidate.get("families")
    schema=baseline.get("schema")
    if (schema not in ("stem-05-dependency-fingerprint/v1","stem-05-dependency-fingerprint/v2")
        or candidate.get("schema")!=schema
        or baseline.get("graph_complete") is not True or candidate.get("graph_complete") is not True
        or not isinstance(b,list) or not isinstance(c,list) or len(b)!=67 or len(c)!=67):
        return {"complete":False,"status":"UNKNOWN","family_impacts":[],"reason":"dependency graph incomplete"}
    def valid(rows):
        def valid_refs(items,required=True):
            if not isinstance(items,list) or (required and not items):
                return False
            return all(isinstance(item,dict) and isinstance(item.get("path"),str) and item.get("path")
                       and re.fullmatch(r"[0-9a-f]{64}",str(item.get("sha256","")))
                       and re.fullmatch(r"[0-9a-f]{40}",str(item.get("git_blob_sha","")))
                       for item in items)
        for row in rows:
            if (not isinstance(row,dict) or row.get("complete") is not True or row.get("missing")
                    or not isinstance(row.get("fingerprint_sha256"),str)
                    or not re.fullmatch(r"[0-9a-f]{64}",row["fingerprint_sha256"])):
                return False
            if schema=="stem-05-dependency-fingerprint/v2":
                refs=row.get("dependency_refs")
                required={"contract","oracle","fixtures","components","route","design",
                          "lab","math_adapter","probe","support","guide","source","prerequisites"}
                if (not isinstance(refs,dict) or not required<=set(refs)
                        or any(not isinstance(refs.get(key),dict) for key in required)):
                    return False
                contract=refs["contract"]
                hashes=("objective_contract_sha256","module_contract_sha256",
                        "trace_contract_sha256","activity_contract_sha256","route_contract_sha256")
                if (contract.get("objective_id")!=row.get("objective_id")
                        or contract.get("module_id")!=row.get("module_id")
                        or not isinstance(contract.get("activity_id"),str)
                        or not isinstance(contract.get("route_id"),str)
                        or not all(re.fullmatch(r"[0-9a-f]{64}",str(contract.get(k,""))) for k in hashes)
                        or not isinstance(contract.get("acceptance_test_ids"),list)
                        or not valid_refs(contract.get("implementation_files"))):
                    return False
                oracle=refs["oracle"]
                if (not oracle.get("oracle_id") or not oracle.get("diagnostic_oracle_id")
                        or not re.fullmatch(r"[0-9a-f]{64}",str(oracle.get("oracle_contract_sha256","")))
                        or not re.fullmatch(r"[0-9a-f]{64}",str(oracle.get("diagnostic_oracle_contract_sha256","")))
                        or not valid_refs(oracle.get("files"))
                        or not valid_refs(oracle.get("independent_test_files"),required=False)):
                    return False
                fixtures=refs["fixtures"]
                if (not fixtures.get("fixture_ids") or not fixtures.get("scenario_ids")
                        or not isinstance(fixtures.get("item_ids"),list)
                        or not isinstance(fixtures.get("acceptance_test_ids"),list)
                        or not valid_refs(fixtures.get("files"))):
                    return False
                if (not refs["components"].get("component_ids")
                        or not valid_refs(refs["components"].get("files"))):
                    return False
                if (not refs["route"].get("route_id") or not refs["route"].get("route_path")
                        or not valid_refs(refs["route"].get("files"))):
                    return False
                if (not re.fullmatch(r"[0-9a-f]{64}",str(refs["design"].get("design_reference_sha256","")))
                        or not valid_refs(refs["design"].get("files"))):
                    return False
                lab=refs["lab"]
                applicability=lab.get("applicability")
                if (not re.fullmatch(r"[0-9a-f]{64}",str(lab.get("family_sha256","")))
                        or not lab.get("scenario_ids")
                        or not valid_refs(lab.get("analytical_modules"))
                        or not valid_refs(lab.get("analytical_oracle_files"))
                        or not isinstance(applicability,dict)
                        or not all(applicability.get(key) for key in
                                   ("course_oracle_id","formative_oracle","scenario_test","status","external_lab"))
                        or type(applicability.get("certification_transfer")) is not bool):
                    return False
                adapter=refs["math_adapter"]
                if (not valid_refs(adapter.get("files"),required=False)
                        or not valid_refs(adapter.get("equivalence_test_files"),required=False)
                        or not valid_refs(adapter.get("oracle_files"))
                        or not valid_refs(adapter.get("oracle_equivalence_test_files"))
                        or not valid_refs(adapter.get("receipt_projection_files"))
                        or not valid_refs(adapter.get("receipt_projection_test_files"))
                        or not valid_refs(adapter.get("scope_files"),required=False)
                        or adapter.get("projection_function")!="mm110_acceptance_receipts.project_amsmath"):
                    return False
                if not re.fullmatch(r"[0-9a-f]{64}",str(refs["probe"].get("group_sha256",""))):
                    return False
                if (not refs["source"].get("source_refs")
                        or not re.fullmatch(r"[0-9a-f]{64}",str(refs["source"].get("source_refs_sha256","")))
                        or not isinstance(refs["support"].get("support_links"),list)
                        or not re.fullmatch(r"[0-9a-f]{64}",str(refs["guide"].get("supplements_sha256","")))
                        or not isinstance(refs["prerequisites"].get("prerequisite_ids"),list)
                        or not isinstance(refs["prerequisites"].get("module_dependencies"),list)
                        or not isinstance(refs["prerequisites"].get("module_objective_ids"),list)):
                    return False
                if not re.fullmatch(r"[0-9a-f]{64}",str(row.get("environment_fingerprint_sha256",""))):
                    suite_env=row.get("suite_environment_fingerprints")
                    suite_hash=row.get("suite_fingerprints")
                    if (not isinstance(suite_env,dict) or set(suite_env)!={"contracts","browser"}
                            or not isinstance(suite_hash,dict) or set(suite_hash)!={"contracts","browser"}
                            or any(not re.fullmatch(r"[0-9a-f]{64}",str(v))
                                   for v in list(suite_env.values())+list(suite_hash.values()))):
                        return False
        return True
    if not valid(b) or not valid(c):
        return {"complete":False,"status":"UNKNOWN","family_impacts":[],"reason":"one or more typed family dependency references are incomplete"}
    bm={x.get("objective_id"):x for x in b if isinstance(x,dict)}
    cm={x.get("objective_id"):x for x in c if isinstance(x,dict)}
    if len(bm)!=67 or len(cm)!=67 or None in bm or None in cm or set(bm)!=set(cm):
        return {"complete":False,"status":"UNKNOWN","family_impacts":[],"reason":"baseline/candidate family identity mismatch"}
    def dependency_edges(rows):
        modules={}
        for oid,row in rows.items():
            mid=row.get("module_id")
            if mid:
                modules.setdefault(mid,set()).add(oid)
            for key in ("prerequisite_ids","module_dependencies","module_objective_ids"):
                value=row.get(key,[])
                if (not isinstance(value,list) or any(not isinstance(x,str) for x in value)
                        or len(value)!=len(set(value))):
                    return None
        edges={}
        for oid,row in rows.items():
            prerequisites=set(row.get("prerequisite_ids",[]))
            members=set(row.get("module_objective_ids",[]))
            if (not prerequisites<=set(rows) or oid in prerequisites
                    or not members<=set(rows)):
                return None
            mid=row.get("module_id")
            if members and (not mid or members!=modules.get(mid)):
                return None
            for dep in row.get("module_dependencies",[]):
                if dep not in modules or dep==mid:
                    return None
                prerequisites.update(modules[dep])
            edges[oid]=prerequisites
        return edges

    be,ce=dependency_edges(bm),dependency_edges(cm)
    if be is None or ce is None:
        return {"complete":False,"status":"UNKNOWN","family_impacts":[],
                "reason":"unresolved or inconsistent prerequisite/module boundary"}
    shared_changed=(baseline.get("shared_fingerprint_sha256")!=candidate.get("shared_fingerprint_sha256")
                    or baseline.get("environment")!=candidate.get("environment")
                    or baseline.get("suite_environments")!=candidate.get("suite_environments")
                    or baseline.get("suite_shared_fingerprints")!=candidate.get("suite_shared_fingerprints"))
    direct={oid for oid in bm if shared_changed
            or bm[oid].get("fingerprint_sha256")!=cm[oid].get("fingerprint_sha256")
            or bm[oid].get("dependency_refs")!=cm[oid].get("dependency_refs")
            or bm[oid].get("environment_fingerprint_sha256")!=cm[oid].get("environment_fingerprint_sha256")
            or bm[oid].get("suite_environment_fingerprints")!=cm[oid].get("suite_environment_fingerprints")
            or bm[oid].get("suite_fingerprints")!=cm[oid].get("suite_fingerprints")
            or any(bm[oid].get(k)!=cm[oid].get(k) for k in
                   ("family","module_id","prerequisite_ids","module_dependencies","module_objective_ids"))}
    affected=set(direct)
    changed=True
    while changed:
        changed=False
        for oid in cm:
            if oid not in affected and (be[oid]|ce[oid])&affected:
                affected.add(oid);changed=True
    impacts=[]
    for oid in sorted(cm):
        impacts.append({"objective_id":oid,"family":cm[oid].get("family"),
                        "baseline_fingerprint_sha256":bm[oid].get("fingerprint_sha256"),
                        "candidate_fingerprint_sha256":cm[oid].get("fingerprint_sha256"),
                        "direct_change":oid in direct,
                        "impact":"INVALIDATED" if oid in affected else "UNCHANGED"})
    return {"complete":True,"status":"COMPLETE","family_impacts":impacts,
            "directly_changed_objectives":sorted(direct),
            "invalidated_objectives":sorted(affected),
            "unchanged_objectives":sorted(set(cm)-affected)}


def native_active_review_packet():
    from mm110_transfer_inventory import banks,RESERVED
    from mm110_f01_session import ALL_TRANSFER
    from mm110_expansion_foundations import design,REVISION,CASES
    from mm110_expansion_route import BANK,ACTIVE_BANK,RETIRED
    from mm110_expansion_exam import BANK as EXAMS
    inputs=review_inputs()
    packet=active_review_packet(*inputs,list(banks()),set(ALL_TRANSFER),{i["id"] for i in RESERVED})
    packet["expansion_runtime"]=expansion_runtime_inventory(design(),REVISION,BANK,ACTIVE_BANK,RETIRED,EXAMS,CASES)
    repo_root=ROOT.parent
    checkout=_git_head(repo_root)
    continuity=json.loads((repo_root/"continuity.json").read_text(encoding="utf8"))
    baseline=continuity.get("qa_ci_verified_sha")
    packet["checkout"]=checkout
    packet["dependency_fingerprints"]=dependency_fingerprint_packet(
        packet,*inputs,checkout,baseline,os.environ.get("GITHUB_SHA") or checkout,repo_root)
    return packet

def attach_review_evidence(packet, manifest, scope, lab, depths, receipts, checkout, contract_log, browser_log):
    """Join the native reviewer packet to same-checkout observations only.

    The caller authenticates receipts/logs against their provider jobs. This
    function cannot confer gate authority or validate human signatures.
    """
    from copy import deepcopy
    from mm110_acceptance_receipts import project,project_lab,project_integrated_route
    require(packet.get("authority")=="RUNTIME_REVIEW_NAVIGATION_ONLY_NO_PASS","review packet authority mismatch")
    require(packet.get("checkout")==checkout,"review packet checkout mismatch")
    require(all(packet.get(k) is None for k in ("accepted_curricular_units","approved_competency_denominator","portfolio_denominator")),"review packet claims acceptance")
    require(isinstance(contract_log,str) and isinstance(browser_log,str),"missing source logs")
    require(len(receipts)==2 and {r.get("suite") for r in receipts}=={"contracts","browser"},"both suite receipts required")
    modules=project(manifest,receipts,checkout)
    labs=project_lab(lab,receipts,checkout)
    depth=project_depth_receipts(depths,next(r for r in receipts if r["suite"]=="browser"),checkout,browser_log)
    integrated=project_integrated_route(receipts,checkout,contract_log)
    report=deepcopy(packet)
    rows=indexed(report["families"],"family")
    ls=indexed(labs["families"],"family")
    ds=indexed(depth["families"],"family")
    ms=indexed(modules["modules"],"module_id")
    questions=indexed(scope["scope_questions"],"id")
    require(set(rows)==set(ls)==set(ds),"review evidence family mismatch")
    require(set(ms)=={r["module_id"] for r in rows.values()},"review evidence module mismatch")
    require(scope["official_denominator"]=="UNKNOWN" and scope["adoption_status"]=="PENDING_HUMAN_APPROVAL","scope authority changed")
    require(all(q["status"]=="REVIEW_REQUIRED" and q["official_scope"]=="UNKNOWN" for q in questions.values()),"scope review changed")
    for family,row in rows.items():
        l,d=ls[family],ds[family]
        require(row["objective_id"]==l["objective_id"] and row["module_id"]==l["module_id"],"review evidence owner mismatch")
        require(set(row["scenario_ids"])=={s["scenario_id"] for s in l["scenarios"]},"review evidence scenario mismatch")
        require(row["acceptance"]=="UNKNOWN" and row["gate_authority"]=="NONE" and all(v=="REVIEW_REQUIRED" for v in row["required_review"].values()),"human review state changed")
        require(row["depth_record"]==d["historical_state"] and set(row["scope_questions"])<=set(questions),"depth or scope mismatch")
        row["technical_observations"]={
            "module":ms[row["module_id"]]["observation"],
            "lab_receipt_complete":labs["browser_receipt_complete"],
            "lab_scenarios":l["scenarios"],
            "depth":d["observation"],
            "depth_extensions":d.get("extension_observations",[])}
    report.update(authority="EVIDENCE_REVIEW_NAVIGATION_ONLY_NO_PASS",
                  suite_observations=modules["suite_observations"],
                  module_observations=modules["modules"],
                  integrated_route=integrated,
                  lab_observations={k:labs[k] for k in ("browser_receipt_complete","scenarios_total","scenarios_observed_ok","families_all_scenarios_observed_ok")},
                  depth_observations={k:depth[k] for k in ("claims_total","observations","extension_claims_total","extension_observations","families_with_exact_depth_observation","families_without_exact_depth_observation")},
                  scope_review=[{k:q[k] for k in ("id","status","official_scope","proposal","related_objectives","evidence")} for q in questions.values()],
                  scope_candidates=scope["scope_candidates"],
                  human_review_queue={kind:sorted(f for f,r in rows.items() if r["required_review"].get(kind)=="REVIEW_REQUIRED") for kind in ("source","lab","manual_accessibility","academic","empirical")},
                  limitations="Pinned navigation only. Caller authenticates logs and receipts. Technical observations do not adopt the official syllabus, approve lab applicability, certify accessibility, establish learning outcomes or verify deployment. No gate promotion.")
    return report

if __name__=="__main__":
    import argparse
    import subprocess
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review-packet",action="store_true",help="derive reviewer navigation references without keys or acceptance")
    parser.add_argument("--receipt",type=Path,action="append",help="Exact-checkout contract and browser receipts; requires --review-packet and both logs")
    parser.add_argument("--contract-log",type=Path,help="Authenticated contract job log")
    parser.add_argument("--browser-log",type=Path,help="Authenticated browser job log")
    args=parser.parse_args()
    if any((args.receipt,args.contract_log,args.browser_log)) and not (args.review_packet and args.receipt and args.contract_log and args.browser_log):
        parser.error("evidence review requires --review-packet, both --receipt files and both logs")
    if args.review_packet:
        report=native_active_review_packet()
        report["checkout"]=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        if args.receipt:
            manifest,_,scope,lab,depths=inputs()
            report=attach_review_evidence(report,manifest,scope,lab,depths,
                [json.loads(p.read_text(encoding="utf8")) for p in args.receipt],
                report["checkout"],args.contract_log.read_text(encoding="utf8"),args.browser_log.read_text(encoding="utf8"))
    else:
        report=closure_inventory(*inputs())
    print(json.dumps(report,ensure_ascii=False,indent=2))
