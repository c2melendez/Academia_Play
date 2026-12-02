import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"stem"))
from s19_recovery import PATTERNS,residual_plan,digest_ids,cancelled_observation,get_observation

class RecoveryTests(unittest.TestCase):
    def fixture(self):
        names={
            "parsing":"app.services.parsing.x_parse__mutmut_",
            "ast-responses":"app.services.ast_validator.x_validate__mutmut_",
            "evaluate":"app.routers.evaluate.x_eval__mutmut_",
            "solve-a-g":"app.services.solve_service.x__absolute__mutmut_",
            "solve-h":"app.services.solve_service.x__hyperbolic__mutmut_",
            "solve-other-private":"app.services.solve_service.x__rational__mutmut_",
            "solve-public":"app.services.solve_service.x_solve__mutmut_",
        }
        universe={s:[prefix+str(i) for i in range(1,4 if s=="parsing" else 2)] for s,prefix in names.items()}
        all_ids=[i for values in universe.values() for i in values]
        identity={"checkout":"a"*40,"mutmut":"3.8.0","python":"3.12.16",
                  **{k:"b"*64 for k in ("config_sha256","requirements_sha256","qa_requirements_sha256","environment_sha256")}}
        preflight={"acceptance":"PREFLIGHT_ONLY","identity":identity,"total":len(all_ids),"inventory_sha256":digest_ids(all_ids),
                   "witness":universe["ast-responses"][0],"status":"killed"}
        rows=[{"schema":1,"shard":s,"identity":dict(identity),"exit_code":0,"patterns":list(PATTERNS[s]),
               "inventory":{i:"survived" if i in universe[s] else "not checked" for i in all_ids}}
              for s in names if s!="parsing"]
        return preflight,rows

    def test_exact_residual_union_and_no_acceptance(self):
        p,r=self.fixture()
        result=residual_plan(p,r,2)
        self.assertEqual(result["total"],9)
        self.assertEqual(result["completed_report_ids"],6)
        self.assertEqual(result["residual_ids"],3)
        self.assertEqual([x["selected"] for x in result["residual_chunks"]],[2,1])
        self.assertEqual(result["acceptance"],"REVIEW_REQUIRED")

    def test_reject_incomplete_mixed_or_contaminated_shards(self):
        for alter in (lambda p,r:r.pop(),lambda p,r:r[0].update(exit_code=1),
                      lambda p,r:r[0]["identity"].update(checkout="c"*40),
                      lambda p,r:r[0]["inventory"].update({"app.services.parsing.x_parse__mutmut_1":"killed"}),
                      lambda p,r:p.update(inventory_sha256="c"*64),
                      lambda p,r:r[0]["inventory"].pop(next(iter(r[0]["inventory"])))):
            p,r=self.fixture();alter(p,r)
            with self.subTest(alter=alter),self.assertRaises(ValueError):residual_plan(p,r)

    def test_cancelled_run_is_review_not_unknown_or_pass(self):
        pr={"head":{"sha":"a"*40,"repo":{"full_name":"c2melendez/precision-lab-plus"}},"base":{"repo":{"full_name":"c2melendez/precision-lab-plus"}}}
        run={"id":77,"status":"completed","conclusion":"cancelled","run_attempt":1,"head_sha":"a"*40,"event":"pull_request","path":".github/workflows/s19-mutation.yml@main","pull_requests":[{"number":49}]}
        result=cancelled_observation(pr,run,"a"*40)
        self.assertEqual(result["status"],"REVIEW_REQUIRED")
        self.assertEqual(result["failure_classification"],"CANCELLED_NO_FINAL_RECEIPT")
        self.assertEqual(result["workflow_path"],".github/workflows/s19-mutation.yml")
        self.assertIsNone(result["baseline_comparable"])
        self.assertIn("no hay recibo final",result["limits"])
        with self.assertRaises(ValueError):
            cancelled_observation(pr,{**run,"id":0},"a"*40)
        with self.assertRaises(ValueError):
            cancelled_observation({**pr,"base":{"repo":{"full_name":"other/repo"}}},run,"a"*40)
        with self.assertRaises(ValueError):
            cancelled_observation({**pr,"head":{**pr["head"],"sha":"b"*40}},run,"a"*40)
        with self.assertRaises(ValueError):
            cancelled_observation(pr,{**run,"head_sha":"b"*40},"a"*40)
        with self.assertRaises(ValueError):
            cancelled_observation(pr,{**run,"event":"push"},"a"*40)
        with self.assertRaises(ValueError):
            cancelled_observation(pr,{**run,"path":".github/workflows/other.yml@main"},"a"*40)
        with self.assertRaises(ValueError):
            cancelled_observation(pr,{**run,"pull_requests":[]},"a"*40)
        with self.assertRaises(ValueError):
            cancelled_observation(pr,{**run,"pull_requests":[{"number":49},{"number":50}]},"a"*40)

    def test_get_observation_short_circuits_cancelled_run_without_artifacts(self):
        head="a"*40
        calls=[]
        def get(repo,path):
            calls.append(path)
            if path=="pulls/49":
                return {"state":"open","head":{"sha":head,"repo":{"full_name":"c2melendez/precision-lab-plus"}},
                        "base":{"repo":{"full_name":"c2melendez/precision-lab-plus"}}}
            if path.startswith("actions/runs?"):
                return {"total_count":1,"workflow_runs":[{
                    "id":88,"run_attempt":2,"status":"completed","conclusion":"cancelled","event":"pull_request",
                    "path":".github/workflows/s19-mutation.yml@main","head_sha":head,
                    "created_at":"2026-11-30T00:00:00Z","pull_requests":[{"number":49}]
                }]}
            self.fail(f"unexpected API path: {path}")
        def fetch(repo,path):
            self.fail(f"cancelled observation must not fetch: {path}")
        result=get_observation(get,fetch)
        self.assertEqual(result["status"],"REVIEW_REQUIRED")
        self.assertEqual(result["run_id"],88)
        self.assertEqual(len(calls),3)
        def moved(repo,path):
            if path=="pulls/49":
                return {"state":"open","head":{"sha":head if not hasattr(moved,"seen") else "b"*40,"repo":{"full_name":"c2melendez/precision-lab-plus"}},
                        "base":{"repo":{"full_name":"c2melendez/precision-lab-plus"}}}
            if path.startswith("actions/runs?"):
                moved.seen=True
                return {"total_count":1,"workflow_runs":[{"id":88,"run_attempt":2,"status":"completed","conclusion":"cancelled","event":"pull_request","path":".github/workflows/s19-mutation.yml@main","head_sha":head,"created_at":"2026-11-30T00:00:00Z","pull_requests":[{"number":49}]}]}
            self.fail(f"unexpected API path: {path}")
        with self.assertRaisesRegex(ValueError,"PR moved"):
            get_observation(moved,fetch)

    def test_get_observation_orders_timestamp_offsets_by_instant(self):
        head="a"*40
        def get(repo,path):
            if path=="pulls/49": return {"state":"open","head":{"sha":head,"repo":{"full_name":"c2melendez/precision-lab-plus"}},"base":{"repo":{"full_name":"c2melendez/precision-lab-plus"}}}
            if path.startswith("actions/runs?"):
                rows=[]
                for ident,created in ((87,"2026-11-30T01:00:00+02:00"),(88,"2026-11-30T00:30:00Z")):
                    rows.append({"id":ident,"run_attempt":1,"status":"completed","conclusion":"cancelled","event":"pull_request","path":".github/workflows/s19-mutation.yml@main","head_sha":head,"created_at":created,"pull_requests":[{"number":49}]})
                return {"total_count":2,"workflow_runs":rows}
            self.fail(f"unexpected API path: {path}")
        self.assertEqual(get_observation(get,lambda *_: self.fail("no artifact fetch expected"))["run_id"],88)

    def test_get_observation_rejects_non_string_created_at_as_invalid_evidence(self):
        head="a"*40
        def get(repo,path):
            if path=="pulls/49":
                return {"state":"open","head":{"sha":head,"repo":{"full_name":"c2melendez/precision-lab-plus"}},
                        "base":{"repo":{"full_name":"c2melendez/precision-lab-plus"}}}
            if path.startswith("actions/runs?"):
                return {"total_count":1,"workflow_runs":[{"id":88,"run_attempt":2,"status":"completed","conclusion":"cancelled","event":"pull_request",
                    "path":".github/workflows/s19-mutation.yml@main","head_sha":head,"created_at":None,"pull_requests":[{"number":49}]}]}
            self.fail(f"unexpected API path: {path}")
        with self.assertRaisesRegex(ValueError,"invalid S19 run timestamp"):
            get_observation(get,lambda *_: self.fail("no artifact fetch expected"))
