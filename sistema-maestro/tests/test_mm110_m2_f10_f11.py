"""Fixed algebra cases and evidence boundaries for F10 and F11."""
import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_m2_f08 import Store,ALL_INDEX,assess
from mm110_polynomial_worker import verify_isolated
from test_mm110_m2_f09 import F08,FIXTURES as F09
FIXTURES={
"m2-f10-a":["7","x-3",["3"],"x-3",0],
"m2-f10-b":["4x-2","(x-2)^2*(x+4)",["2","-4"],"(x-2)^2*(x+4)",1],
"m2-f10-c1-1":["2x-9","(x-5)^2",["5"],"(x-5)^2",2],
"m2-f10-c1-2":["5x+4","(x+2)^2*(x-1)",["-2","1"],"(x+2)^2*(x-1)",0],
"m2-f10-c2-1":["-x+9","x-4",["4"],"x-4",1],
"m2-f10-c2-2":["x+15","(x-6)*(x+1)",["6","-1"],"(x-6)*(x+1)",2],
"m2-f10-t-1":["6x-6","(x+3)*(x-3)",["-3","3"],"(x+3)*(x-3)",0],
"m2-f10-t-2":["0","1",["8"],"x-8",1],
"m2-f10-e-1":["3x+17","(x+5)^2",["-5"],"(x+5)^2",2],
"m2-f10-e-2":["3x+28","(x-9)*(x+2)",["9","-2"],"(x-9)*(x+2)",0],
"m2-f10-e-3":["1","1",["-5"],"x+5",1],
"m2-f11-a":["1","2",["0"],None,0],
"m2-f11-b":["x+3","x-4",["0","4"],None,1],
"m2-f11-c1-1":["3x+1","3*(x+1)",["0","-1"],None,2],
"m2-f11-c1-2":["2x+5","3",["0"],None,0],
"m2-f11-c2-1":["2","x-6",["0","6"],None,1],
"m2-f11-c2-2":["5","3-x",["-2","3"],None,2],
"m2-f11-t-1":["x+7","x-2",["0","2"],None,0],
"m2-f11-t-2":["1","x-1",["3","1"],None,1],
"m2-f11-e-1":["3x+2","4",["0"],None,2],
"m2-f11-e-2":["x+8","x-9",["0","9"],None,0],
"m2-f11-e-3":["2","x-1",["4","1"],None,1]
}
def solve(store,learner,a):
    i=a["id"]
    if i in F08:
        ex,p,q,lcd,key=F08[i],None,None,None,0
    elif i in F09:
        p,q,ex=F09[i]
        lcd,key=None,0
    else:
        p,q,ex,lcd,key=FIXTURES[i]
    reason=a["choices"].index(ALL_INDEX[i]["choices"][key])
    return store.submit(learner,a["attempt_id"],ex,reason,p,q,lcd)

