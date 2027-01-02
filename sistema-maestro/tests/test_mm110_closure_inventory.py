"""Native contract coverage of closure joins; no gate promotion."""
import json,sys,unittest,subprocess,re
from copy import deepcopy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_closure_inventory import (closure_inventory,inputs,project_depth_receipts,DEPTH_BROWSER_SPECS,review_packet,review_inputs,native_active_review_packet,compare_dependency_fingerprints)

class ClosureInventoryTests(unittest.TestCase):
    def test_current_closure_inventory(self):
        r=closure_inventory(*inputs())
        self.assertEqual(67,r["registered_families"])
        self.assertEqual(67,r["depth_records_present"])
        self.assertEqual([],r["depth_missing"])
        self.assertEqual(162,sum(len(f["lab_scenario_ids"]) for f in r["families"]))
        self.assertEqual(67,r["lab_review_required"])
        self.assertEqual(3,len(r["scope_questions_open"]))
        self.assertTrue(all(f["gate_authority"]=="NONE" and f["acceptance"]=="UNKNOWN" for f in r["families"]))
        self.assertIsNone(r["approved_competency_denominator"])
        self.assertIsNone(r["accepted_curricular_units"])
        self.assertIsNone(r["portfolio_denominator"])
        r["checkout"]=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        print("STEM_UNI_CLOSURE "+json.dumps({k:v for k,v in r.items() if k!="families"},ensure_ascii=False),flush=True)

    def test_p19_historical_scope_evidence_preserves_unknown_authority(self):
        docs=inputs()
        scope=docs[2]
        source=next(s for s in scope["source_observations"] if s["id"]=="P19-CURNO-2008")
        self.assertEqual("INSTITUTIONAL_REPOSITORY_ACADEMIC_DOCUMENT",source["provenance"])
        self.assertIn("2008",source["period"])
        self.assertIn("captura remota fallida",source["locator"])
        for question in scope["scope_questions"]:
            self.assertIn(source["id"],question["evidence"])
            self.assertEqual("UNKNOWN",question["official_scope"])
            self.assertEqual("REVIEW_REQUIRED",question["status"])
        report=closure_inventory(*docs)
        self.assertIsNone(report["accepted_curricular_units"])
        self.assertIsNone(report["approved_competency_denominator"])
        by_id={r["objective_id"]:r for r in report["families"]}
        for oid in ("mm110-f28","mm110-f34"):
            self.assertIn("C5-SYSTEMS",by_id[oid]["scope_questions"])
        for oid in ("mm110-f16","mm110-f46"):
            self.assertIn("C5-COMPLEX",by_id[oid]["scope_questions"])
        print("MM110_P19_SCOPE 2008 historical evidence; four boundary families; official denominator unknown",flush=True)

    def test_p191_scope_candidates_are_independent_unapproved_decisions(self):
        docs=inputs()
        r=closure_inventory(*docs)
        self.assertEqual(67,r["registered_families"])
        self.assertEqual(7,len(r["scope_candidates"]))
        self.assertIsNone(r["approved_competency_denominator"])
        self.assertTrue(all(c["runtime_change"]=="NOT_AUTHORIZED" for c in r["scope_candidates"]))
        for mutate in (
            lambda d:d[2]["scope_candidates"][0].update(runtime_change="APPROVED"),
            lambda d:d[2]["scope_candidates"][0].update(gate_authority="PASS"),
            lambda d:d[2]["scope_candidates"][0].update(official_scope="CONFIRMED"),
            lambda d:d[2]["scope_candidates"][0].update(dependency_ids=["P19-C2"]),
            lambda d:d[2]["scope_candidates"][0]["anchors"][0].update(book_id="SULLIVAN9_UNAVAILABLE"),
            lambda d:d[2]["scope_candidates"][0].update(boundary=["mm110-f68"]),
        ):
            broken=inputs();mutate(broken)
            with self.subTest(mutate=mutate),self.assertRaises(ValueError):
                closure_inventory(*broken)
        print("MM110_P191_SCOPE_DECISIONS 7 distinct candidates; 67 current families; no scope promotion",flush=True)

    def test_substantive_integrity_rejects_stale_approval_and_bad_prerequisites(self):
        for mutate in (
            lambda d:d[0]["objectives"][0]["prerequisite_ids"].append("mm110-unknown"),
            lambda d:d[0]["objectives"][0]["prerequisite_ids"].append(d[0]["objectives"][0]["objective_id"]),
            lambda d:d[0]["modules"][1].setdefault("depends_on",[]).append("M99"),
            lambda d:d[0]["modules"][0].setdefault("depends_on",[]).extend(["M1"]),
            lambda d:d[0]["modules"][1].setdefault("depends_on",[]).append("M0"),
            lambda d:d[1]["modules"][0].update(approved_sha256="stale"),
            lambda d:d[1]["modules"][0].update(design_blob=""),
        ):
            docs=inputs();mutate(docs)
            with self.subTest(mutate=mutate),self.assertRaises(ValueError):
                closure_inventory(*docs)

    def test_impact_selection_propagates_sources_and_defaults_broad(self):
        from mm110_closure_inventory import impact_selection
        docs=inputs();manifest,trace=docs[0],docs[1]
        inert=impact_selection(manifest,trace,[{"target":"design:M0","material":False}])
        self.assertEqual([],inert["affected_modules"])
        self.assertFalse(inert["broad_coverage"])
        src=impact_selection(manifest,trace,[{"target":"source:swokowski-13","material":True}])
        self.assertTrue(src["affected_modules"])
        expected={m["module_id"] for m in manifest["modules"] if m["module_id"] in src["affected_modules"]}
        self.assertEqual(set(src["affected_modules"]),expected)
        self.assertIn("M1",src["affected_modules"])
        prereq=impact_selection(manifest,trace,[{"target":"design:M0","material":True}])
        self.assertIn("M0",prereq["affected_modules"])
        for m in manifest["modules"]:
            if "M0" in m.get("depends_on",[]):
                self.assertIn(m["module_id"],prereq["affected_modules"])
        broad=impact_selection(manifest,trace,[{"target":"unknown:path","material":True}])
        self.assertTrue(broad["broad_coverage"])
        self.assertEqual(broad["all_modules"],broad["affected_modules"])
        for bad in (None,[], [{"target":"source:swokowski-13"}], [{"target":"source:swokowski-13","material":"yes"}],
                    [{"target":"source:absent","material":True}]):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                impact_selection(manifest,trace,bad)

    def test_execution_selection_is_proportional_and_expands_on_unknown(self):
        from mm110_closure_inventory import execution_selection
        from mm110_acceptance_receipts import required_modules
        docs=inputs();manifest,trace=docs[0],docs[1]
        modules={m["module_id"]:m for m in manifest["modules"]}
        bounded=execution_selection(manifest,trace,[{"target":"design:M9","material":True}])
        self.assertEqual(bounded["affected_modules"],["M9"])
        self.assertFalse(bounded["broad_coverage"])
        self.assertTrue(bounded["requires_browser"])
        self.assertEqual(set(bounded["suites"]["contracts"]),
                         {n for n in required_modules(modules["M9"]) if not n.endswith("_browser")})
        self.assertEqual(set(bounded["suites"]["browser"]),
                         {n for n in required_modules(modules["M9"]) if n.endswith("_browser")})
        self.assertNotIn("test_f01_browser",bounded["suites"]["browser"])
        inert=execution_selection(manifest,trace,[{"target":"design:M0","material":False}])
        self.assertEqual((inert["affected_modules"],inert["suites"]["contracts"],inert["suites"]["browser"]),([],[],[]))
        self.assertTrue(inert["all_changes_inert"])
        broad=execution_selection(manifest,trace,[{"target":"unknown:path","material":True}])
        self.assertTrue(broad["broad_coverage"])
        self.assertEqual(broad["affected_modules"],sorted(modules))
        all_required={n for m in modules.values() for n in required_modules(m)}
        self.assertEqual(set(broad["suites"]["contracts"])|set(broad["suites"]["browser"]),all_required)
        self.assertTrue(broad["requires_browser"])
        with self.assertRaises(ValueError):execution_selection(manifest,trace,[])

    def test_missing_depth_not_false_acceptance(self):
        docs=inputs()
        docs[4][6]["families"]=[f for f in docs[4][6]["families"] if f["family"]!="F46"]
        r=closure_inventory(*docs)
        self.assertEqual(["F46"],r["depth_missing"])
        self.assertEqual(66,r["depth_records_present"])
        self.assertIsNone(r["accepted_curricular_units"])

    def test_invalid_scope_and_authority_fail_closed(self):
        for mutate in (
            lambda d:d[4][0]["families"].append(deepcopy(d[4][0]["families"][0])),
            lambda d:d[4][0]["families"][0].update(status="PASS"),
            lambda d:d[4][0].update(module_batch=["M9"]),
            lambda d:d[2].update(official_denominator=67),
            lambda d:d[3]["families"][0].update(certification_transfer=True),
            lambda d:d[1]["families"][0]["assessment"].update(academic="PASS"),
            lambda d:d[2]["scope_questions"][0].update(status="PASS"),
        ):
            docs=inputs();mutate(docs)
            with self.subTest(mutate=mutate),self.assertRaises(ValueError):
                closure_inventory(*docs)

    def test_depth_requires_exact_marker_and_successful_method(self):
        docs=inputs()
        sha="a"*40
        ident,marker=DEPTH_BROWSER_SPECS["F43"]
        end=ident.rsplit(".",1)[1]+" ("+ident+") ... ok"
        receipt={"checkout":sha,"suite":"browser","authority":"RAW_TEST_OBSERVATIONS_NO_PASS",
                 "planned_tests":[ident],"tests":{ident:"OK"},"tests_run":1,"suite_success":True}
        def row(log,receipt=receipt):
            result=project_depth_receipts(docs[4],receipt,sha,log)
            self.assertIsNone(result["accepted_curricular_units"])
            self.assertEqual("NONE",result["families"][42]["gate_authority"])
            return result["families"][42]["observation"]
        self.assertEqual("EXACT_MARKER_AND_TEST_OBSERVED",row("2026-12-03T17:17:40.7211521Z "+marker+"\n"+end))
        for log in (end,marker+"\n"+marker+"\n"+end,end+"\n"+marker,
                    marker+"\ntest_other (test_other_browser.Other.test_other) ... ok\n"+end,
                    marker+" suffix\n"+end):
            self.assertEqual("OPEN",row(log))
        self.assertEqual("OPEN",row(marker+"\n"+end,{**receipt,"tests":{ident:"FAIL"},"suite_success":False}))
        with self.assertRaises(ValueError):row(marker+"\n"+end,{**receipt,"checkout":"b"*40})

    def test_depth_shared_marker_and_no_inference_from_suite(self):
        docs=inputs()
        sha="a"*40
        ident,marker=DEPTH_BROWSER_SPECS["F06"]
        self.assertEqual((ident,marker),DEPTH_BROWSER_SPECS["F07"])
        receipt={"checkout":sha,"suite":"browser","authority":"RAW_TEST_OBSERVATIONS_NO_PASS",
                 "planned_tests":[ident],"tests":{ident:"OK"},"tests_run":1,"suite_success":True}
        result=project_depth_receipts(docs[4],receipt,sha,marker+"\n"+ident.rsplit(".",1)[1]+" ("+ident+") ... ok")
        self.assertEqual(2,result["observations"]["EXACT_MARKER_AND_TEST_OBSERVED"])
        self.assertEqual(2,result["historical_pending_observed"])
        self.assertEqual("NOT_CLAIMED",result["families"][0]["observation"])
        self.assertEqual("OPEN",result["families"][42]["observation"])
        self.assertEqual(len(DEPTH_BROWSER_SPECS),result["claims_total"])

    def test_p17_extension_receipts_separate_from_historical_claims(self):
        from mm110_closure_inventory import DEPTH_EXTENSION_SPECS
        docs=inputs()
        sha="a"*40
        specs=DEPTH_EXTENSION_SPECS
        self.assertEqual(43,len(specs))
        self.assertEqual(43,len({m for _,_,m in specs.values()}))
        self.assertEqual({"F01","F02","F03","F04","F05","F08","F09","F11","F13","F14","F15","F20","F22","F23","F24","F27","F30","F65","F29","F33","F36","F37","F39","F52","F53","F56","F57","F59","F60","F62","F32","F41","F42","F61","F63","F67"},{f for f,_,_ in specs.values()}-set(DEPTH_BROWSER_SPECS))
        by_method={}
        for _,ident,marker in specs.values():
            by_method.setdefault(ident,[]).append(marker)
        for ident,marker in DEPTH_BROWSER_SPECS.values():
            if marker not in by_method.setdefault(ident,[]):
                by_method[ident].append(marker)
        def end(ident):return ident.rsplit(".",1)[1]+" ("+ident+") ... ok"
        log="\n".join(line for ident,markers in by_method.items() for line in [*markers,end(ident)])
        receipt={"checkout":sha,"suite":"browser","authority":"RAW_TEST_OBSERVATIONS_NO_PASS",
                 "planned_tests":list(by_method),"tests":{i:"OK" for i in by_method},
                 "tests_run":len(by_method),"suite_success":True}
        def project(raw=log,rec=receipt):
            r=project_depth_receipts(docs[4],rec,sha,raw)
            self.assertEqual(31,r["claims_total"])
            self.assertEqual(43,r["extension_claims_total"])
            self.assertIsNone(r["accepted_curricular_units"])
            self.assertTrue(all(e["gate_authority"]=="NONE" for e in r["extensions"]))
            return r
        r=project()
        self.assertEqual(31,r["observations"]["EXACT_MARKER_AND_TEST_OBSERVED"])
        self.assertEqual(43,r["extension_observations"]["EXACT_MARKER_AND_TEST_OBSERVED"])
        self.assertEqual(67,r["families_with_exact_depth_observation"])
        self.assertEqual(0,len(r["families_without_exact_depth_observation"]))
        self.assertEqual("NOT_CLAIMED",r["families"][64]["observation"])
        self.assertEqual("EXACT_MARKER_AND_TEST_OBSERVED",r["families"][64]["extension_observations"][0]["observation"])
        self.assertEqual([],r["families_without_exact_depth_observation"])
        prior_log=log
        for claim,(family,method,token) in specs.items():
            if not claim.startswith(("M5-","M6-","M8-","M9-")):
                continue
            prior_log=prior_log.replace(token,"")
            for altered in ("",token+"\n"+token):
                reduced=project(log.replace(token,altered))
                self.assertEqual(66,reduced["families_with_exact_depth_observation"])
                self.assertIn(family,reduced["families_without_exact_depth_observation"])
        _,_,f01_marker=specs["P15.6-F01"]
        _,_,f02_marker=specs["M1-F02"]
        for altered in ("",f02_marker+"\n"+f02_marker):
            before=project(prior_log.replace(f02_marker,altered))
            self.assertEqual(49,before["families_with_exact_depth_observation"])
            self.assertIn("F02",before["families_without_exact_depth_observation"])
        prior=project(prior_log.replace(f01_marker,"").replace(f02_marker,""))
        self.assertEqual(48,prior["families_with_exact_depth_observation"])
        self.assertIn("F01",prior["families_without_exact_depth_observation"])
        f,ident,marker=specs["P16.10-F67"]
        for mutant in (log.replace(marker,""),log.replace(marker,marker+"\n"+marker),
                       log.replace(marker,marker+" suffix"),
                       log.replace(marker,"")+"\n"+marker,
                       log.replace(marker,"").replace(end(next(i for i in by_method if i!=ident)),
                           marker+"\n"+end(next(i for i in by_method if i!=ident)),1)):
            r=project(mutant)
            self.assertEqual(1,r["extension_observations"]["OPEN"])
            self.assertIn(f,r["families_without_exact_depth_observation"])
            self.assertEqual(31,r["observations"]["EXACT_MARKER_AND_TEST_OBSERVED"])
        r=project(log,{**receipt,"suite_success":False})
        self.assertEqual(43,r["extension_observations"]["OPEN"])
        self.assertEqual(0,r["families_with_exact_depth_observation"])
        with self.assertRaises(ValueError):project(log,{**receipt,"checkout":"b"*40})
        print("MM110_P17_DEPTH_RECEIPT_CONTRACT 31 historical + 43 extension claims; 67 distinct families; fail-closed synthetic fixtures only",flush=True)

    def test_reviewer_navigation_packet_all_families(self):
        r=review_packet(*review_inputs())
        self.assertEqual(67,r["registered_families"])
        self.assertEqual(1395,r["registered_variants"])
        self.assertEqual(274,r["diagnostic_items"])
        self.assertEqual(137,r["diagnostic_components"])
        self.assertEqual(276,r["support_links"])
        self.assertEqual(162,r["scenarios"])
        self.assertIsNone(r["accepted_curricular_units"])
        self.assertIsNone(r["approved_competency_denominator"])
        self.assertTrue(all(f["gate_authority"]=="NONE" and f["acceptance"]=="UNKNOWN" for f in r["families"]))
        f43=next(f for f in r["families"] if f["family"]=="F43")
        self.assertIn("m6-f43-t-5",f43["registered_items_by_role"]["TRANSFER"])
        self.assertIn("C5-CURRENT",f43["scope_questions"])
        def keys(obj):
            if isinstance(obj,dict):
                return set(obj).union(*(keys(v) for v in obj.values()))
            if isinstance(obj,list):return set().union(*(keys(v) for v in obj))
            return set()
        self.assertFalse(keys(r)&{"expected","correct_reason","solution","answer","expr","args","feedback","stimulus"})
        r["checkout"]=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        print("STEM_UNI_REVIEW_NAVIGATION "+json.dumps({k:v for k,v in r.items() if k!="families"},ensure_ascii=False),flush=True)

    def test_active_review_packet_partitions_real_runtime(self):
        from mm110_closure_inventory import native_active_review_packet
        r=native_active_review_packet()
        self.assertEqual("RUNTIME_REVIEW_NAVIGATION_ONLY_NO_PASS",r["authority"])
        # Preserve the core census; P19 is a distinct runtime cohort, not a sum of competencies.
        x=r["expansion_runtime"]
        self.assertEqual("EXPANSION_RUNTIME_INVENTORY_ONLY_NO_PASS",x["authority"])
        self.assertEqual("ADOPTED_PLATFORM_ONLY_NOT_OFFICIAL",x["scope"])
        self.assertEqual({"NUEVO_ALCANCE":6,"ENRIQUECIMIENTO":1},x["scope_classifications"])
        self.assertEqual((7,90,56,34,42,14,7,14),tuple(x[k] for k in (
            "registered_families","registered_route","active_route","retired_route",
            "active_autonomous_route_candidates","active_transfer_candidates","independent_exam","formative_only")))
        self.assertTrue(all(x[k] is None for k in ("accepted_curricular_units","approved_competency_denominator","official_denominator")))
        for row in x["families"]:
            self.assertEqual("UNKNOWN",row["acceptance"])
            self.assertEqual("NONE",row["gate_authority"])
            self.assertEqual({"A":1,"B":1,"C1":2,"C2":2,"T":2},{s:len(ids) for s,ids in row["active_route_ids_by_stage"].items()})
            self.assertEqual(1,len(row["exam_ids"]))
            self.assertEqual(2,len(row["formative_only_ids"]))
        c=r["runtime_counts"]
        self.assertEqual((67,1395,1284,111,232,267),
                         tuple(c[k] for k in ("families","registered","active","retired","active_exam","autonomous_candidates")))
        self.assertEqual(0,c.get("FEWER_THAN_THREE_AUTONOMOUS_CANDIDATES",0))
        self.assertEqual(67,sum(m["families"] for m in r["module_runtime_counts"].values()))
        self.assertEqual(1284,sum(m["active"] for m in r["module_runtime_counts"].values()))
        # Guided transfer inventory is independent of the bibliographic receipt count.
        self.assertEqual(18,r["transfer_counts"]["channels"]["GUIDED_ASSISTED"])
        self.assertTrue(all(f["acceptance"]=="UNKNOWN" and f["gate_authority"]=="NONE" for f in r["families"]))
        for f in r["families"]:
            active=f["active_items_by_role"];retired=f["retired_items_by_role"]
            for role,ids in f["registered_items_by_role"].items():
                self.assertEqual(set(ids),set(active[role])|set(retired[role]))
                self.assertFalse(set(active[role])&set(retired[role]))
            self.assertEqual(set(active["TRANSFER"]),set(f["transfer_channels"]))
            self.assertEqual(set(f["autonomous_candidate_ids"]),{i for i,c in f["transfer_channels"].items() if c.endswith("AUTONOMOUS_CANDIDATE")})
        by_family={f["family"]:f for f in r["families"]}
        f21=by_family["F21"]
        self.assertIn("m3-f21-t-5",f21["autonomous_candidate_ids"])
        self.assertIn("m3-f21-t-2",f21["retired_items_by_role"]["TRANSFER"])
        self.assertNotIn("m3-f21-t-2",f21["autonomous_candidate_ids"])
        f43=by_family["F43"]
        self.assertEqual(
            {"m6-f43-t-3","m6-f43-t-4","m6-f43-t-5","m6-f43-t-6","m6-f43-t-7"},
            set(f43["autonomous_candidate_ids"]),
        )
        self.assertEqual({"line_points":2,"line_cuts":1},by_family["F33"]["autonomous_operation_tags"])
        self.assertNotIn("SINGLE_OR_NO_OPERATION_TAG",by_family["F33"]["review_signals"])
        self.assertEqual({"intersection":1,"related_line":1,"relation":1},by_family["F34"]["autonomous_operation_tags"])
        self.assertEqual({"member":1,"locate":1,"reflect":1},by_family["F29"]["autonomous_operation_tags"])
        self.assertEqual({"rate":1,"extrema":1,"local_extremum":1},by_family["F40"]["autonomous_operation_tags"])
        self.assertEqual({"preimage":1,"evaluate":1,"shift_evaluate":1},by_family["F37"]["autonomous_operation_tags"])
        self.assertEqual({"candidates":1,"residue":1,"multiplicity":1},by_family["F46"]["autonomous_operation_tags"])
        self.assertEqual({"end":2,"constant":1},by_family["F45"]["autonomous_operation_tags"])
        self.assertEqual({"cost":1,"area":2},by_family["F51"]["autonomous_operation_tags"])
        self.assertEqual({"quad_domain":1,"sqrt_domain":1,"reciprocal_domain":1},by_family["F54"]["autonomous_operation_tags"])
        self.assertEqual({"inject_quad":2,"inject_mobius":1},by_family["F55"]["autonomous_operation_tags"])
        for family in ("F58","F65"):
            self.assertEqual(4,len(by_family[family]["autonomous_candidate_ids"]))
            self.assertGreaterEqual(len(by_family[family]["autonomous_operation_tags"]),2)
            self.assertNotIn("SINGLE_OR_NO_OPERATION_TAG",by_family[family]["review_signals"])
        self.assertIn("m9-f66-t-6",by_family["F66"]["autonomous_candidate_ids"])
        for family in ("F10","F11","F12"):
            self.assertEqual(5,len(by_family[family]["autonomous_candidate_ids"]))
        self.assertEqual({"radical_value","radical_domain"},set(by_family["F12"]["autonomous_operation_tags"]))
        f56=next(f for f in r["families"] if f["family"]=="F56")
        self.assertEqual({"m8-f56-t-3","m8-f56-t-4","m8-f56-t-5","m8-f56-t-6"},set(f56["autonomous_candidate_ids"]))
        self.assertEqual({"m8-f56-t-1","m8-f56-t-2"},set(f56["retired_items_by_role"]["TRANSFER"]))
        # Counts by actual delivery channel, not only ordinary bank T records.
        # Distinct mathematical cases do not change a single runtime operation tag.
        focus={
            "F07": (["m1-f07-reserve-t-"+str(n) for n in range(1,12)], "division", "VERBAL"),
            "F10": (["m2-f10-t-"+s for s in ("1","2","recovery","1-reserve","2-reserve")], "f10", "VERBAL"),
            "F11": (["m2-f11-t-"+s for s in ("1","2","recovery","1-reserve","2-reserve")], "f11", "VERBAL"),
            "F20": (["m3-f20-t-"+str(n) for n in range(1,6)], "f20", "VERBAL"),
            "F23": (["m4-f23-t-"+str(n) for n in range(1,6)], "affine_inequality", "VERBAL"),
        }
        for family,(ids,operation,representation) in focus.items():
            with self.subTest(family=family):
                row=by_family[family]
                self.assertEqual(set(ids),set(row["autonomous_candidate_ids"]))
                self.assertEqual({operation:len(ids)},row["autonomous_operation_tags"])
                self.assertEqual({representation:len(ids)},row["autonomous_representation_tags"])
                self.assertIn("SINGLE_OR_NO_OPERATION_TAG",row["review_signals"])
                self.assertEqual("UNKNOWN",row["acceptance"])
                self.assertEqual("NONE",row["gate_authority"])
                channel="RESERVED_AUTONOMOUS_CANDIDATE" if family=="F07" else "ROUTE_AUTONOMOUS_CANDIDATE"
                self.assertTrue(all(row["transfer_channels"][i]==channel for i in ids))
        self.assertEqual({"m1-f07-t-5","m1-f07-t-v2","m1-f07-t-v3"},
                         {i for i,channel in by_family["F07"]["transfer_channels"].items() if channel=="GUIDED_ASSISTED"})
        self.assertEqual({"construct_inverse":3,"construct_inverse_relation":1},f56["autonomous_operation_tags"])
        self.assertEqual({"GRAPHICAL":4},f56["autonomous_representation_tags"])
        self.assertNotIn("SINGLE_OR_NO_OPERATION_TAG",f56["review_signals"])
        self.assertTrue(all(f56["transfer_channels"][i]=="ROUTE_AUTONOMOUS_CANDIDATE" for i in f56["autonomous_candidate_ids"]))
        self.assertEqual(35,sum(len(v[0]) for v in focus.values())+len(f56["autonomous_candidate_ids"]))
        def keys(obj):
            if isinstance(obj,dict):return set(obj).union(*(keys(v) for v in obj.values()))
            if isinstance(obj,list):return set().union(*(keys(v) for v in obj))
            return set()
        self.assertFalse(keys(r)&{"expected","correct_reason","solution","answer","expr","args","feedback","stimulus"})
        r["checkout"]=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        print("STEM_UNI_RUNTIME_REVIEW "+json.dumps({k:v for k,v in r.items() if k!="families"},ensure_ascii=False),flush=True)

    def test_expansion_runtime_projection_rejects_channel_and_partition_drift(self):
        from mm110_closure_inventory import expansion_runtime_inventory
        from mm110_expansion_foundations import design,REVISION,CASES
        from mm110_expansion_route import BANK,ACTIVE_BANK,RETIRED
        from mm110_expansion_exam import BANK as EXAMS
        good=expansion_runtime_inventory(design(),REVISION,BANK,ACTIVE_BANK,RETIRED,EXAMS,CASES)
        self.assertEqual(REVISION,good["design_revision"])
        # Preserve the valid historical partition; reject missing active IDs,
        # channel overlap, changed payload and incorrect family ownership.
        invalid=(
            (BANK,ACTIVE_BANK[:-1],RETIRED,EXAMS,CASES),
            (BANK,ACTIVE_BANK,RETIRED,EXAMS+(dict(EXAMS[0],id=BANK[0]["id"]),),CASES),
            (BANK,(dict(ACTIVE_BANK[0],stage="E"),)+ACTIVE_BANK[1:],RETIRED,EXAMS,CASES),
            (BANK,ACTIVE_BANK,RETIRED,EXAMS,(dict(CASES[0],family="P19-C9"),)+CASES[1:]),
        )
        for args in invalid:
            with self.assertRaises(ValueError):
                expansion_runtime_inventory(design(),REVISION,*args)

    def test_active_review_packet_rejects_runtime_drift(self):
        from mm110_closure_inventory import active_review_packet
        from mm110_transfer_inventory import banks,RESERVED
        from mm110_f01_session import ALL_TRANSFER
        runtime=list(banks())
        for mutate in (
            lambda d:d[9][1].pop(),
            lambda d:d[9][1].append(deepcopy(d[9][1][0])),
            lambda d:next(i for i in d[9][1] if i["id"]=="m9-f60-t-3").update(stage="E"),
        ):
            broken=deepcopy(runtime);mutate(broken)
            with self.subTest(mutate=mutate),self.assertRaises(ValueError):
                active_review_packet(*review_inputs(),broken,set(ALL_TRANSFER),{i["id"] for i in RESERVED})

    def test_reviewer_navigation_rejects_cross_family_drift(self):
        for mutate in (
            lambda d:d[5]["groups"][0].update(objective="mm110-f02"),
            lambda d:d[6]["targets"][0].update(module_id="M9"),
            lambda d:d[7]["supplements"][0].update(objective="mm110-f67"),
            lambda d:d[0]["activities"][0].update(oracle_id="foreign"),
            lambda d:d[0]["sources"][1].update(inspected_pages=[]),
            lambda d:d[0]["activities"][0]["variants"].append(deepcopy(d[0]["activities"][0]["variants"][0])),
            lambda d:d[5]["groups"][1]["components"][0]["items"][0].update(id=d[5]["groups"][0]["components"][0]["items"][0]["id"]),
            lambda d:d[1]["modules"][0].update(approved_sha256="unverified"),
        ):
            docs=review_inputs();mutate(docs)
            with self.subTest(mutate=mutate),self.assertRaises(ValueError):
                review_packet(*docs)

    def test_p182_evidence_review_keeps_human_review_independent(self):
        from mm110_closure_inventory import native_active_review_packet,attach_review_evidence,DEPTH_EXTENSION_SPECS
        from mm110_acceptance_receipts import required_modules,lab_test_method,INTEGRATED_ROUTE_TEST,INTEGRATED_ROUTE_MARKER
        sha="a"*40
        packet=native_active_review_packet()
        packet["checkout"]=sha
        manifest,_,scope,lab,depths=inputs()
        names={n for m in manifest["modules"] for n in required_modules(m)}
        prefix="test_mm110_family_lab_browser.FamilyLabBrowser."
        labs={prefix+lab_test_method(s) for f in lab["families"] for s in f["scenario_ids"]}
        markers={}
        for ident,marker in list(DEPTH_BROWSER_SPECS.values())+[(i,m) for _,i,m in DEPTH_EXTENSION_SPECS.values()]:
            markers.setdefault(ident,set()).add(marker)
        def end(i):return i.rsplit(".",1)[1]+" ("+i+") ... ok"
        def receipt(suite,ids):
            return {"checkout":sha,"suite":suite,"authority":"RAW_TEST_OBSERVATIONS_NO_PASS",
                    "planned_tests":sorted(ids),"tests":dict.fromkeys(ids,"OK"),"tests_run":len(ids),"suite_success":True}
        contracts=receipt("contracts",{n+".Fixture.test_case" for n in names if not n.endswith("_browser")}|{INTEGRATED_ROUTE_TEST})
        browser=receipt("browser",{n+".Fixture.test_case" for n in names if n.endswith("_browser") and n!="test_mm110_family_lab_browser"}|labs|set(markers))
        cl=INTEGRATED_ROUTE_MARKER+"\n"+end(INTEGRATED_ROUTE_TEST)
        bl="\n".join(line for ident,ms in sorted(markers.items()) for line in [*sorted(ms),end(ident)])
        def run(p=packet,rs=None,c=cl,b=bl):
            return attach_review_evidence(p,manifest,scope,lab,depths,rs if rs is not None else [contracts,browser],sha,c,b)
        full=run()
        self.assertEqual("EVIDENCE_REVIEW_NAVIGATION_ONLY_NO_PASS",full["authority"])
        self.assertEqual({"contracts":"COMPLETE","browser":"COMPLETE"},full["suite_observations"])
        self.assertEqual(162,full["lab_observations"]["scenarios_observed_ok"])
        self.assertEqual(67,full["depth_observations"]["families_with_exact_depth_observation"])
        self.assertEqual(67,full["integrated_route"]["local_families_observed"])
        self.assertEqual(3,len(full["scope_review"]))
        self.assertTrue(all(len(v)==67 for v in full["human_review_queue"].values()))
        self.assertTrue(all(r["acceptance"]=="UNKNOWN" and r["gate_authority"]=="NONE" for r in full["families"]))
        self.assertIsNone(full["accepted_curricular_units"])
        self.assertNotIn("technical_observations",packet["families"][0])
        partial=deepcopy(browser)
        partial["tests"].pop(next(iter(labs)))
        partial["suite_success"]=False
        r=run(rs=[contracts,partial],c="")
        self.assertEqual("OPEN",r["suite_observations"]["browser"])
        self.assertEqual("OPEN",r["integrated_route"]["observation"])
        self.assertFalse(r["lab_observations"]["browser_receipt_complete"])
        self.assertEqual(161,r["lab_observations"]["scenarios_observed_ok"])
        self.assertEqual(0,r["depth_observations"]["families_with_exact_depth_observation"])
        self.assertEqual(full["human_review_queue"],r["human_review_queue"])
        with self.assertRaises(ValueError):run(rs=[contracts])
        with self.assertRaises(ValueError):run(rs=[contracts,{**browser,"checkout":"b"*40}])
        for mutate in (lambda p:p.update(checkout="b"*40),
                       lambda p:p["families"][0].update(module_id="M9"),
                       lambda p:p["families"][0].update(acceptance="PASS"),
                       lambda p:p["families"][0]["scenario_ids"].pop()):
            p=deepcopy(packet);mutate(p)
            with self.assertRaises(ValueError):run(p=p)
        print("MM110_P182_EVIDENCE_REVIEW 67 human review queues; exact receipt join; partial evidence stays open; no gate promotion",flush=True)


