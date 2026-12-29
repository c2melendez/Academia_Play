"""Fail-closed observation projection, independent of provider authenticity."""
import copy,io,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_acceptance_receipts import ReceiptResult,required_modules,project,project_lab,lab_test_method,SUITES,planned_ids,attach_dependency_fingerprints

class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.manifest=json.loads((ROOT/"docs/mm110/MM110_MANIFEST.json").read_text(encoding="utf8"))
        self.sha="a"*40
    def test_all_manifest_references_resolve(self):
        actual={p.stem for d in ("tests","pilot") for p in (ROOT/d).glob("test*.py")}
        for m in self.manifest["modules"]:
            self.assertFalse(set(required_modules(m))-actual,m["module_id"])
    def receipts(self):
        names={n for m in self.manifest["modules"] for n in required_modules(m)}
        receipts=[{"checkout":self.sha,"suite":"contracts","suite_success":True,
                   "tests":{n+".Fixture.test_case":"OK" for n in names if not n.endswith("_browser")}},
                  {"checkout":self.sha,"suite":"browser","suite_success":True,
                   "tests":{n+".Fixture.test_case":"OK" for n in names if n.endswith("_browser")}}]
        for receipt in receipts:
            receipt["authority"]="RAW_TEST_OBSERVATIONS_NO_PASS"
            receipt["planned_tests"]=sorted(receipt["tests"])
            receipt["tests_run"]=len(receipt["planned_tests"])
        return receipts
    def test_missing_and_adverse_never_close(self):
        receipts=self.receipts()
        rows=project(self.manifest,receipts,self.sha)["modules"]
        self.assertEqual(10,len(rows))
        self.assertTrue(all(r["observation"]=="ALL_REQUIRED_OBSERVED" and r["gate_authority"]=="NONE" for r in rows))
        self.assertTrue(all(r["observation"]=="OPEN" for r in project(self.manifest,receipts[:1],self.sha)["modules"]))
        receipts[0]["tests"]["test_mm110_guided_bridges.Fixture.test_case"]="SKIPPED"
        self.assertTrue(all(r["observation"]=="OPEN" for r in project(self.manifest,receipts,self.sha)["modules"]))
        with self.assertRaises(ValueError):project(self.manifest,receipts,"b"*40)
        with self.assertRaises(ValueError):project(self.manifest,receipts+receipts[:1],self.sha)
    def test_incomplete_and_inconsistent_receipts_never_close(self):
        for mutate in (
            lambda r: r[0]["tests"].pop(next(iter(r[0]["tests"]))),
            lambda r: r[0].update(tests_run=r[0]["tests_run"]+1),
            lambda r: r[0]["tests"].update({"test_unplanned.Fixture.test_extra":"OK"}),
        ):
            receipts=copy.deepcopy(self.receipts())
            mutate(receipts)
            self.assertTrue(all(row["observation"]=="OPEN" for row in project(self.manifest,receipts,self.sha)["modules"]))
        receipts=copy.deepcopy(self.receipts())
        ident=next(iter(receipts[0]["tests"]))
        receipts[0]["tests"][ident]="ERROR"
        module_name=ident.split(".")[0]
        rows=project(self.manifest,receipts,self.sha)["modules"]
        affected={row["module_id"] for row in rows if module_name in row["required_test_modules"]}
        self.assertTrue(affected)
        self.assertTrue(all(row["observation"]=="OPEN" for row in rows if row["module_id"] in affected))
        self.assertTrue(all(row["observation"]=="ALL_REQUIRED_OBSERVED" for row in rows if row["module_id"] not in affected))
        self.assertTrue(all(row["gate_authority"]=="NONE" for row in rows))
    def test_invalid_receipt_metadata_rejected(self):
        for mutate in (
            lambda r: r[0].pop("planned_tests"),
            lambda r: r[0]["planned_tests"].append(r[0]["planned_tests"][0]),
            lambda r: r[0].update(authority="PASS"),
            lambda r: r[0]["planned_tests"].append("test_f01_browser.Fixture.test_case"),
            lambda r: r[0]["tests"].update({next(iter(r[0]["tests"])):"PASS"}),
        ):
            receipts=copy.deepcopy(self.receipts())
            mutate(receipts)
            with self.assertRaises(ValueError):
                project(self.manifest,receipts,self.sha)
    def test_planned_inventory_before_runner_consumes_suite(self):
        class Fixture(unittest.TestCase):
            def test_one(self): pass
            def test_two(self): pass
        suite=unittest.defaultTestLoader.loadTestsFromTestCase(Fixture)
        planned=planned_ids(suite)
        self.assertEqual(2,len(planned))
        result=unittest.TextTestRunner(stream=io.StringIO(),resultclass=ReceiptResult).run(suite)
        self.assertEqual(set(planned),set(result.rows))
        self.assertEqual(2,result.testsRun)
    def test_subtest_failure_is_not_success(self):
        class Fixture(unittest.TestCase):
            def runTest(self):
                with self.subTest(value=1):self.assertEqual(1,2)
                with self.subTest(value=2):self.assertEqual(2,2)
        result=unittest.TextTestRunner(stream=io.StringIO(),resultclass=ReceiptResult).run(Fixture())
        self.assertFalse(result.wasSuccessful())
        self.assertEqual(["FAIL"],list(result.rows.values()))

    def test_lab_projection_core_and_supplement_observations(self):
        lab=json.loads((ROOT/"docs/mm110/MM110_LAB_APPLICABILITY.json").read_text(encoding="utf8"))
        prefix="test_mm110_family_lab_browser.FamilyLabBrowser."
        all_ids=[prefix+lab_test_method(s) for f in lab["families"] for s in f["scenario_ids"]]
        self.assertEqual(162,len(set(all_ids)))
        def browser(ids):
            return {"checkout":self.sha,"suite":"browser","authority":"RAW_TEST_OBSERVATIONS_NO_PASS",
                    "suite_success":True,"planned_tests":ids,"tests_run":len(ids),"tests":dict.fromkeys(ids,"OK")}
        core=[prefix+lab_test_method(f["family"]) for f in lab["families"]]
        partial=project_lab(lab,[browser(core)],self.sha)
        self.assertEqual(67,partial["scenarios_observed_ok"])
        full=project_lab(lab,[browser(all_ids)],self.sha)
        self.assertEqual(162,full["scenarios_observed_ok"])
        self.assertEqual(67,full["families_all_scenarios_observed_ok"])
        self.assertTrue(all(f["gate_authority"]=="NONE" and f["review_status"]=="REVIEW_REQUIRED" for f in full["families"]))
        failed=browser(all_ids)
        failed["tests"][all_ids[-1]]="FAIL"
        failed["suite_success"]=False
        open_result=project_lab(lab,[failed],self.sha)
        self.assertFalse(open_result["browser_receipt_complete"])
        self.assertEqual(161,open_result["scenarios_observed_ok"])
        self.assertEqual(66,open_result["families_all_scenarios_observed_ok"])
        with self.assertRaises(ValueError):project_lab(lab,[browser(all_ids)],"b"*40)
        duplicate=copy.deepcopy(lab)
        duplicate["families"][0]["scenario_ids"].append(duplicate["families"][0]["scenario_ids"][0])
        with self.assertRaises(ValueError):project_lab(duplicate,[browser(all_ids)],self.sha)
        with self.assertRaises(ValueError):project_lab(lab,[browser(all_ids+[prefix+"test_lab_F01_unknown"])],self.sha)

    def test_p18_integrated_route_exact_marker_and_receipt(self):
        from mm110_acceptance_receipts import project_integrated_route,INTEGRATED_ROUTE_TEST,INTEGRATED_ROUTE_MARKER
        ident,marker=INTEGRATED_ROUTE_TEST,INTEGRATED_ROUTE_MARKER
        end=ident.rsplit(".",1)[1]+" ("+ident+") ... ok"
        receipt={"checkout":self.sha,"suite":"contracts","authority":"RAW_TEST_OBSERVATIONS_NO_PASS",
                 "planned_tests":[ident],"tests":{ident:"OK"},"tests_run":1,"suite_success":True}
        log="2026-12-06T08:21:55.8777513Z "+marker+"\n"+end
        r=project_integrated_route([receipt],self.sha,log)
        self.assertEqual("EXACT_MARKER_AND_TEST_OBSERVED",r["observation"])
        self.assertEqual((10,67),(r["local_modules_observed"],r["local_families_observed"]))
        self.assertIsNone(r["accepted_curricular_units"])
        self.assertEqual("NONE",r["gate_authority"])
        for raw in (None,"",marker,end,end+"\n"+marker,
                    marker+"\n"+marker+"\n"+end,marker+" suffix\n"+end,
                    marker+"\ntest_other (test_other.Fixture.test_other) ... ok\n"+end,
                    log+"\n"+end):
            with self.subTest(log=raw):
                r=project_integrated_route([receipt],self.sha,raw)
                self.assertEqual("OPEN",r["observation"])
                self.assertIsNone(r["local_families_observed"])
                self.assertIsNone(r["accepted_curricular_units"])
        for bad in ({**receipt,"suite_success":False},
                    {**receipt,"tests":{ident:"FAIL"}},
                    {**receipt,"tests":{}},
                    {**receipt,"tests_run":0},
                    {**receipt,"planned_tests":["test_other.Fixture.test_other"],"tests":{"test_other.Fixture.test_other":"OK"}}):
            self.assertEqual("OPEN",project_integrated_route([bad],self.sha,log)["observation"])
        self.assertEqual("OPEN",project_integrated_route([],self.sha,log)["observation"])
        with self.assertRaises(ValueError):project_integrated_route([receipt],"b"*40,log)
        with self.assertRaises(ValueError):project_integrated_route([receipt,receipt],self.sha,log)
        print("MM110_P181_ROUTE_RECEIPT exact marker, complete receipt, no gate promotion",flush=True)

    def test_module_failure_is_individual_and_incomplete_module_stays_open(self):
        receipts=copy.deepcopy(self.receipts())
        receipts[0]["tests"]["test_mm110_m1_bank.Fixture.test_case"]="FAIL"
        rows={r["module_id"]:r for r in project(self.manifest,receipts,self.sha)["modules"]}
        self.assertEqual("OPEN",rows["M1"]["observation"])
        self.assertTrue(all(r["observation"]=="ALL_REQUIRED_OBSERVED" for mid,r in rows.items() if mid!="M1"))
        self.assertTrue(all(r["gate_authority"]=="NONE" for r in rows.values()))
        receipts=copy.deepcopy(self.receipts())
        receipts[0]["tests"].pop("test_mm110_m5_oracle.Fixture.test_case")
        receipts[0]["planned_tests"].remove("test_mm110_m5_oracle.Fixture.test_case")
        receipts[0]["tests_run"]=len(receipts[0]["planned_tests"])
        rows={r["module_id"]:r for r in project(self.manifest,receipts,self.sha)["modules"]}
        self.assertEqual("OPEN",rows["M5"]["observation"])
        self.assertTrue(all(r["observation"]=="ALL_REQUIRED_OBSERVED" for mid,r in rows.items() if mid!="M5"))

    def test_raw_receipt_attaches_versioned_dependency_map_without_adjudication(self):
        payload={"checkout":self.sha,"suite":"contracts","authority":"RAW_TEST_OBSERVATIONS_NO_PASS"}
        packet={"dependency_fingerprints":{"schema":"stem-05-dependency-fingerprint/v1",
                                           "graph_complete":False,"families":[]}}
        result=attach_dependency_fingerprints(payload,packet)
        self.assertEqual("mm110-suite-receipt/v2",result["schema_version"])
        self.assertEqual(packet["dependency_fingerprints"],result["dependency_fingerprints"])
        self.assertEqual("RAW_TEST_OBSERVATIONS_NO_PASS",result["authority"])
        with self.assertRaises(ValueError):
            attach_dependency_fingerprints(payload,{"dependency_fingerprints":None})
