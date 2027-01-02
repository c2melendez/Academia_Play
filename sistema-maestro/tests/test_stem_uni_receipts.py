"""Provider-binding negatives for UNI receipt observation; synthetic, no PASS."""
import copy
import hashlib
import io
import json
import os
import sys
import unittest
from unittest import mock
import zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "stem"))
from uni_receipts import observe_receipt, checkpoint_sha, select_push_runs, select_suite_run, combine_suite_dependency_maps, _capability_test_provenance, REPO, BRANCH, SPECS

class UniReceiptTests(unittest.TestCase):
    def fixture(self):
        sha = "a"*40
        path, name, test, upload, artifact = SPECS["browser"]
        receipt = {"checkout": sha, "suite": "browser", "tests_run": 1}
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w") as z:
            z.writestr(artifact+".json", json.dumps(receipt))
        raw = out.getvalue()
        digest = "sha256:"+hashlib.sha256(raw).hexdigest()
        run = {"id": 10, "head_sha": sha, "head_branch": BRANCH, "event": "push",
               "path": path, "repository": {"full_name": REPO}, "head_repository": {"full_name": REPO},
               "status": "completed", "conclusion": "success", "run_attempt": 2}
        job = {"id": 20, "name": name, "status": "completed", "conclusion": "success",
               "steps": [{"name": s, "conclusion": "success"} for s in (test, upload)]}
        a = {"id": 30, "name": artifact, "expired": False, "digest": digest,
             "workflow_run": {"id": 10, "head_sha": sha, "head_branch": BRANCH}}
        data = {"actions/runs/10": run, "actions/runs/10/attempts/2/jobs?per_page=100": {"total_count": 1, "jobs": [job]},
                "actions/runs/10/artifacts?per_page=100": {"total_count": 1, "artifacts": [a]}}
        log = f"Artifact {artifact}.zip successfully finalized. Artifact ID 30\nSHA256 digest of uploaded artifact zip is {digest[7:]}".encode()
        binary = {"actions/jobs/20/logs": log, "actions/artifacts/30/zip": raw}
        return sha, run, job, a, data, binary

    def test_exact_push_and_attempt_bound_artifact(self):
        sha, _, _, _, data, binary = self.fixture()
        receipt, meta = observe_receipt("browser", sha, 10, lambda r,p:data[p], lambda r,p:binary[p])
        self.assertEqual(sha, receipt["checkout"])
        self.assertEqual(2, meta["attempt"])
        self.assertEqual(30, meta["artifact_id"])
        logs={}
        observe_receipt("browser",sha,10,lambda r,p:data[p],lambda r,p:binary[p],logs)
        self.assertEqual(binary["actions/jobs/20/logs"].decode("utf-8"),logs["browser"])

    def test_reject_wrong_run_step_artifact_and_digest(self):
        for mutate in (
            lambda run,job,a,d,b: run.update(event="pull_request"),
            lambda run,job,a,d,b: run.update(head_sha="b"*40),
            lambda run,job,a,d,b: job["steps"][0].update(conclusion="skipped"),
            lambda run,job,a,d,b: a["workflow_run"].update(head_sha="b"*40),
            lambda run,job,a,d,b: a.update(expired=True),
            lambda run,job,a,d,b: b.update({"actions/jobs/20/logs": b"unrelated log"}),
            lambda run,job,a,d,b: b.update({"actions/artifacts/30/zip": b"tampered"}),
            lambda run,job,a,d,b: d["actions/runs/10/artifacts?per_page=100"].update(total_count=2),
        ):
            sha, run, job, a, data, binary = self.fixture()
            mutate(run,job,a,data,binary)
            with self.assertRaises(ValueError):
                observe_receipt("browser", sha, 10, lambda r,p:data[p], lambda r,p:binary[p])

    def test_checkpoint_selection_pins_course_and_exact_push(self):
        sha="a"*40
        cp={"repository_full_name":REPO,"active_branch":BRANCH,
            "active_course_id":"unah-mm110","qa_ci_verified_sha":sha}
        self.assertEqual(sha,checkpoint_sha(cp))
        for key,value in (("repository_full_name","other/repo"),("active_branch","main"),
                          ("active_course_id","other"),("qa_ci_verified_sha",None)):
            with self.assertRaises(ValueError):checkpoint_sha({**cp,key:value})
        rows=[{"id":i,"head_sha":sha,"head_branch":BRANCH,"event":"push",
               "repository":{"full_name":REPO},"head_repository":{"full_name":REPO},
               "path":spec[0],"status":"completed","conclusion":"success"}
              for i,spec in enumerate(SPECS.values(),100)]
        def get(repo,path):
            self.assertEqual(REPO,repo)
            self.assertIn("head_sha="+sha,path)
            self.assertIn("event=push",path)
            return {"total_count":len(rows),"workflow_runs":rows}
        self.assertEqual(dict(zip(SPECS,(100,101))),select_push_runs(sha,get))
        original=list(rows)
        for extra in ({"head_sha":"b"*40},{"event":"pull_request"},{"head_branch":"main"},
                      {"head_repository":{"full_name":"other/repo"}}):
            rows.append({**original[0],**extra,"id":200})
        self.assertEqual(dict(zip(SPECS,(100,101))),select_push_runs(sha,get))
        rows[:]=original+[{**original[0],"id":300}]
        with self.assertRaises(ValueError):select_push_runs(sha,get)
        rows[:]=[{**original[0],"conclusion":"failure"},original[1]]
        with self.assertRaises(ValueError):select_push_runs(sha,get)
        rows[:]=[{**original[0],"status":"in_progress","conclusion":None},original[1]]
        with self.assertRaises(ValueError):select_push_runs(sha,get)
        rows[:]=original[:1]
        with self.assertRaises(ValueError):select_push_runs(sha,get)
        with self.assertRaises(ValueError):
            select_push_runs(sha,lambda r,p:{"total_count":2,"workflow_runs":rows})



    def test_current_contract_job_artifact_can_be_observed_while_workflow_is_in_progress(self):
        sha="a"*40
        path,name,test,upload,artifact=SPECS["contracts"]
        receipt={"checkout":sha,"suite":"contracts","tests_run":1}
        out=io.BytesIO()
        with zipfile.ZipFile(out,"w") as z:z.writestr(artifact+".json",json.dumps(receipt))
        raw=out.getvalue()
        digest="sha256:"+hashlib.sha256(raw).hexdigest()
        run={"id":10,"head_sha":sha,"head_branch":BRANCH,"event":"push","path":path,
             "repository":{"full_name":REPO},"head_repository":{"full_name":REPO},
             "status":"in_progress","conclusion":None,"run_attempt":2}
        job={"id":20,"name":name,"status":"completed","conclusion":"success",
             "steps":[{"name":step,"conclusion":"success"} for step in (test,upload)]}
        artifact_row={"id":30,"name":artifact,"expired":False,"digest":digest,
                      "workflow_run":{"id":10,"head_sha":sha,"head_branch":BRANCH}}
        data={"actions/runs/10":run,
              "actions/runs/10/attempts/2/jobs?per_page=100":{"total_count":1,"jobs":[job]},
              "actions/runs/10/artifacts?per_page=100":{"total_count":1,"artifacts":[artifact_row]}}
        log=f"Artifact {artifact}.zip successfully finalized. Artifact ID 30\nSHA256 digest of uploaded artifact zip is {digest[7:]}".encode()
        binary={"actions/jobs/20/logs":log,"actions/artifacts/30/zip":raw}
        with self.assertRaises(ValueError):
            observe_receipt("contracts",sha,10,lambda r,p:data[p],lambda r,p:binary[p])
        result,meta=observe_receipt("contracts",sha,10,lambda r,p:data[p],lambda r,p:binary[p],
                                    allow_in_progress=True)
        self.assertEqual(sha,result["checkout"])
        self.assertEqual(30,meta["artifact_id"])

    def test_suite_selector_ignores_in_progress_candidate(self):
        sha="a"*40
        path,name,test,upload,artifact=SPECS["browser"]
        rows=[
            {"id":10,"head_sha":sha,"head_branch":BRANCH,"event":"push","path":path,
             "repository":{"full_name":REPO},"head_repository":{"full_name":REPO},
             "status":"completed","conclusion":"success","run_number":4},
            {"id":11,"head_sha":sha,"head_branch":BRANCH,"event":"push","path":path,
             "repository":{"full_name":REPO},"head_repository":{"full_name":REPO},
             "status":"in_progress","conclusion":None,"run_number":5}]
        def get(repo,path):
            self.assertEqual(REPO,repo)
            return {"total_count":len(rows),"workflow_runs":rows}
        self.assertEqual(10,select_suite_run("browser",sha,get))


