import base64
import hashlib
import json
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"sistema-maestro/scripts"))
from branch_continuity import audit,CONTRACTS,REPOSITORY,uni_projection,observe_uni,UNI_PATHS,read_pinned_json,uni_work_selection
A="a"*40
B="b"*40
class BranchContinuityTests(unittest.TestCase):
    def setUp(self):
        self.cp=json.loads((ROOT/"continuity.json").read_text())
        self.cp.update(active_branch="main",repo_head_sha=A,qa_ci_verified_sha=A)
        self.behind=0
        self.moved=False
        self.reads=0
        self.runs=[]
        self.run_count=None
    def get(self,path):
        if path=="git/ref/heads/main":
            self.reads+=1
            return {"object":{"sha":"c"*40 if self.moved and self.reads>1 else A}}
        if path=="git/ref/heads/curriculum/mm110": return {"object":{"sha":B}}
        if path.startswith("compare/"):
            return {"ahead_by":197,"behind_by":self.behind,"base_commit":{"sha":A},"merge_base_commit":{"sha":A}}
        if path.startswith("contents/"):
            return {"encoding":"base64","content":base64.b64encode(json.dumps(self.cp).encode()).decode()}
        if path.startswith("actions/runs?"):
            return {"total_count":len(self.runs) if self.run_count is None else self.run_count,"workflow_runs":self.runs}
        raise AssertionError(path)
    def test_aligned_history_distinct_checkpoints(self):
        result=audit(self.get)
        self.assertEqual("CURRICULUM_CONTAINS_MAIN",result["status"])
        self.assertEqual("CURRENT_POINTER",result["branches"][0]["checkpoint_state"])
        self.assertEqual("HISTORICAL_OR_STALE_POINTER",result["branches"][1]["checkpoint_state"])
        self.assertFalse(result["certification_transfer"])
        self.assertEqual("MEASURE_AND_CONTINUE", result["uni_work_selection"]["action"])
        self.assertEqual(B, result["uni_work_selection"]["checkout"])
        self.assertFalse(result["uni_work_selection"]["dispatch_authorized"])
    def test_coordinator_stem_vigence_extension_is_compatible(self):
        self.cp["stem_vigence_checkpoint"] = {"schema": "STEM_CONTINUITY_1", "events": [{}]}
        result = audit(self.get)
        self.assertEqual("CURRICULUM_CONTAINS_MAIN", result["status"])
        self.assertFalse(result["certification_transfer"])

    def test_malformed_coordinator_stem_vigence_extension_fails_closed(self):
        self.cp["stem_vigence_checkpoint"] = {"schema": "STEM_CONTINUITY_1", "events": []}
        with self.assertRaises(ValueError):
            audit(self.get)

    def test_one_missing_main_commit(self):
        self.behind=1
        self.assertEqual("RECONCILE_REQUIRED",audit(self.get)["status"])
    def test_moving_head_not_certified(self):
        self.moved=True
        self.assertEqual("INCONCLUSIVE",audit(self.get)["status"])
    def test_pr_success_not_exact_checkout(self):
        self.runs=[{"id":1,"head_sha":B,"head_branch":"curriculum/mm110","path":CONTRACTS,"event":"pull_request","repository":{"full_name":REPOSITORY},"status":"completed","conclusion":"success","created_at":"2026-11-27T00:00:00Z"}]
        self.assertEqual("PR_RESULT_REQUIRES_CHECKOUT_VERIFICATION",audit(self.get)["branches"][1]["runs"][0]["state"])
    def test_latest_failure_not_hidden(self):
        old={"id":1,"head_sha":B,"head_branch":"curriculum/mm110","path":CONTRACTS,"event":"pull_request","repository":{"full_name":REPOSITORY},"status":"completed","conclusion":"success","created_at":"2026-11-27T00:00:00Z"}
        self.runs=[old,dict(old,id=2,conclusion="failure")]
        self.assertEqual("FAILED_OR_NON_SUCCESS",audit(self.get)["branches"][1]["runs"][0]["state"])
    def test_incomplete_run_page_rejected(self):
        self.run_count=101
        with self.assertRaises(ValueError): audit(self.get)
    def test_foreign_checkpoint_rejected(self):
        self.cp["repository_full_name"]="other/repo"
        with self.assertRaises(ValueError): audit(self.get)