class DiagnosticComponentBindingTests(unittest.TestCase):
    def test_exact_family_oracle_and_probe_binding(self):
        from mm110_closure_inventory import diagnostic_component_binding
        row={"family":"F15","objective_id":"mm110-f15",
             "diagnostic_oracle_id":"mm110-direct-foundation-exact",
             "diagnostic_components":[{"component_id":"zero","probe_ids":["p1","p2"]}]}
        group={"id":"F15","objective":"mm110-f15",
               "components":[{"id":"zero","items":[{"id":"p1"},{"id":"p2"}]}]}
        source='DIAGNOSTIC_ORACLE_ID="mm110-direct-foundation-exact" MM110_DIRECT_PROBES.json GROUPS def exact('
        self.assertTrue(diagnostic_component_binding(row,group,source))
        for field,value in (("id","F16"),("objective","mm110-f16"),
                            ("components",[{"id":"zero","items":[{"id":"p1"},{"id":"p1"}]}])):
            bad=deepcopy(group);bad[field]=value
            self.assertFalse(diagnostic_component_binding(row,bad,source))
        self.assertFalse(diagnostic_component_binding(row,group,source.replace("GROUPS","")))
        wrong=deepcopy(row);wrong["diagnostic_oracle_id"]="other"
        self.assertFalse(diagnostic_component_binding(wrong,group,source))