class DependencyReceiptComparisonTests(unittest.TestCase):
    def test_complete_baseline_and_head_maps_produce_v2(self):
        from uni_receipts import compose_dependency_comparison
        rows=[{"objective_id":f"mm110-f{i:02d}","family":f"F{i:02d}",
               "fingerprint_sha256":f"{i:064x}","complete":True,"prerequisite_ids":[]}
              for i in range(1,68)]
        m={"schema":"stem-05-dependency-fingerprint/v1","graph_complete":True,
           "baseline":{"last_verified_checkpoint_sha":"a"*40},"families":rows}
        baseline={"raw_dependency_fingerprints":m,"raw_receipt_schema":"mm110-suite-receipt/v2"}
        candidate={"raw_dependency_fingerprints":copy.deepcopy(m),"raw_receipt_schema":"mm110-suite-receipt/v2"}
        result=compose_dependency_comparison(baseline,candidate,"a"*40,"b"*40)
        self.assertTrue(result["graph_complete"])
        self.assertEqual("COMPLETE",result["comparison"]["status"])
        self.assertEqual("a"*40,result["baseline"]["last_verified_checkpoint_sha"])
        self.assertEqual("b"*40,result["head"]["checkout_sha"])
        self.assertEqual(67,len(result["families"]))

    def test_missing_baseline_map_establishes_first_native_baseline(self):
        from uni_receipts import compose_dependency_comparison
        rows=[{"objective_id":f"mm110-f{i:02d}","family":f"F{i:02d}",
               "fingerprint_sha256":f"{i:064x}","complete":True,"prerequisite_ids":[]}
              for i in range(1,68)]
        candidate={"raw_dependency_fingerprints":{"schema":"stem-05-dependency-fingerprint/v1",
                   "graph_complete":True,"baseline":{"last_verified_checkpoint_sha":"a"*40},
                   "families":rows},"raw_receipt_schema":"mm110-suite-receipt/v2"}
        baseline={"raw_dependency_fingerprints":None,"raw_receipt_schema":"mm110-suite-receipt/v1"}
        result=compose_dependency_comparison(baseline,candidate,"a"*40,"b"*40)
        self.assertTrue(result["graph_complete"])
        self.assertFalse(result["comparison"]["complete"])
        self.assertEqual("FIRST_NATIVE_TRACKED_BASELINE",result["comparison"]["status"])
        self.assertEqual(67,len(result["families"]))

    def test_material_change_propagates_only_to_transitive_dependents(self):
        from uni_receipts import compose_dependency_comparison
        rows=[{"objective_id":"F01","family":"A","fingerprint_sha256":"a"*64,"complete":True,"prerequisite_ids":[]},
              {"objective_id":"F02","family":"B","fingerprint_sha256":"b"*64,"complete":True,"prerequisite_ids":["F01"]},
              {"objective_id":"F03","family":"C","fingerprint_sha256":"c"*64,"complete":True,"prerequisite_ids":[]}]
        for i in range(4,68):
            rows.append({"objective_id":f"F{i:02d}","family":f"F{i:02d}",
                         "fingerprint_sha256":f"{i:064x}","complete":True,"prerequisite_ids":[]})
        changed=copy.deepcopy(rows);changed[0]["fingerprint_sha256"]="d"*64
        baseline={"raw_dependency_fingerprints":{"schema":"stem-05-dependency-fingerprint/v1","graph_complete":True,"baseline":{"last_verified_checkpoint_sha":"a"*40},"families":rows}}
        candidate={"raw_dependency_fingerprints":{"schema":"stem-05-dependency-fingerprint/v1","graph_complete":True,
                   "baseline":{"last_verified_checkpoint_sha":"a"*40},"families":changed}}
        result=compose_dependency_comparison(baseline,candidate,"a"*40,"b"*40)
        impacts={x["objective_id"]:x["impact"] for x in result["comparison"]["family_impacts"]}
        self.assertEqual("INVALIDATED",impacts["F01"])
        self.assertEqual("INVALIDATED",impacts["F02"])
        self.assertEqual("UNCHANGED",impacts["F03"])


    def test_candidate_map_bound_to_different_baseline_fails_closed(self):
        from uni_receipts import compose_dependency_comparison
        rows=[{"objective_id":f"mm110-f{i:02d}","family":f"F{i:02d}",
               "fingerprint_sha256":f"{i:064x}","complete":True,"prerequisite_ids":[]}
              for i in range(1,68)]
        baseline={"raw_dependency_fingerprints":{"schema":"stem-05-dependency-fingerprint/v1",
                   "graph_complete":True,"families":rows}}
        candidate={"raw_dependency_fingerprints":{"schema":"stem-05-dependency-fingerprint/v1",
                   "graph_complete":True,"baseline":{"last_verified_checkpoint_sha":"c"*40},
                   "families":rows}}
        result=compose_dependency_comparison(baseline,candidate,"a"*40,"b"*40)
        self.assertFalse(result["graph_complete"])
        self.assertEqual("UNKNOWN",result["comparison"]["status"])