class F10F11Tests(unittest.TestCase):
    def test_transfer_does_not_announce_exclusion_count(self):
        ident="m2-f10-t-1"
        i=ALL_INDEX[ident]
        self.assertNotIn("ambos ceros"," ".join(i["choices"]).casefold())
        p,q,excluded,lcd,key=FIXTURES[ident]
        self.assertTrue(assess(ident,excluded,key,p,q,lcd)["accepted"])
        self.assertFalse(assess(ident,excluded[:1],key,p,q,lcd)["accepted"])
        self.assertFalse(assess(ident,excluded,(key+1)%3,p,q,lcd)["accepted"])

    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store=Store(Path(tmp.name)/"m2.sqlite")
    def test_all_variants(self):
        for ident,(p,q,ex,lcd,key) in FIXTURES.items():
            with self.subTest(ident=ident):
                self.assertTrue(assess(ident,ex,key,p,q,lcd)["accepted"])
                self.assertFalse(assess(ident,ex+["99"],key,p,q,lcd)["accepted"])
                self.assertFalse(assess(ident,ex,(key+1)%3,p,q,lcd)["accepted"])
                self.assertFalse(assess(ident,ex,key,"999",q,lcd)["accepted"])
                self.assertEqual(assess(ident,ex,key,p,q,lcd)["eligible_evidence"],ALL_INDEX[ident]["stage"] not in ("A","B","E"))
    def test_lcd_exact_minimality(self):
        for a,b,d,status,reason in [
            ("(x-2)^2","(x-2)*(x+4)","(x-2)^2*(x+4)","VERIFIED","EXACT_LCD"),
            ("(x-2)^2","(x-2)*(x+4)","(x-2)^3*(x+4)","REJECTED","NONMINIMAL_DENOMINATOR"),
            ("(x-2)^2","(x-2)*(x+4)","(x-2)*(x+4)","REJECTED","NOT_MONIC_COMMON_DENOMINATOR"),
            ("x-3","x-3","2x-6","REJECTED","NOT_MONIC_COMMON_DENOMINATOR"),
            ("x-3","x-3","0","REJECTED","INVALID_FORMAT_OR_DOMAIN"),
            ("x^99","x","x^99","INCONCLUSIVE","COMPUTATION_LIMIT")]:
            v=verify_isolated("lcd",a,b,d)
            self.assertEqual((v.status,v.reason),(status,reason))
        self.assertFalse(assess("m2-f10-b",["2","-4"],1,"4x-2","(x-2)^2*(x+4)","(x-2)^3*(x+4)")["accepted"])
    def test_malformed_lcd_keeps_the_transfer_open(self):
        for family, count in (("F08", 5), ("F09", 5), ("F10", 4)):
            for _ in range(count):
                attempt = self.store.start("u", family)
                self.assertTrue(solve(self.store, "u", attempt)["accepted"])
        attempt = self.store.start("u", "F10")
        self.assertEqual("m2-f10-t-1", attempt["id"])
        self.assertNotIn("expected_lcd", attempt)
        p, q, exclusions, lcd, key = FIXTURES[attempt["id"]]
        reason = attempt["choices"].index(ALL_INDEX[attempt["id"]]["choices"][key])
        before = self.store.progress("u", "F10")
        self.assertEqual({"status": "INVALID_INPUT"}, self.store.submit(
            "u", attempt["attempt_id"], exclusions, reason, "0", q, "@@@"
        ))
        reopened = Store(self.store.path)
        self.assertEqual(before, reopened.progress("u", "F10"))
        self.assertEqual(attempt, reopened.start("u", "F10"))
        for numerator, common_denominator in (("0", lcd), (p, "1")):
            with self.subTest(numerator=numerator, lcd=common_denominator):
                result = assess(attempt["id"], exclusions, key, numerator, q, common_denominator)
                self.assertEqual("ASSESSED", result["status"])
                self.assertFalse(result["accepted"])
        self.assertTrue(solve(reopened, "u", attempt)["eligible_evidence"])

    def test_prerequisites_exam_and_tutor(self):
        for f in ("F10","F11"):
            self.assertEqual(self.store.progress("u",f)["status"],"LOCKED")
            with self.assertRaises(ValueError):
                self.store.start("u",f)
        for family in ("F08","F09","F10","F11"):
            for _ in range(5):
                a=self.store.start("u",family)
                self.assertNotIn("expected_lcd",a)
                self.assertTrue(solve(self.store,"u",a)["accepted"])
            self.assertEqual(self.store.progress("u",family)["mastery"],"MASTERED")
        a=self.store.start("u","F11",True)
        self.assertEqual(solve(self.store,"u",a),{"status":"RECORDED"})
        with self.assertRaises(ValueError):
            self.store.start_tutor("u","F10","A")
        self.assertFalse(self.store.finish_exam("u",a["attempt_id"])["eligible_evidence"])
        self.assertEqual(self.store.progress("other","F11")["status"],"LOCKED")
