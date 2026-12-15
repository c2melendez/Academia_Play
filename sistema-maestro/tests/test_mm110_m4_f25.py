"""Independent expected sets and factor completeness in the isolated worker."""
import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_polynomial_worker import verify_isolated
from mm110_m4_f22 import Store,POOLS,ALL_INDEX,assess

FIXTURES={
"t-4":("x^2+9;x-14;x-14","(-inf,14) union (14,inf)"),
"a":("x-1;x+2","(-inf,-2) union (1,inf)"),
"b":("x-2;x-2;x+1","(-inf,-1] union [2,2]"),
"c1-1":("x-3;x+4","(-4,3)"),
"c1-2":("-2;x+1;x-5","[-1,5]"),
"c1-3":("x-2;x-3","[2,3]"),
"c1-4":("x+4;x-3","(-inf,-4) union (3,inf)"),
"c2-1":("x+2;x+2;x-4","[-2,-2] union [4,inf)"),
"c2-2":("x-5;x-5;x+2","(-inf,-2)"),
"c2-3":("x^2+1;x-3","(-inf,3]"),
"c2-4":("-1;x^2+4;x+1","(-inf,-1)"),
"c2-5":("x^2+1","R"),
"c2-6":("x^2+4","vacio"),
"t-3":("x-11;x-11;x+4","(-inf,-4] union [11,11]"),
  "t-1":("x-2;x-6","[2,6]"),
"t-2":("x+3;x-7","(-inf,-3] union [7,inf)"),
"e-1":("x-4;x+4","(-4,4)"),
"e-2":("x-1;x-1","R"),
"e-3":("-1;x+2;x+2","vacio")}
def answer(a):
    p,q=FIXTURES[a["id"].removeprefix("m4-f25-")]
    i=ALL_INDEX[a["id"]]
    return p,q,a["choices"].index(i["choices"][i["correct_reason"]])
def respond(s,a):
    p,q,k=answer(a)
    return s.submit("u",a["attempt_id"],q,k,p)

class SignTests(unittest.TestCase):
    def test_transfer_sign_regions_not_preannounced_in_reasoning(self):
        forbidden={
            "m4-f25-t-1":("región entre raíces",),
            "m4-f25-t-2":("fuera del intervalo",),
            "m4-f25-t-3":("aunque esté aislado","punto aislado","La expresión tiene un factor repetido"),
            "m4-f25-t-4":("Distingue los factores sin ceros reales de los repetidos",),
        }
        for ident,leaks in forbidden.items():
            with self.subTest(id=ident):
                item=ALL_INDEX[ident]
                preview=item["prompt"]+" "+" ".join(item["choices"])
                for leak in leaks:
                    self.assertNotIn(leak,preview)
                factors,solution=FIXTURES[ident.removeprefix("m4-f25-")]
                self.assertEqual(0,item["correct_reason"])
                self.assertTrue(assess(ident,solution,0,factors)["accepted"])
                self.assertFalse(assess(ident,solution,1,factors)["accepted"])
                self.assertFalse(assess(ident,"R",0,factors)["accepted"])
    def test_polynomial_bank(self):
        self.assertEqual({"m4-f25-"+k for k in FIXTURES},{i["id"] for i in POOLS["F25"]})
        for i in POOLS["F25"]:
            p,q=FIXTURES[i["id"].removeprefix("m4-f25-")]
            with self.subTest(id=i["id"]):
                self.assertTrue(assess(i["id"],q,0,p)["accepted"])
                self.assertFalse(assess(i["id"],q,1,p)["accepted"])
                self.assertFalse(assess(i["id"],"[999,999]",0,p)["accepted"])
                self.assertFalse(assess(i["id"],q,0,"1")["accepted"])
    def test_complete_factor_proof(self):
        for expr,p,q,status in [
            ("(x-2)^2(x+4)<=0","x-2;x-2;x+4","(-inf,-4] union [2,2]","VERIFIED"),
            ("(x-2)^2(x+4)<=0","x-2;x+4","(-inf,-4] union [2,2]","REJECTED"),
            ("x^2-2>0","x^2-2","R","INCONCLUSIVE"),
            ("(x-1)^2>0","x-1;x-1","(-inf,1) union (1,inf)","VERIFIED"),
            ("x^8>=0","x;x;x;x;x;x;x;x","R","VERIFIED"),
            ("x^9>=0","x^9","R","INCONCLUSIVE")]:
            with self.subTest(expr=expr,proof=p):
                self.assertEqual(verify_isolated("polynomial_sign",expr,p,q).status,status)
    def test_rational_original_exclusions(self):
        for expr,p,q,status in [
            ("(x^2-9)/(x-3)>=0","3|x-3;x+3|x-3","[-3,3) union (3,inf)","VERIFIED"),
            ("(x^2-9)/(x-3)>=0","ninguno|x-3;x+3|x-3","[-3,inf)","REJECTED"),
            ("(x^2-9)/(x-3)>=0","3|x-3;x+3|x-3","[-3,inf)","REJECTED"),
            ("(x+1)/(x-2)<0","2|x+1|x-2","(-1,2)","VERIFIED"),
            ("(x-1)/(x-1)>=1","1|0|x-1","(-inf,1) union (1,inf)","VERIFIED"),
            ("1/(x^2-2)>0","ninguno|1|x^2-2","R","INCONCLUSIVE")]:
            with self.subTest(expr=expr,proof=p):
                self.assertEqual(verify_isolated("rational_sign",expr,p,q).status,status)
    def test_local_progress(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"local.sqlite";s=Store(p,"F25")
            for _ in range(5):
                a=s.start("u");self.assertNotIn("expected",a)
                s=Store(p,"F25");self.assertEqual(a,s.start("u"))
                self.assertTrue(respond(s,a)["accepted"])
            self.assertEqual(s.progress("u")["mastery"],"MASTERED")
            self.assertEqual(Store(p,"F24").progress("u")["completed"],0)
            while s.progress("u")["coverage"]["available"]:
                r=respond(s,s.start("u","coverage"))
                self.assertTrue(r["coverage_evidence"]);self.assertFalse(r["eligible_evidence"])
            self.assertEqual(s.progress("u")["coverage"]["missing"],[])
            a=s.start("u","exam")
            self.assertEqual(respond(s,a),{"status":"RECORDED"})
            self.assertTrue(Store(p,"F25").finish_exam("u",a["attempt_id"])["accepted"])