class CheckpointHeadObservationTests(unittest.TestCase):
    """H-23: head != checkpoint must use GITHUB_SHA/GITHUB_RUN_ID without NameError."""
    def checkpoint(self):
        return {"repository_full_name":REPO,"active_branch":BRANCH,
                "active_course_id":"unah-mm110","qa_ci_verified_sha":"a"*40,
                "repo_head_sha":"b"*40}

    def observed(self, sha, contracts, browser, get, fetch, allow_in_progress_contract=False):
        return {"raw_dependency_fingerprints":None,"raw_receipt_schema":"mm110-suite-receipt/v1",
                "modules":[],"provenance":{}}

    def test_current_push_env_uses_current_contract_run_without_name_error(self):
        import uni_receipts
        calls=[]
        def observe(sha, contracts, browser, get, fetch, allow_in_progress_contract=False):
            calls.append((sha,contracts,browser,allow_in_progress_contract))
            return self.observed(sha,contracts,browser,get,fetch,allow_in_progress_contract)
        def browser_run(suite, sha, get=None):
            calls.append(("select_suite_run",suite,sha))
            return 777
        env={"GITHUB_SHA":"b"*40,"GITHUB_RUN_ID":"555","GITHUB_REF":"refs/heads/"+BRANCH}
        with mock.patch.dict(os.environ,env,clear=True), \
             mock.patch.object(uni_receipts,"select_push_runs",lambda sha,get=None:{"contracts":100,"browser":101}), \
             mock.patch.object(uni_receipts,"current_branch_head",lambda get=None:"b"*40), \
             mock.patch.object(uni_receipts,"observe",observe), \
             mock.patch.object(uni_receipts,"select_suite_run",browser_run):
            result=uni_receipts.observe_checkpoint(self.checkpoint())
        self.assertEqual("OBSERVED",result["status"])
        self.assertEqual([("a"*40,100,101,False),("select_suite_run","browser","b"*40),
                          ("b"*40,555,777,True)],calls)

    def test_missing_or_invalid_env_falls_back_to_provider_selection(self):
        import uni_receipts
        calls=[]
        def observe(sha, contracts, browser, get, fetch, allow_in_progress_contract=False):
            calls.append((sha,contracts,browser,allow_in_progress_contract))
            return self.observed(sha,contracts,browser,get,fetch,allow_in_progress_contract)
        def select_run(suite, sha, get=None):
            calls.append(("select_suite_run",suite))
            return 888 if suite=="contracts" else 999
        for env in ({"GITHUB_SHA":"c"*40,"GITHUB_RUN_ID":"555"},
                    {"GITHUB_SHA":"b"*40,"GITHUB_RUN_ID":"abc"},
                    {"GITHUB_SHA":"b"*40}):
            calls.clear()
            with mock.patch.dict(os.environ,env,clear=True), \
                 mock.patch.object(uni_receipts,"current_branch_head",lambda get=None:"b"*40), \
                 mock.patch.object(uni_receipts,"select_push_runs",lambda sha,get=None:{"contracts":100,"browser":101}), \
                 mock.patch.object(uni_receipts,"observe",observe), \
                 mock.patch.object(uni_receipts,"select_suite_run",select_run):
                result=uni_receipts.observe_checkpoint(self.checkpoint())
            self.assertEqual("OBSERVED",result["status"])
            self.assertEqual([("a"*40,100,101,False),("select_suite_run","contracts"),
                              ("select_suite_run","browser"),("b"*40,888,999,False)],calls)


