"""F09 independent exact fixtures and module boundary checks."""
import sys
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_m2_f08 import Store,ALL_INDEX,assess
from mm110_polynomial_worker import verify_isolated

FIXTURES={
"m2-f09-a":("2","1",["0"]),
"m2-f09-b":("x+7","1",["7"]),
"m2-f09-c1-1":("x-7","x+3",["-3","3"]),
"m2-f09-c1-2":("2x","x+1",["-4","-1"]),
"m2-f09-c2-1":("x+2","x+6",["5","-6"]),
"m2-f09-c2-2":("x-2","x+3",["-3","2","8"]),
"m2-f09-t-1":("x+4","x-6",["-1","-4","6"]),
"m2-f09-t-2":("x-2","x-4",["-9","4"]),
"m2-f09-e-1":("x-8","1",["-8"]),
"m2-f09-e-2":("x+5","x-1",["-7","-5","1"]),
"m2-f09-e-3":("x-2","x+1",["-2","-1"])}
F08={"m2-f08-a":["7"],"m2-f08-b":["5"],"m2-f08-c1-1":["-1/2","3"],"m2-f08-c2-1":["9"],"m2-f08-t-1":["4"]}
E08={"m2-f08-e-1":["-8","2/3"],"m2-f08-e-2":["-11"],"m2-f08-e-3":["0","5"]}

class F09Tests(unittest.TestCase):
    def test_quotient_transfer_requires_all_original_exclusions(self):
        ident="m2-f09-t-1"
        item=ALL_INDEX[ident]
        self.assertNotIn("x=6"," ".join(item["choices"]))
        p,q,excluded=FIXTURES[ident]
        key=item["correct_reason"]
        self.assertTrue(assess(ident,excluded,key,p,q)["accepted"])
        for i in range(len(excluded)):
            self.assertFalse(assess(ident,excluded[:i]+excluded[i+1:],key,p,q)["accepted"])
        self.assertFalse(assess(ident,excluded,(key+1)%3,p,q)["accepted"])

    def test_transfer_domain_exclusions_are_not_given_before_submission(self):
        item=ALL_INDEX["m2-f09-t-2"]
        self.assertEqual(0,item["correct_reason"])
        self.assertNotIn("−9"," ".join(item["choices"]))
        self.assertNotIn("-9"," ".join(item["choices"]))
        self.assertIn("−9",item["feedback"])
        self.assertTrue(assess(item["id"],["-9","4"],0,"x-2","x-4")["accepted"])
        self.assertFalse(assess(item["id"],["4"],0,"x-2","x-4")["accepted"])
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.path=Path(t.name)/"m2.sqlite"
        self.store=Store(self.path)
    def key(self,a):
        return a["choices"].index(ALL_INDEX[a["id"]]["choices"][0])
    def complete08(self):
        for _ in range(5):
            a=self.store.start("u")
            self.assertTrue(self.store.submit("u",a["attempt_id"],F08[a["id"]],self.key(a))["accepted"])
    def test_exact_reduced_contract(self):
        for item,(p,q,ex) in FIXTURES.items():
            with self.subTest(item=item):
                self.assertTrue(assess(item,ex,0,p,q)["accepted"])
                self.assertFalse(assess(item,ex+["99"],0,p,q)["accepted"])
                self.assertFalse(assess(item,ex,1,p,q)["accepted"])
                self.assertFalse(assess(item,ex,0,"999",q)["accepted"])
                self.assertEqual(assess(item,ex,0,p,q)["eligible_evidence"],ALL_INDEX[item]["stage"] not in ("A","B","E"))
        for args,status,reason in [
            (("(x^2-9)/(x-3)","x^2-9","x-3",["3"]),"REJECTED","COMMON_FACTOR"),
            (("1/(x-3)","2","2x-6",["3"]),"VERIFIED","EXACT_REDUCED_RATIONAL"),
            (("0/(x-2)","0","x-2",["2"]),"REJECTED","COMMON_FACTOR"),
            (("0/(x-2)","0","1",["2"]),"VERIFIED","EXACT_REDUCED_RATIONAL"),
            (("x/x","x","x",["0"]),"REJECTED","COMMON_FACTOR"),
            (("1/(x^2-2)","1","x^2-2",[]),"INCONCLUSIVE","COMPUTATION_LIMIT"),
            (("1/x","1","0",["0"]),"REJECTED","INVALID_FORMAT_OR_DOMAIN"),
            (("1/x","1/x","1",["0"]),"REJECTED","INVALID_FORMAT_OR_DOMAIN")]:
            with self.subTest(args=args):
                v=verify_isolated("reduced_rational",*args)
                self.assertEqual((v.status,v.reason),(status,reason))
    def test_prerequisite_and_independent_exam(self):
        self.assertEqual(self.store.progress("u","F09")["status"],"LOCKED")
        with self.assertRaises(ValueError):
            self.store.start("u","F09")
        self.complete08()
        self.assertEqual(self.store.progress("u","F09")["status"],"IN_PROGRESS")
        self.assertEqual(self.store.progress("other","F09")["status"],"LOCKED")
        for _ in range(3):
            a=self.store.start("u","F08",True)
            self.assertNotIn("expected",a)
            self.assertEqual(self.store.submit("u",a["attempt_id"],E08[a["id"]],self.key(a)),{"status":"RECORDED"})
            with self.assertRaises(ValueError):
                self.store.start("u","F09")
            self.assertTrue(Store(self.path).active("u")["recorded"])
            self.assertFalse(self.store.finish_exam("u",a["attempt_id"])["eligible_evidence"])
        self.assertEqual(self.store.exam_available("u","F08")["available"],0)
        with self.assertRaises(ValueError):
            self.store.start("u","F08",True)
        for _ in range(5):
            a=self.store.start("u","F09")
            self.assertNotIn("expected",a)
            p,q,ex=FIXTURES[a["id"]]
            self.assertTrue(self.store.submit("u",a["attempt_id"],ex,self.key(a),p,q)["accepted"])
        self.assertEqual(Store(self.path).progress("u","F09")["mastery"],"MASTERED")
        self.assertEqual(self.store.progress("u","F08")["mastery"],"MASTERED")

    def test_tutor_does_not_credit_route_or_reveal_reserved_items(self):
        locked=self.store.start_tutor("u","F09","A")
        p,q,ex=FIXTURES[locked["id"]]
        result=self.store.submit("u",locked["attempt_id"],ex,self.key(locked),p,q)
        self.assertTrue(result["accepted"])
        self.assertFalse(result["eligible_evidence"])
        self.assertEqual("LOCKED",result["progress"]["status"])
        self.assertEqual(0,result["progress"]["completed"])
        with self.assertRaises(ValueError):self.store.start("u","F09")
        a=self.store.start_tutor("u","F08","A")
        self.assertTrue(a["tutor"])
        self.assertEqual(a,self.store.start_tutor("u","F08","A"))
        with self.assertRaises(ValueError):
            self.store.start("u")
        with self.assertRaises(ValueError):
            self.store.start_tutor("u","F08","T")
        r=self.store.submit("u",a["attempt_id"],["7"],self.key(a))
        self.assertTrue(r["accepted"])
        self.assertTrue(r["tutor"])
        self.assertFalse(r["eligible_evidence"])
        self.assertEqual(r["progress"]["completed"],0)
        self.assertEqual(self.store.start("u")["id"],"m2-f08-a")
