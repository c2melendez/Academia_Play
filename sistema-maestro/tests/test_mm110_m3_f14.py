"""Independent linear equation cases and evidence boundaries."""
import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_polynomial_worker import verify_isolated
from mm110_m3_f14 import Store,INDEX,assess
FIXTURES={
"m3-f14-t-4":["0=0","R",0],
"m3-f14-a":["x=5","5",0],
"m3-f14-b":["2x=8","4",1],
"m3-f14-c1-1":["2x-8=6","7",2],
"m3-f14-c1-2":["x+5=12","7",0],
"m3-f14-c2-1":["0=0","R",1],
"m3-f14-c2-2":["8=-2","vacio",2],
"m3-f14-c2-3":["0=0","R",0],
"m3-f14-c2-4":["18=17","vacio",1],
"m3-f14-t-3":["7=19","vacio",0],
"m3-f14-t-1":["6x=36","6",2],
"m3-f14-t-2":["4x+4=24","5",0],
"m3-f14-e-1":["x+6=13","7",1],
"m3-f14-e-2":["0=0","R",2],
"m3-f14-e-3":["-5=6","vacio",0]
}
def submit(s,u,a,wrong=False):
    step,solution,key=FIXTURES[a["id"]]
    reason=a["choices"].index(INDEX[a["id"]]["choices"][(key+1)%3 if wrong else key])
    return s.submit(u,a["attempt_id"],step,solution,reason)
class F14Tests(unittest.TestCase):
    def test_exact_and_adversarial(self):
        self.assertEqual(set(FIXTURES),set(INDEX))
        from collections import Counter
        self.assertEqual(set(Counter(i["subskill"] for i in INDEX.values() if i["subskill"]).values()),{2,4})
        self.assertEqual(len({i["expression"] for i in INDEX.values()}),len(INDEX))
        for ident,(step,solution,key) in FIXTURES.items():
            with self.subTest(ident=ident):
                self.assertTrue(assess(ident,step,solution,key)["accepted"])
                self.assertFalse(assess(ident,step,solution,(key+1)%3)["accepted"])
                self.assertFalse(assess(ident,step,"999",key)["accepted"])
        for original,step,ans,reason_step,status,reason in [
            ("2x+3=11","2x=8","4","2x=8","VERIFIED","EXACT_LINEAR_STEP_AND_SET"),
            ("2x+3=11","2x=11","4","2x=8","REJECTED","STEP_NOT_EQUIVALENT"),
            ("2x+3=11","0=0","4","2x=8","REJECTED","STEP_NOT_EQUIVALENT"),
            ("2x+3=11","2x+3=11","4","2x=8","REJECTED","STEP_NOT_CHANGED"),
            ("2x+3=11","x=4","4","2x=8","REJECTED","STEP_NOT_REVERSIBLE_OPERATION"),
            ("2x+3=11","4x+6=22","4","2x=8","REJECTED","STEP_REASON_MISMATCH"),
            ("3x+1=2","3x=1","1/3","3x=1","VERIFIED","EXACT_LINEAR_STEP_AND_SET"),
            ("x^2=4","x=2","2","x=2","INCONCLUSIVE","COMPUTATION_LIMIT"),
            ("x+1=2","x/(x-x)=1","1","x=1","REJECTED","INVALID_FORMAT_OR_DOMAIN")]:
            with self.subTest(original=original,step=step):
                v=verify_isolated("linear_step",original,step,ans,reason_step)
                self.assertEqual((v.status,v.reason),(status,reason))
    def test_p158_identity_recovery(self):
        self.assertEqual("VERIFIED",verify_isolated("linear_step","17(x-3)=17x-51","0=0","R","0=0").status)
        self.assertEqual("REJECTED",verify_isolated("linear_step","17(x-3)=17x-51","0=0","0","0=0").status)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"identity.sqlite";s=Store(path)
            for _ in range(4):self.assertTrue(submit(s,"u",s.start("u"))["accepted"])
            for suffix in ("3","1","2"):
                item=s.start("u");self.assertEqual("m3-f14-t-"+suffix,item["id"])
                bad=submit(s,"u",item,True)
                self.assertFalse(bad["eligible_evidence"])
                self.assertEqual("T",s.progress("u")["stage"])
            s=Store(path);item=s.start("u")
            self.assertEqual("m3-f14-t-4",item["id"])
            self.assertNotIn("expected",item)
            self.assertTrue(submit(s,"u",item)["eligible_evidence"])
            self.assertEqual("COMPLETE",s.progress("u")["status"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            print("MM110_P158_IDENTITY F14",flush=True)
    def test_route_coverage_exam(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"s.sqlite";s=Store(path)
            a=s.start("u","tutor","A");self.assertFalse(submit(s,"u",a)["eligible_evidence"])
            self.assertEqual(s.progress("u")["completed"],0)
            for _ in range(5):
                a=s.start("u")
                self.assertEqual(a,Store(path).active("u"))
                self.assertNotIn("expected",a)
                self.assertTrue(submit(s,"u",a)["accepted"])
            p=s.progress("u");self.assertEqual(p["mastery"],"MASTERED")
            self.assertEqual(len(p["coverage"]["observed"]),3)
            target=p["coverage"]["missing"][0]
            with self.assertRaises(ValueError):s.start("u","coverage",skill="unknown skill")
            a=s.start("u","coverage",skill=target)
            self.assertEqual(target,s.index[a["id"]]["subskill"])
            self.assertEqual(a,s.start("u","coverage",skill=target))
            with self.assertRaises(ValueError):s.start("u","coverage",skill="unknown skill")
            r=submit(s,"u",a);self.assertTrue(r["coverage_evidence"]);self.assertFalse(r["eligible_evidence"])
            self.assertEqual(len(s.progress("u")["coverage"]["observed"]),4)
            a=s.start("u","exam")
            with patch("mm110_m3_f14.assess",side_effect=AssertionError("early oracle")):
                self.assertEqual(submit(s,"u",a),{"status":"RECORDED"})
            with self.assertRaises(ValueError):s.start("u","tutor","B")
            r=s.finish_exam("u",a["attempt_id"]);self.assertTrue(r["accepted"]);self.assertFalse(r["eligible_evidence"])
            self.assertEqual(s.progress("u")["mastery"],"MASTERED")
            self.assertIsNone(s.active("other"))