class DependencyFingerprintTests(unittest.TestCase):
    def test_current_packet_has_67_unique_families_and_separate_pins(self):
        packet=native_active_review_packet()
        deps=packet["dependency_fingerprints"]
        self.assertEqual("stem-05-dependency-fingerprint/v2",deps["schema"])
        self.assertEqual(67,len(deps["families"]))
        self.assertEqual(67,len({f["objective_id"] for f in deps["families"]}))
        self.assertEqual(packet["checkout"],deps["head"]["checkout_sha"])
        self.assertRegex(deps["baseline"]["last_verified_checkpoint_sha"],r"^[0-9a-f]{40}$")
        self.assertRegex(deps["candidate"]["checkout_sha"],r"^[0-9a-f]{40}$")
        self.assertRegex(deps["shared_fingerprint_sha256"],r"^[0-9a-f]{64}$")
        self.assertIn("python_version",deps["environment"])
        self.assertIn("runner_os",deps["environment"])
        self.assertTrue(all(re.fullmatch(r"[0-9a-f]{64}",f["fingerprint_sha256"])
                            for f in deps["families"]))
        self.assertIsInstance(deps["graph_complete"],bool)
        if deps["graph_complete"]:
            comparison=compare_dependency_fingerprints(deps,deps)
            self.assertTrue(comparison["complete"],comparison.get("reason"))
            self.assertEqual([],comparison["invalidated_objectives"])
        self.assertIn("missing",deps["families"][0])
        required_refs={"contract","oracle","fixtures","components","route","design",
                       "lab","math_adapter","probe","support","guide","source","prerequisites"}
        for family in deps["families"]:
            refs=family["dependency_refs"]
            self.assertEqual(required_refs,set(refs))
            self.assertRegex(family["environment_fingerprint_sha256"],r"^[0-9a-f]{64}$")
            self.assertTrue(refs["contract"]["implementation_files"])
            self.assertTrue(refs["lab"]["analytical_modules"])
            self.assertTrue(refs["lab"]["analytical_oracle_files"])
            self.assertTrue(refs["lab"]["applicability"]["course_oracle_id"])
            self.assertTrue(refs["lab"]["applicability"]["scenario_test"])
            self.assertIsInstance(refs["math_adapter"]["files"],list)
            self.assertIsInstance(refs["math_adapter"]["equivalence_test_files"],list)
            self.assertTrue(refs["math_adapter"]["oracle_files"])
            self.assertTrue(refs["math_adapter"]["oracle_equivalence_test_files"])
            self.assertTrue(refs["math_adapter"]["receipt_projection_files"])
            self.assertTrue(refs["math_adapter"]["receipt_projection_test_files"])
            self.assertIsInstance(refs["math_adapter"]["scope_files"],list)
            self.assertEqual("mm110_acceptance_receipts.project_amsmath",
                             refs["math_adapter"]["projection_function"])
            self.assertTrue(refs["oracle"]["files"])
            self.assertTrue(refs["fixtures"]["files"])
            self.assertTrue(refs["components"]["files"])
            self.assertTrue(refs["route"]["files"])
        for objective in ("mm110-f03","mm110-f04","mm110-f05","mm110-f06","mm110-f07"):
            family=next(row for row in deps["families"] if row["objective_id"]==objective)
            route_paths={ref["path"] for ref in family["dependency_refs"]["route"]["files"]}
            self.assertIn("sistema-maestro/scripts/mm110_m1_http.py",route_paths,objective)
            self.assertTrue(refs["design"]["files"])
            self.assertTrue(refs["source"]["source_refs"])
            self.assertTrue(refs["lab"]["family_sha256"])
            self.assertTrue(refs["lab"]["scenario_ids"])
            self.assertTrue(refs["probe"]["group_sha256"])
        lab_modules={ref["path"] for family in deps["families"]
                     for ref in family["dependency_refs"]["lab"]["analytical_modules"]}
        lab_tests={ref["path"] for family in deps["families"]
                   for ref in family["dependency_refs"]["lab"]["analytical_oracle_files"]}
        self.assertTrue(any(path.endswith("mm110_lab_algebra.py") for path in lab_modules),lab_modules)
        self.assertTrue(any(path.endswith("test_mm110_lab_algebra.py") for path in lab_tests),lab_tests)
        math_oracle={ref["path"] for family in deps["families"]
                     for ref in family["dependency_refs"]["math_adapter"]["oracle_files"]}
        math_oracle_tests={ref["path"] for family in deps["families"]
                           for ref in family["dependency_refs"]["math_adapter"]["oracle_equivalence_test_files"]}
        projection_tests={ref["path"] for family in deps["families"]
                          for ref in family["dependency_refs"]["math_adapter"]["receipt_projection_test_files"]}
        self.assertTrue(any(path.endswith("mm110_expansion_oracle.py") for path in math_oracle),math_oracle)
        self.assertTrue(any(path.endswith("test_mm110_expansion_oracle.py") for path in math_oracle_tests),math_oracle_tests)
        self.assertTrue(any(path.endswith("test_uni_amsmath.py") for path in projection_tests),projection_tests)
        independent=[ref["path"] for family in deps["families"]
                     for ref in family["dependency_refs"]["oracle"]["independent_test_files"]]
        self.assertTrue(any(path.endswith("test_mm110_f01_oracle_independent.py")
                            for path in independent),independent)
        f01=next(f for f in deps["families"] if f["objective_id"]=="mm110-f01")
        module_paths=[ref["path"] for ref in f01["dependency_refs"]["contract"]["implementation_files"]]
        self.assertTrue(any(path.endswith("mm110_f01_activities.py") for path in module_paths),module_paths)
        print("STEM05_DEPENDENCY_PACKET "+json.dumps({
            "graph_complete":deps["graph_complete"],
            "complete_families":sum(f["complete"] for f in deps["families"]),
            "missing_shared":deps["shared_missing"]},ensure_ascii=False),flush=True)

    def test_material_change_invalidates_only_family_and_transitive_dependents(self):
        baseline={"schema":"stem-05-dependency-fingerprint/v1","graph_complete":True,
                  "families":[
                    {"objective_id":"F01","family":"A","fingerprint_sha256":"a"*64,"prerequisite_ids":[],"complete":True},
                    {"objective_id":"F02","family":"B","fingerprint_sha256":"b"*64,"prerequisite_ids":["F01"],"complete":True},
                    {"objective_id":"F03","family":"C","fingerprint_sha256":"c"*64,"prerequisite_ids":[],"complete":True}]}
        for i in range(4,68):
            baseline["families"].append({"objective_id":f"F{i:02d}","family":f"F{i:02d}",
                                         "fingerprint_sha256":f"{i:064x}","prerequisite_ids":[],"complete":True})
        candidate=deepcopy(baseline)
        candidate["families"][0]["fingerprint_sha256"]="d"*64
        result=compare_dependency_fingerprints(baseline,candidate)
        by_id={x["objective_id"]:x["impact"] for x in result["family_impacts"]}
        self.assertTrue(result["complete"])
        expected={row["objective_id"]:"UNCHANGED" for row in baseline["families"]}
        expected.update({"F01":"INVALIDATED","F02":"INVALIDATED","F03":"UNCHANGED"})
        self.assertEqual(expected,by_id)

    def test_unrelated_material_change_preserves_independent_family(self):
        baseline={"schema":"stem-05-dependency-fingerprint/v1","graph_complete":True,
                  "families":[
                    {"objective_id":"F01","family":"A","fingerprint_sha256":"a"*64,"prerequisite_ids":[],"complete":True},
                    {"objective_id":"F02","family":"B","fingerprint_sha256":"b"*64,"prerequisite_ids":["F01"],"complete":True},
                    {"objective_id":"F03","family":"C","fingerprint_sha256":"c"*64,"prerequisite_ids":[],"complete":True}]}
        for i in range(4,68):
            baseline["families"].append({"objective_id":f"F{i:02d}","family":f"F{i:02d}",
                                         "fingerprint_sha256":f"{i:064x}","prerequisite_ids":[],"complete":True})
        candidate=deepcopy(baseline)
        candidate["families"][2]["fingerprint_sha256"]="e"*64
        result=compare_dependency_fingerprints(baseline,candidate)
        by_id={x["objective_id"]:x["impact"] for x in result["family_impacts"]}
        expected={row["objective_id"]:"UNCHANGED" for row in baseline["families"]}
        expected.update({"F01":"UNCHANGED","F02":"UNCHANGED","F03":"INVALIDATED"})
        self.assertEqual(expected,by_id)

    def test_incomplete_graph_fails_closed_for_selective_reuse(self):
        baseline={"schema":"stem-05-dependency-fingerprint/v1","graph_complete":False,"families":[]}
        candidate={"schema":"stem-05-dependency-fingerprint/v1","graph_complete":True,"families":[]}
        result=compare_dependency_fingerprints(baseline,candidate)
        self.assertFalse(result["complete"])
        self.assertEqual("UNKNOWN",result["status"])
        self.assertEqual([],result["family_impacts"])



    def test_typed_oracle_and_component_references_are_required_for_comparison(self):
        packet=native_active_review_packet()
        baseline=deepcopy(packet["dependency_fingerprints"])
        candidate=deepcopy(packet["dependency_fingerprints"])
        candidate["families"][0]["dependency_refs"]["oracle"]["files"]=[]
        result=compare_dependency_fingerprints(baseline,candidate)
        self.assertFalse(result["complete"])
        self.assertEqual("UNKNOWN",result["status"])
        candidate=deepcopy(packet["dependency_fingerprints"])
        candidate["families"][0]["dependency_refs"]["components"]["files"]=[]
        result=compare_dependency_fingerprints(baseline,candidate)
        self.assertFalse(result["complete"])
        self.assertEqual("UNKNOWN",result["status"])


