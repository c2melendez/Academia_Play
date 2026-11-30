import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"stem"))
from runner_evidence import REQUIRED,ORIGIN,ALIAS,CMD,inspect_primary,compare_primary,observe_play

SHA="a"*40
class RunnerEvidenceTests(unittest.TestCase):
    def fixture(self,shared):
        names=["build","lint","inventario_por_item_y_calidad",ORIGIN,ALIAS]+sorted(REQUIRED-{"build","lint","inventario_por_item_y_calidad",ORIGIN,ALIAS})
        rows=[{"name":n,"required":True,"status":"PASS","exit_code":0,"command":CMD if n in (ORIGIN,ALIAS) else ["python",n],"seconds":2,"stdout":"success","stderr":""} for n in names]
        if shared:
            rows[4].update(seconds=0,shared_execution_from=ORIGIN)
            rows[4].pop("stdout");rows[4].pop("stderr")
        return {"module":"M0","revision":SHA,"version":2 if shared else 1,"status":"PASS","stages":rows},{"integrity":"PASS","closure_ready":True,"pass":31,"fail":0,"problems":[],"shared_obligations":int(shared),"executed_pass":31-int(shared)}
    def test_same_obligations_with_one_less_execution(self):
        before=inspect_primary(*self.fixture(False),SHA,False)
        after=inspect_primary(*self.fixture(True),SHA,True)
        r=compare_primary(before,after)
        self.assertEqual(r["removed_invocations"],1)
        self.assertIsNone(r["causal_saved_seconds"])
    def test_reject_fake_origin_missing_stage_and_verifier(self):
        for mutate in (lambda r,v:r["stages"].pop(),lambda r,v:r["stages"][4].update(shared_execution_from="lint"),
                         lambda r,v:r["stages"][4].update(stdout="fake"),lambda r,v:r["stages"][3].update(exit_code=1),
                         lambda r,v:v.update(closure_ready=False),lambda r,v:r["stages"][3].update(shared_execution_from="lint")):
            r,v=self.fixture(True);mutate(r,v)
            with self.assertRaises(ValueError):inspect_primary(r,v,SHA,True)
    def test_pending_no_historical_fallback(self):
        r={"workflow_id":419377167,"head_sha":SHA,"event":"push","head_branch":"main","id":42,"status":"in_progress","created_at":"2026-11-30T00:00:00Z"}
        o=observe_play(SHA,lambda *args:{"total_count":1,"workflow_runs":[r]},lambda *args:self.fail("no fetch"))
        self.assertEqual(o["status"],"CURRENT_RUN_PENDING")

    def test_before_and_after_ordinals_are_not_comparable(self):
        r,v=self.fixture(False)
        rows=r["stages"]
        origin=rows.pop(3)
        rows.insert(1,origin)
        before=inspect_primary(r,v,SHA,False)
        after=inspect_primary(*self.fixture(True),SHA,True)
        self.assertEqual(compare_primary(before,after)["removed_invocations"],1)
        r,v=self.fixture(True)
        rows=r["stages"]
        origin,alias=rows[3:5]
        del rows[3:5]
        rows[1:1]=[origin,alias]
        wrong=inspect_primary(r,v,SHA,True)
        with self.assertRaises(ValueError):compare_primary(before,wrong)
