"""Fixed exact radical cases and integration checks."""
import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_m2_f08 import Store,ALL_INDEX,assess
from mm110_polynomial_worker import verify_isolated
from test_mm110_m2_f10_f11 import solve as solve_previous
FIXTURES={
"m2-f12-a":["9","1",0],
"m2-f12-b":["abs(x-8)","1",1],
"m2-f12-c1-1":["16","1",2],
"m2-f12-c1-2":["2*sqrt(2)","1",0],
"m2-f12-c1-3":["4/9","1",1],
"m2-f12-c2-1":["x>=4","1",2],
"m2-f12-c2-2":["abs(2*x+6)","1",0],
"m2-f12-c2-3":["x<=5","1",1],
"m2-f12-t-1":["-3*cbrt(2)","1",2],
"m2-f12-t-2":["no real","1",0],
"m2-f12-e-1":["10*sqrt(2)","1",1],
"m2-f12-e-2":["abs(x+11)","1",2],
"m2-f12-e-3":["-1/5","1",0],
"m2-f13-a":["3*sqrt(5)","5",0],
"m2-f13-b":["sqrt(7)-1","3",1],
"m2-f13-c1-1":["5*sqrt(3)","3",2],
"m2-f13-c1-2":["2*sqrt(2)","3",0],
"m2-f13-c2-1":["sqrt(6)+2","2",1],
"m2-f13-c2-2":["sqrt(11)-sqrt(2)","3",2],
"m2-f13-t-1":["sqrt(10)+2","1",0],
"m2-f13-t-2":["3-sqrt(5)","2",1],
"m2-f13-e-1":["sqrt(14)","2",2],
"m2-f13-e-2":["sqrt(13)+3","1",0],
"m2-f13-e-3":["sqrt(15)-sqrt(5)","2",1]
}
def solve(store,learner,a):
    if a["id"] not in FIXTURES:return solve_previous(store,learner,a)
    p,q,key=FIXTURES[a["id"]]
    reason=a["choices"].index(ALL_INDEX[a["id"]]["choices"][key])
    return store.submit(learner,a["attempt_id"],[],reason,p,q)

