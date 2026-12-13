"""F21 structured context model, exact fixtures and route."""
import sys,tempfile,unittest,json
from pathlib import Path
from collections import Counter
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_polynomial_worker import verify_isolated
from mm110_m3_f14 import Store,POOLS,ALL_INDEX,assess
FIXTURES={
"m3-f21-t-5":["33x=108+21x|unidades|entero>=0","9",1],
"m3-f21-t-4":["19+8x=46|unidades|entero>=0","vacio",0],
"m3-f21-a":["18+6x=60|unidades|entero>=0","7",0],
"m3-f21-b":["x*(x+3)=40|m|real>0","5",1],
"m3-f21-c1-1":["24+7x=87|unidades|entero>=0","9",2],
"m3-f21-c1-2":["35+9x=143|unidades|entero>=0","12",0],
"m3-f21-c1-3":["12x=28+8x|unidades|entero>=0","7",1],
"m3-f21-c1-4":["15x=81+6x|unidades|entero>=0","9",2],
"m3-f21-c2-1":["2*(x+x+4)=48|m|real>0","10",0],
"m3-f21-c2-2":["2*(2x+7)=62|m|real>0","12",1],
"m3-f21-c2-3":["x*(x+5)=84|m|real>0","7",2],
"m3-f21-c2-4":["x*(x+2)=63|m|real>0","7",0],
"m3-f21-t-3":["x*(x+8)=105|m|real>0","7",0],
"m3-f21-t-1":["30x+45x=150|h|real>=0","2",1],
"m3-f21-t-2":["16x+24x=100|h|real>=0","5/2",2],
"m3-f21-e-1":["21+11x=98|unidades|entero>=0","7",0],
"m3-f21-e-2":["x*(x+4)=96|m|real>0","8",1],
"m3-f21-e-3":["22x+38x=210|h|real>=0","7/2",2],
"m3-f21-c1-5":["10+4x=23|unidades|entero>=0","vacio",0],
"m3-f21-c1-6":["12+5x=29|unidades|entero>=0","vacio",1]
}
def respond(s,u,a):
    p,q,k=FIXTURES[a["id"]]
    return s.submit(u,a["attempt_id"],p,q,a["choices"].index(ALL_INDEX[a["id"]]["choices"][k]))