class ModuleDependencyPropagationTests(unittest.TestCase):
    def test_module_dependency_propagates_invalidation(self):
        baseline={"schema":"stem-05-dependency-fingerprint/v1","graph_complete":True,
                  "families":[
                    {"objective_id":"F01","family":"A","fingerprint_sha256":"a"*64,
                     "complete":True,"module_id":"M1","module_objective_ids":["F01"],
                     "module_dependencies":[],"prerequisite_ids":[]},
                    {"objective_id":"F02","family":"B","fingerprint_sha256":"b"*64,
                     "complete":True,"module_id":"M2","module_objective_ids":["F02"],
                     "module_dependencies":["M1"],"prerequisite_ids":[]},
                    {"objective_id":"F03","family":"C","fingerprint_sha256":"c"*64,
                     "complete":True,"module_id":"M3","module_objective_ids":["F03"],
                     "module_dependencies":[],"prerequisite_ids":[]}]}
        for i in range(4,68):
            baseline["families"].append({"objective_id":f"F{i:02d}","family":f"F{i:02d}",
                                         "fingerprint_sha256":f"{i:064x}","prerequisite_ids":[],"complete":True})
        candidate=deepcopy(baseline)
        candidate["families"][0]["fingerprint_sha256"]="d"*64
        result=compare_dependency_fingerprints(baseline,candidate)
        impacts={x["objective_id"]:x["impact"] for x in result["family_impacts"]}
        self.assertEqual("INVALIDATED",impacts["F01"])
        self.assertEqual("INVALIDATED",impacts["F02"])
        self.assertEqual("UNCHANGED",impacts["F03"])



