"""F23 independent answer fixtures, reason-step binding and local progression."""
import sys,tempfile,unittest
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_m4_f22 import Store,POOLS,ALL_INDEX,assess
from mm110_polynomial_worker import verify_isolated

FIXTURES={
"t-4":("-8<=2","R"),
"a":("3x<12","(-inf,4)"),
"b":("x<-5","(-inf,-5)"),
"c1-1":("x<=5/2","(-inf,5/2]"),
"c1-2":("x>15","(15,inf)"),
"c1-3":("3x-2>=13","[5,inf)"),
"c1-4":("2x<-6","(-inf,-3)"),
"c2-1":("x>=-18/5","[-18/5,inf)"),
"c2-2":("x<=-12","(-inf,-12]"),
"c2-3":("-2<1","R"),
"c2-4":("7>=7","R"),
"c2-5":("-9>-2","vacio"),
"c2-6":("1<1","vacio"),
"t-3":("-8x<-23","(23/8,inf)"),
  "t-1":("-2x>=-8","(-inf,4]"),
"t-2":("9x>27","(3,inf)"),
"e-1":("x>-2","(-2,inf)"),
"e-2":("5x<=15","(-inf,3]"),
"e-4":("7x<=19","(-inf,19/7]"),
"e-3":("6>10","vacio")}
def respond(s,a):
    i=ALL_INDEX[a["id"]]
    p,q=FIXTURES[a["id"].removeprefix("m4-f23-")]
    k=a["choices"].index(i["choices"][i["correct_reason"]])
    return s.submit("u",a["attempt_id"],q,k,p)

class F23Tests(unittest.TestCase):
    def test_bank(self):
        self.assertEqual({"m4-f23-"+k for k in FIXTURES},{i["id"] for i in POOLS["F23"]})
        self.assertEqual(set(Counter(i["subskill"] for i in POOLS["F23"] if i["subskill"]).values()),{2,4})
        for i in POOLS["F23"]:
            ident=i["id"];p,q=FIXTURES[ident.removeprefix("m4-f23-")];k=i["correct_reason"]
            with self.subTest(ident=ident):
                self.assertTrue(assess(ident,q,k,p)["accepted"])
                self.assertFalse(assess(ident,q,(k+1)%3,p)["accepted"])
                self.assertFalse(assess(ident,"[999,999]",k,p)["accepted"])

    def test_transfer_context_supplies_initial_value_and_rate(self):
        items = {i["id"]: i for i in POOLS["F23"]}
        t1 = items["m4-f23-t-1"]
        self.assertIn("inicial del sensor es 11", t1["prompt"])
        self.assertIn("disminuye 2 unidades", t1["prompt"])
        self.assertIn("al menos 3", t1["prompt"])
        self.assertEqual("-2x+11>=3", t1["expression"])
        t2 = items["m4-f23-t-2"]
        self.assertIn("inicia en 4", t2["prompt"])
        self.assertIn("aumenta 9 unidades", t2["prompt"])
        self.assertIn("superar 31", t2["prompt"])
        self.assertEqual("9x+4>31", t2["expression"])

    def test_reason_binding(self):
        self.assertEqual(verify_isolated("affine_inequality_reason","3x+5<17","6x+10<34","(-inf,4)","3x<12").reason,"INEQUALITY_REASON_STEP_MISMATCH")
    def test_local_progress(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"local.sqlite";s=Store(p,"F23")
            for _ in range(5):
                a=s.start("u");self.assertNotIn("expected",a)
                s=Store(p,"F23");self.assertEqual(a,s.start("u"))
                self.assertTrue(respond(s,a)["accepted"])
            self.assertEqual(s.progress("u")["mastery"],"MASTERED")
            self.assertEqual(Store(p,"F22").progress("u")["completed"],0)
            while s.progress("u")["coverage"]["available"]:
                r=respond(s,s.start("u","coverage"))
                self.assertTrue(r["coverage_evidence"]);self.assertFalse(r["eligible_evidence"])
            self.assertEqual(s.progress("u")["coverage"]["missing"],[])
            a=s.start("u","exam")
            self.assertEqual(respond(s,a),{"status":"RECORDED"})
            self.assertTrue(Store(p,"F23").finish_exam("u",a["attempt_id"])["accepted"])
