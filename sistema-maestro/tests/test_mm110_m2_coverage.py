"""Recovery variants, coverage and non-promotion."""
import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_m2_f08 import Store,POOLS,SUBSKILLS,RECOVERY,ALL_INDEX,assess
from test_mm110_m2_f12_f13 import solve
from test_mm110_m2_f08 import CASES
from test_mm110_m2_f09 import FIXTURES as F09
from test_mm110_m2_f10_f11 import FIXTURES as F1011
from test_mm110_m2_f12_f13 import FIXTURES as F1213

FIXTURES={
"m2-f08-c1-1-reserve":[["2/3","-7"],0,None],
"m2-f08-c2-1-reserve":[["13"],0,None],
"m2-f08-t-1-reserve":[["-6"],2,None],
"m2-f09-c1-1-reserve":[["x-7","x-4",["-4","4"]],0,None],
"m2-f09-c2-1-reserve":[["x-2","x-11",["-8","11"]],1,None],
"m2-f09-t-1-reserve":[["x-5","x+1",["10","-1","5"]],2,None],
"m2-f10-c1-1-reserve":[["3x+14","(x+4)^2",["-4"]],0,"(x+4)^2"],
"m2-f10-c2-1-reserve":[["2x+9","x+2",["-2"]],1,"x+2"],
"m2-f10-t-1-reserve":[["7x-21","(x-7)*(x+7)",["7","-7"]],2,"(x-7)*(x+7)"],
"m2-f11-c1-1-reserve":[["5x-4","4*(x-2)",["0","2"]],0,None],
"m2-f11-c2-1-reserve":[["3","x+8",["0","-8"]],1,None],
"m2-f11-t-1-reserve":[["x+9","x-7",["0","7"]],2,None],
"m2-f12-c1-1-reserve":[["36","1",[]],0,None],
"m2-f12-c1-2-reserve":[["3*sqrt(3)","1",[]],1,None],
"m2-f12-c2-1-reserve":[["x>=6","1",[]],2,None],
"m2-f12-c2-3-reserve":[["x<=6","1",[]],0,None],
"m2-f12-t-1-reserve":[["cbrt(2)","1",[]],1,None],
"m2-f13-c1-1-reserve":[["2*sqrt(11)","11",[]],2,None],
"m2-f13-c2-1-reserve":[["2*sqrt(2)+1","7",[]],0,None],
"m2-f13-t-1-reserve":[["sqrt(14)+3","1",[]],1,None],
"m2-f08-c1-recovery":[["3","-4"],1,None],
"m2-f08-c2-recovery":[["6","-2"],2,None],
"m2-f08-t-recovery":[["0","-7"],0,None],
"m2-f09-c1-recovery":[["3x","x-2",["2","5"]],1,None],
"m2-f09-c2-recovery":[["x-4","x-1",["-6","1","4"]],2,None],
"m2-f09-t-recovery":[["x+5","x+3",["7","-3"]],0,None],
"m2-f10-c1-recovery":[["3x+3","(x-1)^2*(x+5)",["1","-5"]],1,"(x-1)^2*(x+5)"],
"m2-f10-c2-recovery":[["x+30","(x-2)*(x+6)",["2","-6"]],2,"(x-2)*(x+6)"],
"m2-f10-t-recovery":[["0","1",["-9"]],0,"x+9"],
"m2-f11-c1-recovery":[["3x+4","5",["0"]],1,None],
"m2-f11-c2-recovery":[["4","7-x",["3","7"]],2,None],
"m2-f11-t-recovery":[["2","x+7",["-4","-7"]],0,None],
"m2-f12-c1-recovery":[["9/16","1",[]],1,None],
"m2-f12-c2-recovery":[["abs(3*x-15)","1",[]],2,None],
"m2-f12-t-recovery":[["no real","1",[]],0,None],
"m2-f13-c1-recovery":[["3*sqrt(7)","7",[]],1,None],
"m2-f13-c2-recovery":[["sqrt(17)-sqrt(5)","3",[]],2,None],
"m2-f13-t-recovery":[["4-sqrt(7)","3",[]],0,None]
}

