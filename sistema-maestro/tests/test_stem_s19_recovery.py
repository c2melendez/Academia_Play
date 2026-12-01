import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"stem"))
from s19_recovery import PATTERNS,residual_plan,digest_ids,verify_dynamic_preflight,verify_dynamic_aggregate,observe_dynamic_campaign,verify_dynamic_shard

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

    def dynamic_fixture(self):
        p,r=self.fixture()
        universe=set(r[0]["inventory"])
        parsing=sorted(k for k in universe if k.startswith("app.services.parsing"))
        p["partitions"]={"parsing-01":parsing,**{s:list(v) for s,v in PATTERNS.items() if s!="parsing"}}
        raw="\n".join(f"{k}: "+("killed" if k==p["witness"] else "not checked") for k in sorted(universe))
        return p,raw

    def test_dynamic_preflight_preserves_exact_union(self):
        p,raw=self.dynamic_fixture()
        universe,parts=verify_dynamic_preflight(p,raw)
        self.assertEqual(len(universe),9)
        self.assertEqual(len(parts["parsing-01"]),3)
        p["partitions"]["parsing-01"].pop()
        with self.assertRaises(ValueError):verify_dynamic_preflight(p,raw)

    def test_dynamic_aggregate_never_accepts_and_rejects_missing_ids(self):
        p,raw=self.dynamic_fixture()
        universe,parts=verify_dynamic_preflight(p,raw)
        r={"schema":2,"status":"EXECUTION_COMPLETE_NOT_ACCEPTANCE","acceptance":"REVIEW_REQUIRED","baseline_comparable":None,
           "identity":p["identity"],"preflight_inventory_sha256":p["inventory_sha256"],"partitions":list(parts),
           "mutants":{k:"killed" for k in universe},"total":len(universe),"counts":{"killed":len(universe)},"score_killed_percent":100}
        self.assertEqual(verify_dynamic_aggregate(r,p,universe,parts)["acceptance"],"REVIEW_REQUIRED")
        r["mutants"].pop(next(iter(universe)))
        with self.assertRaises(ValueError):verify_dynamic_aggregate(r,p,universe,parts)

    def test_pending_current_campaign_requires_no_artifact_or_dispatch(self):
        sha="a"*40;base="b"*40
        pr={"head":{"sha":sha},"base":{"ref":"canonical"}}
        r={"id":12,"run_attempt":1,"status":"in_progress","conclusion":None,"pull_requests":[{"number":49,"base":{"sha":base}}]}
        def get(path):
            if path=="git/ref/heads/canonical":return {"object":{"sha":base}}
            if path=="pulls/49":return pr
            raise AssertionError(path)
        row=observe_dynamic_campaign(r,pr,{},get,lambda path:self.fail("unexpected artifact request"))
        self.assertEqual(row["decision"],"WAIT")
        self.assertEqual(row["status"],"CURRENT_CAMPAIGN_PENDING")
        self.assertFalse(row["historical_reuse_authorized"])

    def test_dynamic_shard_receipt_requires_exact_identity_and_terminal_scope(self):
        p,raw=self.dynamic_fixture()
        universe,parts=verify_dynamic_preflight(p,raw)
        name="parsing-01"
        row={"schema":2,"shard":name,"identity":dict(p["identity"]),"exit_code":0,
             "preflight_inventory_sha256":p["inventory_sha256"],"patterns":p["partitions"][name],
             "inventory":{k:"survived" if k in parts[name] else "not checked" for k in universe}}
        self.assertEqual(verify_dynamic_shard(name,row,p,universe,parts[name]),
                         {k:"survived" for k in parts[name]})
        from copy import deepcopy
        outside=next(k for k in universe if k not in parts[name])
        inside=next(iter(parts[name]))
        for alter in (lambda r:r.update(exit_code=137),
                      lambda r:r.update(exit_code=False),
                      lambda r:r.update(preflight_inventory_sha256="c"*64),
                      lambda r:r["identity"].update(checkout="c"*40),
                      lambda r:r.update(patterns=[]),
                      lambda r:r["inventory"].update({inside:"not checked"}),
                      lambda r:r["inventory"].update({outside:"killed"}),
                      lambda r:r["inventory"].pop(outside)):
            damaged=deepcopy(row);alter(damaged)
            with self.subTest(alter=alter),self.assertRaises(ValueError):
                verify_dynamic_shard(name,damaged,p,universe,parts[name])
