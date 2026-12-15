"""F26 independent expected answers, original domain and persisted progression."""
import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_polynomial_worker import verify_isolated
from mm110_m4_f22 import Store,POOLS,ALL_INDEX,assess

FIXTURES={
"t-4":("12;9|x-12;x+7;x+7|x-12;x-9;x-9","[-7,-7]"),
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
    def test_transfer_reasons_do_not_supply_cancellation_or_exact_exclusions(self):
        for ident,forbidden in (
            ("m4-f26-t-3",("x+11","distinto de 11","valor 11","punto de cancelación")),
            ("m4-f26-t-4",("−7","9 y 12","solo su cero","Distingue el hueco por cancelación","Un cociente de cuadrados es no negativo")),
        ):
            with self.subTest(ident=ident):
                item=ALL_INDEX[ident]
                self.assertEqual(0,item["correct_reason"])
                correct=item["prompt"]+" "+item["choices"][0]
                for phrase in forbidden:
                    self.assertNotIn(phrase,correct)
                proof,solution=FIXTURES[ident.removeprefix("m4-f26-")]
                self.assertTrue(assess(ident,solution,0,proof)["accepted"])
                self.assertFalse(assess(ident,solution,1,proof)["accepted"])
    def test_p153_distinct_reasoning_and_recovery(self):
        original="((x-12)*(x+7)^2)/((x-12)*(x-9)^2)<=0"
        proof="12;9|x-12;x+7;x+7|x-12;x-9;x-9"
        solution="[-7,-7]"
        for p,z,want in ((proof,solution,"VERIFIED"),("9|x+7;x+7|x-9;x-9",solution,"REJECTED"),(proof,"[-7,-7] union [12,12]","REJECTED")):
            self.assertEqual(want,verify_isolated("rational_sign",original,p,z).status)
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"diverse.sqlite"
            s=Store(db,"F26")
            for _ in range(4):
                self.assertTrue(respond(s,s.start("u"))["accepted"])
            for ident,wrong in zip(["m4-f26-t-3","m4-f26-t-1","m4-f26-t-2"],["[-11,inf)","(-inf,-1] union [6,inf)","(-5,inf)"]):
                a=s.start("u");self.assertEqual(ident,a["id"])
                i=ALL_INDEX[ident];p=i["expected"][0]
                k=a["choices"].index(i["choices"][i["correct_reason"]])
                bad=s.submit("u",a["attempt_id"],wrong,k,p)
                self.assertFalse(bad["accepted"]);self.assertFalse(bad["eligible_evidence"])
                self.assertEqual("T",s.progress("u")["stage"])
                self.assertEqual("IN_PROGRESS",s.progress("u")["status"])
            s=Store(db,"F26");a=s.start("u");self.assertEqual("m4-f26-t-4",a["id"])
            self.assertEqual(a,s.start("u"))
            self.assertFalse({"expected","model","correct_reason","feedback"}&set(a))
            k=a["choices"].index(ALL_INDEX[a["id"]]["choices"][0])
            result=s.submit("u",a["attempt_id"],solution,k,proof)
            self.assertTrue(result["accepted"]);self.assertTrue(result["eligible_evidence"])
            self.assertEqual("MASTERED",s.progress("u")["mastery"])
            self.assertEqual("COMPLETE",s.progress("u")["status"])
            self.assertEqual("A",s.progress("other")["stage"])
            print("MM110_P153_DIVERSE_RECOVERY "+"F26",flush=True)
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