class DependencyBoundaryTests(unittest.TestCase):
    def test_unknown_prerequisite_in_either_map_is_not_complete(self):
        from copy import deepcopy
        rows=[{"objective_id":f"F{i:02d}","family":f"F{i:02d}",
               "fingerprint_sha256":f"{i:064x}","prerequisite_ids":[],"complete":True}
              for i in range(1,68)]
        baseline={"schema":"stem-05-dependency-fingerprint/v1","graph_complete":True,"families":rows}
        for side in ("baseline","candidate"):
            with self.subTest(side=side):
                b,c=deepcopy(baseline),deepcopy(baseline)
                (b if side=="baseline" else c)["families"][0]["prerequisite_ids"]=["missing"]
                result=compare_dependency_fingerprints(b,c)
                self.assertFalse(result["complete"])
                self.assertEqual("UNKNOWN",result["status"])
                self.assertEqual([],result["family_impacts"])

    def test_changed_edges_invalidate_even_if_fingerprint_unchanged(self):
        from copy import deepcopy
        rows=[{"objective_id":f"F{i:02d}","family":f"F{i:02d}",
               "fingerprint_sha256":f"{i:064x}","prerequisite_ids":[],"complete":True}
              for i in range(1,68)]
        b={"schema":"stem-05-dependency-fingerprint/v1","graph_complete":True,"families":rows}
        c=deepcopy(b)
        c["families"][1]["prerequisite_ids"]=["F01"]
        c["families"][2]["prerequisite_ids"]=["F02"]
        result=compare_dependency_fingerprints(b,c)
        self.assertTrue(result["complete"])
        self.assertEqual(["F02","F03"],result["invalidated_objectives"])

    def test_shared_environment_change_invalidates_all(self):
        from copy import deepcopy
        rows=[{"objective_id":f"F{i:02d}","family":f"F{i:02d}",
               "fingerprint_sha256":f"{i:064x}","prerequisite_ids":[],"complete":True}
              for i in range(1,68)]
        b={"schema":"stem-05-dependency-fingerprint/v1","graph_complete":True,
           "environment":{"python_version":"a"},"families":rows}
        c=deepcopy(b)
        c["environment"]["python_version"]="b"
        result=compare_dependency_fingerprints(b,c)
        self.assertTrue(result["complete"])
        self.assertEqual(67,len(result["invalidated_objectives"]))

    def test_missing_module_target_in_baseline_is_unknown(self):
        from copy import deepcopy
        rows=[{"objective_id":f"F{i:02d}","family":f"F{i:02d}",
               "fingerprint_sha256":f"{i:064x}","prerequisite_ids":[],"complete":True}
              for i in range(1,68)]
        b={"schema":"stem-05-dependency-fingerprint/v1","graph_complete":True,"families":rows}
        c=deepcopy(b)
        b["families"][0]["module_dependencies"]=["missing"]
        self.assertEqual("UNKNOWN",compare_dependency_fingerprints(b,c)["status"])