class F12F13Tests(unittest.TestCase):
    def test_radical_transfer_requires_the_learner_to_classify_the_base(self):
        ident="m2-f12-t-2"
        item=ALL_INDEX[ident]
        preview=" ".join(item["choices"]).casefold()
        self.assertNotIn("exponente es par",preview)
        self.assertNotIn("−8",preview)
        p,q,key=FIXTURES[ident]
        self.assertTrue(assess(ident,[],key,p,q)["accepted"])
        self.assertFalse(assess(ident,[],key,"8",q)["accepted"])
        self.assertFalse(assess(ident,[],(key+1)%3,p,q)["accepted"])

    def test_f13_transfer_conjugate_must_be_constructed_by_student(self):
        item=ALL_INDEX["m2-f13-t-2"]
        self.assertEqual(["3-sqrt(5)","2",[]],item["expected"])
        self.assertEqual(1,item["correct_reason"])
        for phrase in ("3−sqrt(5)","3-sqrt(5)","9−5"):
            self.assertNotIn(phrase," ".join(item["choices"]))
        self.assertTrue(assess("m2-f13-t-2",[],1,"3-sqrt(5)","2")["accepted"])
        self.assertFalse(assess("m2-f13-t-2",[],0,"3-sqrt(5)","2")["accepted"])
    def test_all_variants(self):
        for ident,(p,q,key) in FIXTURES.items():
            with self.subTest(ident=ident):
                self.assertTrue(assess(ident,[],key,p,q)["accepted"])
                self.assertFalse(assess(ident,[],(key+1)%3,p,q)["accepted"])
                self.assertFalse(assess(ident,[],key,"999",q).get("accepted",False))
                self.assertEqual(assess(ident,[],key,p,q)["eligible_evidence"],ALL_INDEX[ident]["stage"] not in ("A","B","E"))
    def test_oracle_adversarial(self):
        cases=[
          ("radical_value",("sqrt(50)","5*sqrt(2)"),"VERIFIED"),
          ("radical_value",("sqrt(50)","sqrt(50)"),"REJECTED"),
          ("radical_value",("sqrt(2)+sqrt(8)","3*sqrt(2)"),"VERIFIED"),
          ("radical_value",("sqrt(2)+sqrt(8)","sqrt(2)+2*sqrt(2)"),"REJECTED"),
          ("radical_value",("(-8)^(2/3)","4"),"VERIFIED"),
          ("radical_value",("(-8)^(-1/3)","-1/2"),"VERIFIED"),
          ("radical_value",("(-16)^(1/2)","no real"),"VERIFIED"),
          ("radical_value",("(-16)^(1/2)","4"),"REJECTED"),
          ("radical_value",("0^(-1/2)","no real"),"REJECTED"),
          ("radical_value",("0^0","1"),"REJECTED"),
          ("radical_value",("sqrt(1000001)","1"),"INCONCLUSIVE"),
          ("radical_value",("2^(1/5)","1"),"INCONCLUSIVE"),
          ("radical_value",("(-16)^(3/4)","no real"),"VERIFIED"),
          ("radical_value",("16^(1/4)","2"),"INCONCLUSIVE"),
          ("radical_value",("(-16)^(2/4)","no real"),"VERIFIED"),
          ("radical_value",("(-8)^(2/6)","-2"),"VERIFIED"),
          ("radical_value",("__import__('os')","1"),"REJECTED"),
          ("radical_abs",("x-8","abs(8-x)"),"VERIFIED"),
          ("radical_abs",("x-8","x-8"),"REJECTED"),
          ("radical_domain",("10-2*x","x<=5"),"VERIFIED"),
          ("radical_domain",("10-2*x","x>=5"),"REJECTED"),
          ("radical_domain",("3*x-12","x>4"),"REJECTED"),
          ("rationalized",("1","sqrt(5)+2","sqrt(5)-2","1"),"VERIFIED"),
          ("rationalized",("1","sqrt(5)+2","1","sqrt(5)+2"),"REJECTED"),
          ("rationalized",("1","sqrt(5)+2","sqrt(5)+2","1"),"REJECTED"),
          ("rationalized",("1","sqrt(4)-2","1","1"),"REJECTED"),
          ("rationalized",("1","sqrt(3)","sqrt(3)","0"),"REJECTED"),
          ("rationalized",("1","sqrt(3)","sqrt(3)","x-x+3"),"REJECTED"),
        ]
        for op,args,status in cases:
            with self.subTest(op=op,args=args):
                self.assertEqual(verify_isolated(op,*args).status,status)
    def test_rationalization_does_not_grade_unreadable_fraction_fields(self):
        ident="m2-f13-t-1"
        for p,q in (("@@@","sqrt(10)-2"),("6","sqrt("),("6","sqrt(4)-2")):
            with self.subTest(numerator=p,denominator=q):
                self.assertEqual({"status":"INVALID_INPUT"},assess(ident,[],0,p,q))
        misconception=assess(ident,[],0,"6","sqrt(10)-2")
        self.assertEqual("ASSESSED",misconception["status"])
        self.assertFalse(misconception["accepted"])
        self.assertIn("debe ser racional",misconception["feedback"])
        self.assertTrue(assess(ident,[],0,"sqrt(10)+2","1")["eligible_evidence"])

    def test_rationalization_format_retry_survives_sqlite(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"m2.sqlite"
            store=Store(db)
            for family in ("F08","F09","F10","F11","F12","F13"):
                for _ in range(4 if family=="F13" else 5):
                    self.assertTrue(solve(store,"u",store.start("u",family))["accepted"])
            item=store.start("u","F13")
            self.assertEqual("m2-f13-t-1",item["id"])
            prior=store.progress("u","F13")
            reason=item["choices"].index(ALL_INDEX[item["id"]]["choices"][0])
            self.assertEqual({"status":"INVALID_INPUT"},store.submit(
                "u",item["attempt_id"],[],reason,"@@@","sqrt(10)-2"
            ))
            reopened=Store(db)
            self.assertEqual(prior,reopened.progress("u","F13"))
            self.assertEqual(item,reopened.start("u","F13"))
            self.assertTrue(solve(reopened,"u",item)["eligible_evidence"])

    def test_route_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=Store(Path(tmp)/"m2.sqlite")
            self.assertEqual(store.progress("u","F13")["status"],"LOCKED")
            for f in ("F08","F09","F10","F11","F12","F13"):
                for _ in range(5):
                    a=store.start("u",f)
                    self.assertNotIn("expected",a)
                    self.assertNotIn("oracle_args",a)
                    self.assertTrue(solve(store,"u",a)["accepted"])
                self.assertEqual(store.progress("u",f)["mastery"],"MASTERED")
            a=store.start("u","F13",True)
            self.assertEqual(solve(store,"u",a),{"status":"RECORDED"})
            self.assertFalse(store.finish_exam("u",a["attempt_id"])["eligible_evidence"])
            self.assertEqual(Store(Path(tmp)/"m2.sqlite").progress("u","F13")["mastery"],"MASTERED")