class ModelTests(unittest.TestCase):
    def test_variants(self):
        self.assertEqual(set(FIXTURES),{i["id"] for i in POOLS["F21"]})
        self.assertEqual(set(Counter(i["subskill"] for i in POOLS["F21"] if i["subskill"]).values()),{2,3})
        for ident,(p,q,k) in FIXTURES.items():
            with self.subTest(ident=ident):
                self.assertTrue(assess(ident,p,q,k)["accepted"])
                self.assertFalse(assess(ident,p,q,(k+1)%3)["accepted"])
                self.assertFalse(assess(ident,p,"999",k)["accepted"])
    def test_adversarial(self):
        for spec,p,q,status in [
            (["cost",15,8,135],"15+8x=135|unidades|entero>=0","15","VERIFIED"),
            (["cost",15,8,135],"135=8x+15|unidades|entero>=0","15","VERIFIED"),
            (["cost",15,8,135],"8x=120|unidades|entero>=0","15","REJECTED"),
            (["cost",15,8,135],"x=15|unidades|entero>=0","15","REJECTED"),
            (["cost",15,8,135],"x=15|m|entero>=0","15","REJECTED"),
            (["cost",15,8,135],"15+8x=135|unidades|real>=0","15","REJECTED"),
            (["cost",15,8,135],"15+8x=136|unidades|entero>=0","15","REJECTED"),
            (["area",3,1,40],"x*(x+3)=40|m|real>0","5;-8","REJECTED"),
            (["area",3,1,40],"x=5|m|real>0","5","REJECTED"),
            (["area",3,1,41],"x*(x+3)=41|m|real>0","5","INCONCLUSIVE"),
            (["cost",10,4,23],"10+4x=23|unidades|entero>=0","13/4","REJECTED")]:
            with self.subTest(spec=spec,p=p,q=q):
                self.assertEqual(verify_isolated("context_model",json.dumps(spec),p,q).status,status)
    def test_transfer_from_receipts_preserves_historical_attempt(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"s.sqlite"
            previous=tuple({**item,"retired_from_new_attempts":False} for item in POOLS["F21"]
                           if item["id"]!="m3-f21-t-5")
            with patch.dict(POOLS, {"F21": previous}):
                historic=Store(db,"F21")
                for _ in range(4):
                    self.assertTrue(respond(historic,"history",historic.start("history"))["accepted"])
                for prior in ("m3-f21-t-3","m3-f21-t-1"):
                    attempt=historic.start("history")
                    self.assertEqual(prior,attempt["id"])
                    step,_,key=FIXTURES[prior]
                    reason=attempt["choices"].index(ALL_INDEX[prior]["choices"][key])
                    self.assertFalse(historic.submit("history",attempt["attempt_id"],step,"999",reason)["accepted"])
                pending=historic.start("history")
                self.assertEqual("m3-f21-t-2",pending["id"])
            store=Store(db,"F21")
            self.assertEqual(pending,store.start("history"))
            self.assertTrue(respond(store,"history",pending)["eligible_evidence"])

            for _ in range(4):
                self.assertTrue(respond(store,"fresh",store.start("fresh"))["accepted"])
            for prior in ("m3-f21-t-3","m3-f21-t-1"):
                attempt=store.start("fresh")
                self.assertEqual(prior,attempt["id"])
                step,_,key=FIXTURES[prior]
                reason=attempt["choices"].index(ALL_INDEX[prior]["choices"][key])
                self.assertFalse(store.submit("fresh",attempt["attempt_id"],step,"999",reason)["accepted"])
            new=store.start("fresh")
            self.assertEqual("m3-f21-t-5",new["id"])
            self.assertTrue({"expected","spec","feedback","correct_reason"}.isdisjoint(new))
            self.assertEqual(new,Store(db,"F21").start("fresh"))
            self.assertTrue(respond(store,"fresh",new)["eligible_evidence"])
            self.assertEqual("MASTERED",store.progress("fresh")["mastery"])

    def test_receipts_require_fixed_and_unit_cost_not_just_the_solution(self):
        ident="m3-f21-t-5"
        step,solution,reason=FIXTURES[ident]
        self.assertTrue(assess(ident,step,solution,reason)["accepted"])
        self.assertIn("las piezas añadidas", ALL_INDEX[ident]["choices"][reason])
        for distractor in (0,2):
            self.assertFalse(assess(ident,step,solution,distractor)["eligible_evidence"])
        for wrong in ("33x=21x|unidades|entero>=0",
                      "33x=108+21x|unidades|real>=0","x=9|unidades|entero>=0"):
            with self.subTest(proof=wrong):
                result=assess(ident,wrong,solution,reason)
                self.assertEqual("ASSESSED",result["status"])
                self.assertFalse(result["accepted"])
        self.assertFalse(assess(ident,step,"5/2",reason)["accepted"])

    def test_route(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=Store(Path(tmp)/"s.sqlite","F21")
            for _ in range(5):self.assertTrue(respond(s,"u",s.start("u"))["accepted"])
            self.assertEqual(s.progress("u")["mastery"],"MASTERED")
            while s.progress("u")["coverage"]["available"]:
                r=respond(s,"u",s.start("u","coverage"))
                self.assertTrue(r["coverage_evidence"]);self.assertFalse(r["eligible_evidence"])
            self.assertEqual(s.progress("u")["coverage"]["missing"],[])
            a=s.start("u","exam");self.assertEqual(respond(s,"u",a),{"status":"RECORDED"})
            self.assertTrue(s.finish_exam("u",a["attempt_id"])["accepted"])
