"""Native contract coverage of closure joins; no gate promotion."""
import json,sys,unittest,subprocess
from copy import deepcopy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_closure_inventory import closure_inventory,inputs,project_depth_receipts,DEPTH_BROWSER_SPECS,review_packet,review_inputs

class ClosureInventoryTests(unittest.TestCase):
    def test_current_closure_inventory(self):
        r=closure_inventory(*inputs())
        self.assertEqual(67,r["registered_families"])
        self.assertEqual(67,r["depth_records_present"])
        self.assertEqual([],r["depth_missing"])
        self.assertEqual(147,sum(len(f["lab_scenario_ids"]) for f in r["families"]))
        self.assertEqual(67,r["lab_review_required"])
        self.assertEqual(3,len(r["scope_questions_open"]))
        self.assertTrue(all(f["gate_authority"]=="NONE" and f["acceptance"]=="UNKNOWN" for f in r["families"]))
        self.assertIsNone(r["approved_competency_denominator"])
        self.assertIsNone(r["accepted_curricular_units"])
        self.assertIsNone(r["portfolio_denominator"])
        r["checkout"]=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
        print("STEM_UNI_CLOSURE "+json.dumps({k:v for k,v in r.items() if k!="families"},ensure_ascii=False),flush=True)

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

    def test_reviewer_navigation_packet_all_families(self):
        r=review_packet(*review_inputs())
        self.assertEqual(67,r["registered_families"])
        self.assertEqual(1286,r["registered_variants"])
        self.assertEqual(274,r["diagnostic_items"])
        self.assertEqual(137,r["diagnostic_components"])
        self.assertEqual(255,r["support_links"])
        self.assertEqual(147,r["scenarios"])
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
