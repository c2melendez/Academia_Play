"""Independent F08 cases and persistence/first-exposure contracts."""
import tempfile
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_m2_f08 import Store,INDEX,assess

CASES={"m2-f08-a":["7"],"m2-f08-b":["5"],"m2-f08-c1-1":["-1/2","3"],"m2-f08-c1-2":["2","5"],"m2-f08-c2-1":["9"],"m2-f08-c2-2":["-4"],"m2-f08-t-1":["4"],"m2-f08-t-2":["0","2"]}

class F08Tests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path=Path(temp.name)/"f08.sqlite"
        self.s=Store(self.path)
    def answer(self,a,good=True):
        key=a["choices"].index(INDEX[a["id"]]["choices"][0])
        return self.s.submit("learner",a["attempt_id"],CASES[a["id"]] if good else ["999"],key)
    def test_bank_exact_and_reasoning(self):
        self.assertEqual(set(INDEX),set(CASES))
        for item,answer in CASES.items():
            with self.subTest(item=item):
                if item in ("m2-f08-t-1","m2-f08-t-2"):
                    for choice in INDEX[item]["choices"]:
                        self.assertNotRegex(choice,r"[0-9]")
                self.assertTrue(assess(item,answer,0)["accepted"])
                self.assertFalse(assess(item,["999"],0)["accepted"])
                self.assertFalse(assess(item,answer,1)["accepted"])
                self.assertEqual(assess(item,answer,0)["eligible_evidence"],INDEX[item]["stage"] not in ("A","B"))
    def test_route_resume_fallback_mastery(self):
        a=self.s.start("learner")
        self.assertEqual(a,self.s.start("learner"))
        self.assertEqual(a,Store(self.path).active("learner"))
        self.assertNotIn("expected",a)
        self.assertNotIn("correct_reason",a)
        with self.assertRaises(KeyError):
            self.s.submit("other",a["attempt_id"],["7"],0)
        self.assertTrue(self.answer(a)["accepted"])
        self.assertTrue(self.answer(self.s.start("learner"))["accepted"])
        self.assertEqual(self.s.progress("learner")["mastery"],"UNASSESSED")
        c=self.s.start("learner")
        self.assertFalse(self.answer(c,False)["accepted"])
        with self.assertRaises(ValueError):
            self.answer(c)
        self.assertEqual(self.s.start("learner")["id"],"m2-f08-c1-2")
        self.assertTrue(self.answer(self.s.start("learner"))["accepted"])
        self.assertTrue(self.answer(self.s.start("learner"))["accepted"])
        self.assertEqual(self.s.progress("learner")["mastery"],"DEVELOPING")
        self.assertTrue(self.answer(self.s.start("learner"))["accepted"])
        self.assertEqual(Store(self.path).progress("learner")["mastery"],"MASTERED")
        self.assertEqual(self.s.progress("learner")["status"],"COMPLETE")
        with self.assertRaises(ValueError):
            self.s.start("learner")
    def test_exhaustion_is_not_mastery(self):
        for _ in range(2):
            self.answer(self.s.start("learner"))
        for _ in range(2):
            self.answer(self.s.start("learner"),False)
        third=self.s.start("learner")
        self.assertEqual(third["id"],"m2-f08-c1-recovery")
        self.assertFalse(self.s.submit("learner",third["attempt_id"],["999"],0)["accepted"])
        fourth=self.s.start("learner")
        self.assertEqual(fourth["id"],"m2-f08-c1-1-reserve")
        self.assertFalse(self.s.submit("learner",fourth["attempt_id"],["999"],0)["accepted"])
        self.assertEqual(self.s.progress("learner")["status"],"EXHAUSTED")
        self.assertEqual(self.s.progress("learner")["mastery"],"UNASSESSED")
        with self.assertRaises(ValueError):
            self.s.start("learner")
