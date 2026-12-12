"""F27 independently calculated exact branch sets, threshold cases and persistence."""
import sys,tempfile,unittest
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_polynomial_worker import verify_isolated
from mm110_m4_f22 import Store,POOLS,ALL_INDEX,assess

FIXTURES={
"t-4":("(-inf,17/6);(17/6,inf)","(-inf,17/6) union (17/6,inf)"),
"a":("(-inf,5];[-1,inf)","[-1,5]"),
"b":("(-1,inf);(-inf,-5)","(-inf,-5) union (-1,inf)"),
"c1-1":("(-inf,5);(1,inf)","(1,5)"),
"c1-2":("(-inf,1];[-3,inf)","[-3,1]"),
"c1-3":("[9,inf);(-inf,-1]","(-inf,-1] union [9,inf)"),
"c1-5":("[5,inf);(-inf,1/3]","(-inf,1/3] union [5,inf)"),
"c1-4":("(1,inf);(-inf,-5)","(-inf,-5) union (1,inf)"),
"c2-1":("(1,inf);(-inf,7)","(1,7)"),
"c2-2":("(-inf,-5];[1,inf)","(-inf,-5] union [1,inf)"),
"c2-3":("(-inf,7];[7,inf)","[7,7]"),
"c2-4":("(-1/2,inf);(-inf,-1/2)","(-inf,-1/2) union (-1/2,inf)"),
"c2-5":("negativo","vacio"),
"c2-6":("negativo","R"),
"t-3":("(-inf,13/2);(3,inf)","(3,13/2)"),
  "t-1":("(-inf,25/2];[23/2,inf)","[23/2,25/2]"),
"t-2":("(13,inf);(-inf,7)","(-inf,7) union (13,inf)"),
"e-1":("(-inf,1);(0,inf)","(0,1)"),
"e-2":("[-5,inf);(-inf,-5]","R"),
"e-3":("(-inf,9);(9,inf)","vacio")}
def answer(a):
    p,q=FIXTURES[a["id"].removeprefix("m4-f27-")]
    i=ALL_INDEX[a["id"]]
    return p,q,a["choices"].index(i["choices"][i["correct_reason"]])
def respond(s,a):
    p,q,k=answer(a)
    return s.submit("u",a["attempt_id"],q,k,p)

class AbsoluteInequalityTests(unittest.TestCase):
    def test_transfer_zero_threshold_shape_not_announced(self):
        ident="m4-f27-t-4"
        item=ALL_INDEX[ident]
        preview=" ".join(item["choices"])
        self.assertNotIn("excluye únicamente",preview)
        self.assertNotIn("ajustes que anulan la lectura",preview)
        proof,solution=FIXTURES["t-4"]
        self.assertEqual(0,item["correct_reason"])
        self.assertTrue(assess(ident,solution,0,proof)["accepted"])
        self.assertFalse(assess(ident,"R",0,proof)["accepted"])
        self.assertFalse(assess(ident,solution,1,proof)["accepted"])
    def test_bank(self):
        self.assertEqual({"m4-f27-"+k for k in FIXTURES},{i["id"] for i in POOLS["F27"]})
        self.assertEqual(set(Counter(i["subskill"] for i in POOLS["F27"] if i["subskill"] and not i.get("retired_from_new_attempts")).values()),{2,4})
        for i in POOLS["F27"]:
            p,q=FIXTURES[i["id"].removeprefix("m4-f27-")]
            with self.subTest(id=i["id"]):
                self.assertTrue(assess(i["id"],q,0,p)["accepted"])
                self.assertFalse(assess(i["id"],q,1,p)["accepted"])
                self.assertFalse(assess(i["id"],"[999,999]",0,p)["accepted"])
                self.assertFalse(assess(i["id"],q,0,"R;R").get("accepted",False))
    def test_thresholds_and_invalid_proofs(self):
        for expr,p,q,status in [
            ("abs(2x-4)<=6","(-inf,5];[-1,inf)","[-1,5]","VERIFIED"),
            ("abs(2x-4)<=6","(-inf,5];[-1,inf)","(-1,5)","REJECTED"),
            ("abs(x-1)>=3","[4,inf);(-inf,-2]","vacio","REJECTED"),
            ("abs(x-1)>0","(1,inf);(-inf,1)","R","REJECTED"),
            ("abs(x-1)>=0","[1,inf);(-inf,1]","R","VERIFIED"),
            ("abs(x)<-1","negativo","vacio","VERIFIED"),
            ("abs(x)<=-1","negativo","vacio","VERIFIED"),
            ("abs(x)>-1","negativo","R","VERIFIED"),
            ("abs(x)>=-1","negativo","R","VERIFIED"),
            ("abs(x)>=-1","R;R","R","REJECTED"),
            ("abs(x^2)<1","R;R","R","INCONCLUSIVE")]:
            with self.subTest(expr=expr,proof=p):
                self.assertEqual(verify_isolated("absolute_inequality",expr,p,q).status,status)
    def test_p158_zero_threshold_recovery(self):
        self.assertEqual("VERIFIED",verify_isolated("absolute_inequality","abs(-6x+17)>0","(-inf,17/6);(17/6,inf)","(-inf,17/6) union (17/6,inf)").status)
        self.assertEqual("REJECTED",verify_isolated("absolute_inequality","abs(-6x+17)>0","(-inf,17/6);(17/6,inf)","R").status)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"alarm.sqlite";s=Store(path,"F27")
            for _ in range(4):self.assertTrue(respond(s,s.start("u"))["accepted"])
            for suffix in ("3","1","2"):
                item=s.start("u");self.assertEqual("m4-f27-t-"+suffix,item["id"])
                p,q,k=answer(item)
                wrong=item["choices"].index(ALL_INDEX[item["id"]]["choices"][1])
                self.assertFalse(s.submit("u",item["attempt_id"],q,wrong,p)["eligible_evidence"])
                self.assertEqual("T",s.progress("u")["stage"])
            s=Store(path,"F27");item=s.start("u");self.assertEqual("m4-f27-t-4",item["id"])
            self.assertNotIn("expected",item)
            self.assertTrue(respond(s,item)["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("COMPLETE",s.progress("u")["status"])
            print("MM110_P158_ZERO_THRESHOLD F27",flush=True)
    def test_local_progress(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"local.sqlite";s=Store(p,"F27")
            for _ in range(5):
                a=s.start("u");self.assertNotIn("expected",a)
                s=Store(p,"F27");self.assertEqual(a,s.start("u"))
                self.assertTrue(respond(s,a)["accepted"])
            self.assertEqual(s.progress("u")["mastery"],"MASTERED")
            self.assertEqual(Store(p,"F26").progress("u")["completed"],0)
            while s.progress("u")["coverage"]["available"]:
                r=respond(s,s.start("u","coverage"))
                self.assertTrue(r["coverage_evidence"]);self.assertFalse(r["eligible_evidence"])
            self.assertEqual(s.progress("u")["coverage"]["missing"],[])
            a=s.start("u","exam")
            self.assertEqual(respond(s,a),{"status":"RECORDED"})
            self.assertTrue(Store(p,"F27").finish_exam("u",a["attempt_id"])["accepted"])