class UniMacroTests(unittest.TestCase):
    def fixture(self):
        rev="a"*64
        dossier={"course_code":"MM-110","provenance":"RECONSTRUCTED_PROPOSED","adoption_status":"PENDING_HUMAN_APPROVAL",
                 "units":[{"unit_id":"M"+str(i),"title":"Fixture "+str(i)} for i in range(10)]}
        ids=["mm110-f01","mm110-f02"]
        manifest={"courses":[{"course_id":"unah-mm110","objective_ids":ids,"route_ids":["r1"]}],
                  "objectives":[{"objective_id":i,"course_id":"unah-mm110"} for i in ids],"routes":[{"route_id":"r1"}]}
        approval={"design_revision_id":rev,"approval_status":"HUMAN_APPROVED","approval":{"approved_revision_id":rev},"scope":"F01 only"}
        cp={"active_course_id":"unah-mm110","active_branch":"curriculum/mm110","course_design_status":"DESIGN_APPROVED",
            "approved_design_revision":rev,"module_states":{"M0":"IN_PROGRESS","M1":"IN_PROGRESS"},"repo_head_sha":B}
        return dossier,manifest,approval,cp

    def test_proposed_modules_are_not_approved_competency_denominator(self):
        row=uni_projection(*self.fixture())
        self.assertEqual(row["proposed_modules"],10)
        self.assertEqual(row["registered_objectives"],2)
        self.assertIsNone(row["approved_competency_denominator"])
        self.assertIsNone(row["accepted_competencies"])
        self.assertEqual(row["modules"][2]["checkpoint_status"],"UNKNOWN")

    def test_duplicate_scope_and_invalid_approval_fail_closed(self):
        for alter in (lambda d,m,a,c:d["units"].append(d["units"][0]),
                      lambda d,m,a,c:m["courses"][0]["objective_ids"].append("mm110-f01"),
                      lambda d,m,a,c:a.update(design_revision_id="b"*64),
                      lambda d,m,a,c:c["module_states"].update(M99="DONE_LOCAL"),
                      lambda d,m,a,c:m["courses"][0].update(route_ids=["absent"])):
            x=self.fixture();alter(*x)
            with self.subTest(alter=alter),self.assertRaises(ValueError):uni_projection(*x)

    def test_pinned_provider_blob_and_missing_evidence(self):
        d,m,a,cp=self.fixture()
        files=dict(zip(UNI_PATHS.values(),(d,m,a)))
        def get(path):
            name,query=path.removeprefix("contents/").split("?")
            self.assertEqual(query,"ref="+B)
            raw=json.dumps(files[name]).encode()
            blob=hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest()
            return {"encoding":"base64","content":base64.b64encode(raw).decode(),"sha":blob}
        result=observe_uni(get,B,cp)
        self.assertEqual(result["proposed_modules"],10)
        self.assertEqual(len(result["source_blobs"]),3)
        bad=observe_uni(lambda path:dict(get(path),sha="c"*40),B,cp)
        self.assertEqual(bad["status"],"UNKNOWN")
        self.assertNotIn("proposed_modules",bad)
        self.assertIsNone(bad["accepted_competencies"])

    def test_current_revocation_changes_selection_without_promotion(self):
        window = {"line": "UNI", "repository": REPOSITORY, "scope": "unah-mm110",
                  "criterion": "synthetic", "cohort_sha256": "a" * 64, "denominator": 1,
                  "before_sha": A, "after_sha": B, "source_kind": "REVIEWED_LOCAL_LEDGER",
                  "start": "2026-11-27T00:00:00Z", "end": "2026-11-27T01:00:00Z",
                  "evidence_ref": "fixture", "accepted_before": ["fixture"], "accepted_after": []}
        macro = {"source_blobs": {"manifest": A}, "accepted_competencies": None}
        result = uni_work_selection(B, macro, {"windows": [window]})
        self.assertEqual("REVIEW_SAC", result["action"])
        self.assertEqual(["REVOCATION"], result["sac"][0]["signals"])
        self.assertEqual("INVESTIGATE", result["sac"][0]["action"])
        self.assertFalse(result["dispatch_authorized"])
        self.assertIsNone(macro["accepted_competencies"])
        for bad in (dict(window, after_sha=A), dict(window, scope="another-course")):
            with self.subTest(window=bad):
                result = uni_work_selection(B, macro, {"windows": [bad]})
                self.assertEqual("REVIEW_INPUT", result["action"])
                self.assertEqual([], result["sac"])
        self.assertEqual("REVIEW_INPUT", uni_work_selection(B, {}, {"windows": [window]})["action"])

    def test_same_name_different_design_and_renamed_branch_do_not_inherit(self):
        d,m,a,cp=self.fixture()
        row=uni_projection(d,m,a,cp)
        self.assertEqual(row["decision"],"MEASURE")
        self.assertNotIn("approval_status",row)
        self.assertNotIn("publication",row)
        self.assertNotIn("teacher_approval",row)
        x=self.fixture(); x[3]["approved_design_revision"]="c"*64
        with self.assertRaises(ValueError):uni_projection(*x)
        x=self.fixture(); x[2]["design_revision_id"]="c"*64
        with self.assertRaises(ValueError):uni_projection(*x)
        x=self.fixture(); x[3]["active_branch"]="curriculum/mm110-renamed"
        with self.assertRaises(ValueError):uni_projection(*x)
        x=self.fixture(); x[2]["approval_status"]="PENDING"
        with self.assertRaises(ValueError):uni_projection(*x)

    def test_git_blob_against_independent_git_hash_object(self):
        # printf '{"x":1}\\n' | git hash-object --stdin
        blob="c0c1bfafb32310f0585d0c510ff440ab0259a5c1"
        raw=b'{"x":1}'+bytes([10])
        response={"encoding":"base64","content":base64.b64encode(raw).decode(),"sha":blob}
        self.assertEqual(read_pinned_json(lambda _:response,B,"fixture.json"),({"x":1},blob))