class SuiteSpecificDependencyMapTests(unittest.TestCase):
    def suite_receipt(self,suite,environment,offset,checkout="b"*40):
        file_ref={"path":"sistema-maestro/scripts/oracle.py","sha256":"c"*64,"git_blob_sha":"d"*40}
        dependency_refs={
            "contract":{"objective_id":"mm110-f01","module_id":"M1","activity_id":"A1",
                        "route_id":"R1","objective_contract_sha256":"a"*64,
                        "module_contract_sha256":"b"*64,"trace_contract_sha256":"c"*64,
                        "activity_contract_sha256":"d"*64,"route_contract_sha256":"e"*64,
                        "acceptance_test_ids":["T1"],"implementation_files":[file_ref]},
            "oracle":{"oracle_id":"O1","diagnostic_oracle_id":"O2",
                      "oracle_contract_sha256":"a"*64,"diagnostic_oracle_contract_sha256":"b"*64,
                      "files":[file_ref],"independent_test_files":[file_ref]},
            "fixtures":{"fixture_ids":["FX1"],"scenario_ids":["S1"],"item_ids":["I1"],
                        "acceptance_test_ids":["T1"],"files":[file_ref]},
            "components":{"component_ids":["C1"],"files":[file_ref]},
            "route":{"route_id":"R1","route_path":"route.json","files":[file_ref]},
            "design":{"design_reference_sha256":"a"*64,"files":[file_ref]},
            "lab":{"family_sha256":"b"*64,"scenario_ids":["S1"],
                   "analytical_modules":[file_ref],"analytical_oracle_files":[file_ref],
                   "applicability":{"course_oracle_id":"CO1","formative_oracle":"lab.exact/check",
                                    "scenario_test":"test_lab.Scenario.test_case",
                                    "status":"REVIEW_REQUIRED","external_lab":"NOT_PROPOSED",
                                    "certification_transfer":False}},
            "math_adapter":{"files":[],"equivalence_test_files":[],
                            "oracle_files":[file_ref],"oracle_equivalence_test_files":[file_ref],
                            "receipt_projection_files":[file_ref],"receipt_projection_test_files":[file_ref],
                            "scope_files":[],"projection_function":"mm110_acceptance_receipts.project_amsmath"},
            "probe":{"group_sha256":"c"*64,"group_id":"P1"},
            "support":{"support_links":[]},"guide":{"supplements_sha256":"e"*64},
            "source":{"source_refs":["SRC1"],"source_refs_sha256":"d"*64},
            "prerequisites":{"prerequisite_ids":[],"module_dependencies":[],"module_objective_ids":["mm110-f01"]}}
        rows=[]
        for i in range(1,68):
            oid=f"mm110-f{i:02d}"
            refs=copy.deepcopy(dependency_refs)
            refs["contract"]["objective_id"]=oid
            refs["contract"]["module_id"]=f"M{i//7}"
            refs["prerequisites"]["module_objective_ids"]=[oid]
            rows.append({"family":f"F{i:02d}","objective_id":oid,
                         "module_id":f"M{i//7}","prerequisite_ids":[],
                         "module_dependencies":[],"module_objective_ids":[oid],
                         "fingerprint_sha256":f"{i+offset:064x}",
                         "dependency_refs":refs,
                         "environment_fingerprint_sha256":f"{i+offset+500:064x}",
                         "complete":True,"missing":[]})
        dependency={"schema":"stem-05-dependency-fingerprint/v2","graph_complete":True,
                    "baseline":{"last_verified_checkpoint_sha":"a"*40},
                    "head":{"checkout_sha":checkout},
                    "candidate":{"checkout_sha":checkout,"branch":BRANCH},
                    "environment":environment,
                    "shared_fingerprint_sha256":f"{offset:064x}",
                    "shared_dependencies":[{"path":"sistema-maestro/requirements-dev.txt",
                                            "sha256":"c"*64,"git_blob_sha":"d"*40}],
                    "shared_missing":[],"families":rows}
        return {"checkout":checkout,"suite":suite,"schema_version":"mm110-suite-receipt/v2",
                "dependency_fingerprints":dependency}

    def test_distinct_runner_environments_are_preserved_not_dropped(self):
        contracts=self.suite_receipt("contracts",{"image_os":"ubuntu26","python_version":"3.12.16"},1)
        browser=self.suite_receipt("browser",{"image_os":"ubuntu24","python_version":"3.12.16"},100)
        combined=combine_suite_dependency_maps([contracts,browser],"b"*40)
        self.assertIsNotNone(combined)
        self.assertTrue(combined["graph_complete"])
        self.assertEqual(67,len(combined["families"]))
        self.assertEqual("ubuntu26",combined["suite_environments"]["contracts"]["image_os"])
        self.assertEqual("ubuntu24",combined["suite_environments"]["browser"]["image_os"])
        self.assertNotEqual(combined["families"][0]["suite_fingerprints"]["contracts"],
                            combined["families"][0]["suite_fingerprints"]["browser"])
        self.assertEqual(2,len(combined["families"][0]["suite_fingerprints"]))
        self.assertEqual(2,len(combined["families"][0]["suite_environment_fingerprints"]))
        self.assertIn("implementation_files",combined["families"][0]["dependency_refs"]["contract"])

    def test_missing_suite_duplicate_suite_and_mismatched_family_fail_closed(self):
        contracts=self.suite_receipt("contracts",{"image_os":"ubuntu26"},1)
        browser=self.suite_receipt("browser",{"image_os":"ubuntu24"},100)
        self.assertIsNone(combine_suite_dependency_maps([contracts],"b"*40))
        self.assertIsNone(combine_suite_dependency_maps([contracts,contracts],"b"*40))
        bad=copy.deepcopy(browser)
        bad["dependency_fingerprints"]["families"][0]["objective_id"]="mm110-f67"
        self.assertIsNone(combine_suite_dependency_maps([contracts,bad],"b"*40))
        wrong=copy.deepcopy(browser);wrong["checkout"]="c"*40
        self.assertIsNone(combine_suite_dependency_maps([contracts,wrong],"b"*40))
        missing_typed=copy.deepcopy(browser)
        missing_typed["dependency_fingerprints"]["families"][0]["dependency_refs"]["oracle"]["files"]=[]
        self.assertIsNone(combine_suite_dependency_maps([contracts,missing_typed],"b"*40))

    def test_composite_map_is_first_baseline_when_prior_checkpoint_has_no_map(self):
        from uni_receipts import compose_dependency_comparison
        contracts=self.suite_receipt("contracts",{"image_os":"ubuntu26"},1)
        browser=self.suite_receipt("browser",{"image_os":"ubuntu24"},100)
        combined=combine_suite_dependency_maps([contracts,browser],"b"*40)
        baseline={"raw_dependency_fingerprints":None,"raw_receipt_schema":"mm110-suite-receipt/v1"}
        candidate={"raw_dependency_fingerprints":combined,"raw_receipt_schema":"mm110-suite-receipt/v2"}
        result=compose_dependency_comparison(baseline,candidate,"a"*40,"b"*40)
        self.assertTrue(result["graph_complete"])
        self.assertEqual("FIRST_NATIVE_TRACKED_BASELINE",result["comparison"]["status"])
        self.assertEqual(67,len(result["families"]))
        self.assertFalse(result["comparison"]["complete"])

    def test_same_verified_head_is_recorded_as_baseline_not_zero_impact(self):
        from uni_receipts import compose_dependency_comparison
        contracts=self.suite_receipt("contracts",{"image_os":"ubuntu26"},1)
        browser=self.suite_receipt("browser",{"image_os":"ubuntu24"},100)
        combined=combine_suite_dependency_maps([contracts,browser],"b"*40)
        result=compose_dependency_comparison(
            {"raw_dependency_fingerprints":combined,"raw_receipt_schema":"mm110-suite-receipt/v2"},
            {"raw_dependency_fingerprints":combined,"raw_receipt_schema":"mm110-suite-receipt/v2"},
            "b"*40,"b"*40)
        self.assertTrue(result["graph_complete"])
        self.assertEqual("FIRST_NATIVE_TRACKED_BASELINE",result["comparison"]["status"])
        self.assertFalse(result["comparison"]["complete"])


    def test_capability_test_provenance_is_baseline_when_inventory_is_v1(self):
        checkout="a"*40
        contract_tests={f"test_stem_mm110_inventory.case_{i}":1 for i in range(19)}
        browser_tests={"test_f01_browser.case":1,"test_m1_browser.case":1}
        receipts=[{"suite":"contracts","checkout":checkout,"tests":contract_tests},
                  {"suite":"browser","checkout":checkout,"tests":browser_tests}]
        provenance={"contracts":{"run_id":1,"artifact_id":11},"browser":{"run_id":2,"artifact_id":22}}
        result=_capability_test_provenance(receipts,provenance,checkout,{"schema_version":1})
        self.assertEqual("BASELINE_ONLY_OR_INCOMPLETE",result["status"])
        self.assertEqual(19,result["inventory_test_count"])
        self.assertFalse(result["current_consumer_e1_matched"])

    def test_capability_test_provenance_requires_inventory_and_both_suite_coverage(self):
        checkout="b"*40
        contract_tests={}
        for prefix,count in (("test_stem_mm110_inventory",33),("test_stem_pilot_page",3),
                             ("test_mm110_guided_bridges",40),("test_mm110_lab_unit_",32),
                             ("test_mm110_teacher_local",1)):
            for i in range(count): contract_tests[f"{prefix}.case_{i}"]=1
        browser_tests={}
        for prefix,count in (("test_f01_browser",21),("test_m1_browser",21),
                             ("test_mm110_math_input_browser",7),("test_mm110_retry_feedback_browser",2),
                             ("test_mm110_visual_labs_browser",1),("test_mm110_family_lab_browser",162),
                             ("test_mm110_lab_page_browser",7)):
            for i in range(count): browser_tests[f"{prefix}.case_{i}"]=1
        receipts=[{"suite":"contracts","checkout":checkout,"tests":contract_tests},
                  {"suite":"browser","checkout":checkout,"tests":browser_tests}]
        provenance={"contracts":{"run_id":10,"artifact_id":110,"job_id":20},
                    "browser":{"run_id":11,"artifact_id":111,"job_id":21}}
        inventory={"schema_version":2,"consumer_head_sha":checkout}
        result=_capability_test_provenance(receipts,provenance,checkout,inventory)
        self.assertEqual("CURRENT_CONSUMER_E1_MATCHED",result["status"])
        self.assertTrue(result["current_consumer_e1_matched"])
        self.assertEqual(33,result["inventory_test_count"])
        self.assertEqual(162,result["browser"]["test_prefix_counts"]["family_labs"])

    def test_capability_test_provenance_rejects_mixed_checkout(self):
        checkout="c"*40
        receipts=[{"suite":"contracts","checkout":checkout,"tests":{}},
                  {"suite":"browser","checkout":"d"*40,"tests":{}}]
        result=_capability_test_provenance(receipts,{},checkout,{"schema_version":2,"consumer_head_sha":checkout})
        self.assertEqual("BASELINE_ONLY_OR_INCOMPLETE",result["status"])
        self.assertFalse(result["current_consumer_e1_matched"])

    def test_stale_repo_head_sha_is_reported_and_next_action_ignored(self):
        import uni_receipts
        calls=[]
        def observe(sha,contracts,browser,get,fetch,allow_in_progress_contract=False):
            calls.append((sha,contracts,browser))
            return self.observed(sha,contracts,browser,get,fetch,allow_in_progress_contract)
        with mock.patch.dict(os.environ,{},clear=True), \
             mock.patch.object(uni_receipts,"current_branch_head",lambda get=None:"c"*40), \
             mock.patch.object(uni_receipts,"select_push_runs",lambda sha,get=None:{"contracts":100,"browser":101}), \
             mock.patch.object(uni_receipts,"observe",observe), \
             mock.patch.object(uni_receipts,"select_suite_run",lambda suite,sha,get=None:888 if suite=="contracts" else 999):
            result=uni_receipts.observe_checkpoint(self.checkpoint())
        self.assertEqual("c"*40,result["checkout"])
        self.assertEqual("STALE_REPO_HEAD_SHA",result["continuity_alignment"])
        self.assertTrue(result["continuity"]["stale_next_action_ignored"])
        self.assertIsNone(result["continuity"]["next_action"])
        self.assertEqual("b"*40,result["continuity"]["repo_head_sha"])
