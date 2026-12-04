"""F26 independent expected answers, original domain and persisted progression."""
import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_polynomial_worker import verify_isolated
from mm110_m4_f22 import Store,POOLS,ALL_INDEX,assess

FIXTURES={
"a":("1|x+2|x-1","(-inf,-2] union (1,inf)"),
"b":("2|x-2;x+2|x-2","[-2,2) union (2,inf)"),
"c1-1":("-3|x-4|x+3","(-3,4)"),
"c1-2":("2|x+5|x-2","[-5,2)"),
"c1-3":("1|4|x-1","(1,inf)"),
"c1-4":("-1|1-x|x+1","(-1,1]"),
"c2-1":("1|x-1;x+1|x-1","(-inf,-1]"),
"c2-2":("-4|x-4;x+4|x+4","(-inf,-4) union (-4,4)"),
"c2-3":("-2|x-3|x+2;x+2","(3,inf)"),
"c2-4":("5|x+1;x+1|x-5","(-inf,5)"),
"c2-5":("-2|0|x+2","(-inf,-2) union (-2,inf)"),
"c2-6":("7|0|x-7","vacio"),
"t-3":("11|x-11;x+11|x-11","[-11,11) union (11,inf)"),
  "t-1":("-1|x-6|x+1","(-inf,-1) union [6,inf)"),
"t-2":("5|x-5;x+5|x-5","(-5,5) union (5,inf)"),
"e-1":("3|x+4|x-3","[-4,3)"),
"e-2":("-3|x-3;x+3|x+3","[3,inf)"),
"e-3":("2|1|x-2;x-2","vacio")}
def answer(a):
    p,q=FIXTURES[a["id"].removeprefix("m4-f26-")]
    i=ALL_INDEX[a["id"]]
    return p,q,a["choices"].index(i["choices"][i["correct_reason"]])
def respond(s,a):
    p,q,k=answer(a)
    return s.submit("u",a["attempt_id"],q,k,p)

class RationalSignTests(unittest.TestCase):
    def test_bank(self):
        self.assertEqual({"m4-f26-"+k for k in FIXTURES},{i["id"] for i in POOLS["F26"]})
        for i in POOLS["F26"]:
            p,q=FIXTURES[i["id"].removeprefix("m4-f26-")]
            with self.subTest(id=i["id"]):
                self.assertTrue(assess(i["id"],q,0,p)["accepted"])
                self.assertFalse(assess(i["id"],q,1,p)["accepted"])
                self.assertFalse(assess(i["id"],"[999,999]",0,p)["accepted"])
                self.assertFalse(assess(i["id"],q,0,"ninguno|1|1").get("accepted",False))
    def test_hole_and_pole(self):
        for expr,p,q,status in [
            ("(x^2-4)/(x-2)>=0","2|x-2;x+2|x-2","[-2,inf)","REJECTED"),
            ("(x^2-4)/(x-2)>=0","2|x+2|1","[-2,2) union (2,inf)","REJECTED"),
            ("(x^2-4)/(x-2)>=0","2|x-2;x+2|x-2","[-2,2) union (2,inf)","VERIFIED"),
            ("(x+2)/(x-1)>=0","1|x+2|x-1","(-inf,-2] union [1,inf)","REJECTED"),
            ("1/(x^2-2)>0","ninguno|1|x^2-2","R","INCONCLUSIVE")]:
            with self.subTest(expr=expr,proof=p):
                self.assertEqual(verify_isolated("rational_sign",expr,p,q).status,status)
    def test_local_progress(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"local.sqlite";s=Store(p,"F26")
            for _ in range(5):
                a=s.start("u");self.assertNotIn("expected",a)
                s=Store(p,"F26");self.assertEqual(a,s.start("u"))
                self.assertTrue(respond(s,a)["accepted"])
            self.assertEqual(s.progress("u")["mastery"],"MASTERED")
            self.assertEqual(Store(p,"F25").progress("u")["completed"],0)
            while s.progress("u")["coverage"]["available"]:
                r=respond(s,s.start("u","coverage"))
                self.assertTrue(r["coverage_evidence"]);self.assertFalse(r["eligible_evidence"])
            self.assertEqual(s.progress("u")["coverage"]["missing"],[])
            a=s.start("u","exam")
            self.assertEqual(respond(s,a),{"status":"RECORDED"})
            self.assertTrue(Store(p,"F26").finish_exam("u",a["attempt_id"])["accepted"])