def values(i):
    f=i.split("-")[1]
    if i in FIXTURES:
        e,key,lcd=FIXTURES[i]
        if f=="f08":return e,None,None,None,key
        p,q,ex=e
        return ex,p,q,lcd,key
    if i in CASES:return CASES[i],None,None,None,0
    if i in F09:
        p,q,ex=F09[i];return ex,p,q,None,0
    if i in F1011:
        p,q,ex,lcd,key=F1011[i];return ex,p,q,lcd,key
    p,q,key=F1213[i];return [],p,q,None,key

def respond(s,u,a,wrong=False):
    ex,p,q,lcd,key=values(a["id"])
    reason=a["choices"].index(ALL_INDEX[a["id"]]["choices"][(key+1)%3 if wrong else key])
    return s.submit(u,a["attempt_id"],ex,reason,p,q,lcd)

class M2CoverageTests(unittest.TestCase):
    def test_recovery_exact(self):
        self.assertEqual(len(RECOVERY),38)
        from collections import Counter
        counts=Counter(SUBSKILLS.values())
        self.assertEqual(len(counts),38)
        self.assertEqual(set(counts.values()),{2})
        self.assertEqual(set(SUBSKILLS),{i["id"] for pool in POOLS.values() for i in pool if i["stage"] in ("C1","C2","T")})
        self.assertEqual(len({i["expression"] for i in ALL_INDEX.values()}),len(ALL_INDEX))
        for i in RECOVERY:
            ex,p,q,lcd,key=values(i["id"])
            with self.subTest(item=i["id"]):
                self.assertTrue(assess(i["id"],ex,key,p,q,lcd)["accepted"])
                self.assertFalse(assess(i["id"],ex,(key+1)%3,p,q,lcd)["accepted"])
    def test_diagnostic_separation_resume_and_exhaustion(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"m2.sqlite";s=Store(path)
            with self.assertRaises(ValueError):s.coverage_start("u","F08")
            for f in POOLS:
                for _ in range(5):self.assertTrue(solve(s,"u",s.start("u",f))["accepted"])
                before=s.progress("u",f)
                self.assertEqual(before["mastery"],"MASTERED")
                report=before["subskill_coverage"]
                self.assertGreater(len(report["not_observed"]),0)
                target=next(x for x in reversed(report["not_observed"]) if x not in report["exhausted"])
                with self.assertRaises(ValueError):s.coverage_start("u",f,"unknown skill")
                a=s.coverage_start("u",f,target)
                self.assertEqual(target,SUBSKILLS[a["id"]])
                self.assertTrue(a["coverage_only"])
                self.assertNotIn("expected",a)
                self.assertEqual(a,Store(path).coverage_start("u",f,target))
                with self.assertRaises(ValueError):s.coverage_start("u",f,"unknown skill")
                self.assertEqual(a,s.active("u"))
                with self.assertRaises(ValueError):s.start("u",f,True)
                bad=respond(s,"u",a,True)
                self.assertFalse(bad["coverage_evidence"])
                self.assertFalse(bad["eligible_evidence"])
                self.assertIn(target,s.progress("u",f)["subskill_coverage"]["review_after_attempt"])
                while s.progress("u",f)["subskill_coverage"]["available"]:
                    a=s.coverage_start("u",f)
                    r=respond(s,"u",a)
                    self.assertTrue(r["coverage_evidence"])
                    self.assertFalse(r["eligible_evidence"])
                after=s.progress("u",f)
                self.assertEqual(after["mastery"],before["mastery"])
                self.assertEqual(after["completed"],before["completed"])
                with self.assertRaises(ValueError):s.coverage_start("u",f)
                self.assertEqual(after["subskill_coverage"]["available"],0)
            self.assertEqual(s.cumulative_status("u")["balanced_remaining"],3)
