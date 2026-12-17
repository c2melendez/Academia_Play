"""F01 persistence tests using only temporary databases and synthetic learners."""
import sys
import unittest
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from mm110_f01_store import Store

class F01StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"test.sqlite3"
        self.store=Store(self.path)
        self.user="synthetic-learner"

    def start(self,item="f01-route-expand",mode="learning_path"):
        return self.store.start(self.user,item,mode)["attempt_id"]

    def test_diagnostic_coverage_first_exposure_and_isolation(self):
        initial=self.store.diagnostic_coverage(self.user)
        self.assertEqual(8,len(initial["required"]))
        self.assertEqual([],initial["observed"])
        key=self.start("f01-a-sign-positive")
        self.assertTrue(self.store.submit(self.user,key,"15",0)["accepted"])
        key=self.start("f01-a-fraction-negative")
        self.store.request_hint(self.user,key,0)
        self.assertTrue(self.store.submit(self.user,key,"-3/2",1)["accepted"])
        key=self.start("f01-a-fraction-negative")
        self.assertTrue(self.store.submit(self.user,key,"-3/2",1)["accepted"])
        key=self.start("f01-b-group")
        self.assertFalse(self.store.submit(self.user,key,"13",1)["accepted"])
        key=self.start("f01-b-group")
        self.assertTrue(self.store.submit(self.user,key,"28",1)["accepted"])
        key=self.start("f01-exam-rational","exam_preparation")
        self.assertEqual({"status":"RECORDED"},self.store.submit(self.user,key,"-6x+9",0))
        report=Store(self.path).diagnostic_coverage(self.user)
        self.assertEqual(["foundation-sign"],report["observed"])
        self.assertEqual([],report["exhausted"])
        self.assertEqual([],Store(self.path).snapshot(self.user)["mastery_evidence"])
        self.assertEqual([],Store(self.path).diagnostic_coverage("another")["observed"])

    def test_guided_foundation_recovery_fresh_and_no_mastery(self):
        start=lambda item: self.store.start_guided(self.user,item)["attempt_id"]
        key=start("f01-a-sign-positive")
        self.assertFalse(self.store.submit(self.user,key,"-15",0)["accepted"])
        p=Store(self.path).guided_progress(self.user)
        self.assertIn("f01-a-sign-recovery",p["pending"])
        self.assertIn("foundation-sign",p["foundation_recovery"])
        self.assertNotIn("f01-a-sign-positive",p["pending"])
        key=start("f01-a-sign-recovery")
        self.assertTrue(self.store.submit(self.user,key,"24",0)["accepted"])
        key=start("f01-a-fraction-negative")
        self.store.request_hint(self.user,key,0)
        self.assertTrue(self.store.submit(self.user,key,"-3/2",1)["accepted"])
        key=start("f01-a-fraction-recovery")
        self.assertTrue(self.store.submit(self.user,key,"-3/4",0)["accepted"])
        self.assertEqual("B",self.store.guided_progress(self.user)["stage"])
        key=start("f01-b-group")
        self.assertFalse(self.store.submit(self.user,key,"13",1)["accepted"])
        key=start("f01-b-group-recovery")
        self.assertTrue(self.store.submit(self.user,key,"42",0)["accepted"])
        key=start("f01-b-predict")
        self.assertFalse(self.store.submit(self.user,key,"4x+3",2)["accepted"])
        key=start("f01-b-predict-recovery")
        self.assertTrue(self.store.submit(self.user,key,"6x+15",0)["accepted"])
        p=Store(self.path).guided_progress(self.user)
        self.assertEqual("C",p["stage"])
        self.assertEqual(4,len(p["completed"]))
        self.assertEqual(4,len(self.store.diagnostic_coverage(self.user)["observed"]))
        self.assertEqual([],self.store.snapshot(self.user)["mastery_evidence"])
        self.assertEqual([],self.store.snapshot(self.user)["access_grants"])

    def test_foundation_exhaustion_preserves_formative_route_but_not_diagnosis(self):
        for item in ("f01-a-sign-positive","f01-a-sign-recovery"):
            key=self.store.start_guided(self.user,item)["attempt_id"]
            self.assertFalse(self.store.submit(self.user,key,"-1",0)["accepted"])
        p=self.store.guided_progress(self.user)
        self.assertIn("foundation-sign",p["foundation_exhausted"])
        self.assertIn("foundation-sign",self.store.diagnostic_coverage(self.user)["exhausted"])
        key=self.store.start_guided(self.user,"f01-a-sign-positive")["attempt_id"]
        self.assertTrue(self.store.submit(self.user,key,"15",0)["accepted"])
        self.assertNotIn("foundation-sign",self.store.diagnostic_coverage(self.user)["observed"])
        self.assertIn("f01-a-sign-positive",self.store.guided_progress(self.user)["completed"])

    def test_restart_retains_attempt(self):
        key=self.start()
        reopened=Store(self.path)
        self.assertTrue(reopened.submit(self.user,key,"14x-21",1)["accepted"])
        self.assertEqual(1,len(Store(self.path).snapshot(self.user)["mastery_evidence"]))

    def test_hint_survives_restart(self):
        key=self.start()
        self.store.request_hint(self.user,key,0)
        result=Store(self.path).submit(self.user,key,"14x-21",1)
        self.assertTrue(result["assisted"])
        self.assertEqual([],self.store.snapshot(self.user)["mastery_evidence"])

    def test_replay_after_restart(self):
        key=self.start()
        result=self.store.submit(self.user,key,"14x-21",1)
        self.assertEqual(result,Store(self.path).submit(self.user,key,"14x-21",1))
        self.assertEqual(1,len(self.store.snapshot(self.user)["mastery_evidence"]))
        with self.assertRaises(ValueError):
            self.store.submit(self.user,key,"14x+21",1)

    def test_distinct_learner_isolation(self):
        key=self.start()
        with self.assertRaises(KeyError):
            self.store.submit("another-synthetic",key,"14x-21",1)
        self.assertEqual([],self.store.snapshot("another-synthetic")["mastery_evidence"])

    def test_concurrent_independent_connections(self):
        key=self.start()
        def submit(_):
            return Store(self.path).submit(self.user,key,"14x-21",1)
        with ThreadPoolExecutor(max_workers=8) as pool:
            results=list(pool.map(submit,range(20)))
        self.assertTrue(all(r==results[0] for r in results))
        self.assertEqual(1,len(self.store.snapshot(self.user)["mastery_evidence"]))

    def test_mastery_and_grant_survive_restart(self):
        for item,answer,reason in [
            ("f01-route-expand","14x-21",1),
            ("f01-route-repair","5x-20",0),
            ("f01-route-transfer","8x+48",1),
        ]:
            self.store.submit(self.user,self.start(item),answer,reason)
        state=Store(self.path).snapshot(self.user)
        self.assertEqual("MASTERED",state["mastery_estimate"])
        self.assertEqual(0,len(state["access_grants"]))
        self.assertEqual("A",Store(self.path).guided_progress(self.user)["stage"])

    def test_guided_grant_survives_restart(self):
        for item,answer,reason in [("f01-a-sign-positive","15",0),("f01-a-fraction-negative","-3/2",1),("f01-b-group","28",1),("f01-b-predict","4x+12",2),("f01-route-expand","14x-21",1),("f01-route-repair","5x-20",0),("f01-tutor-inverse","6(3x-2)",0),("f01-route-transfer","8x+48",1)]:
            store=Store(self.path)
            key=store.start_guided(self.user,item)["attempt_id"]
            self.assertTrue(store.submit(self.user,key,answer,reason)["accepted"])
        state=Store(self.path).snapshot(self.user)
        self.assertEqual("MASTERED",state["mastery_estimate"])
        self.assertEqual(1,len(state["access_grants"]))
        self.assertEqual("COMPLETE",Store(self.path).guided_progress(self.user)["stage"])

    def test_transaction_rolls_back(self):
        key=self.start()
        original=self.store.snapshot(self.user)
        with patch("mm110_f01_store.json.dumps",side_effect=RuntimeError("injected write failure")):
            with self.assertRaises(RuntimeError):
                self.store.submit(self.user,key,"14x-21",1)
        self.assertEqual(original,Store(self.path).snapshot(self.user))
        self.assertTrue(self.store.submit(self.user,key,"14x-21",1)["accepted"])

    def test_exam_isolation_after_restart(self):
        key=self.start("f01-exam-rational","exam_preparation")
        self.assertEqual({"status":"RECORDED"},Store(self.path).submit(self.user,key,"-6x+9",0))
        self.assertEqual([],self.store.snapshot(self.user)["mastery_evidence"])

    def test_two_learners_parallel_isolated_hints_and_unlocks(self):
        def run(learner,use_hint):
            store=Store(self.path)
            key=store.start_guided(learner,"f01-a-sign-positive")["attempt_id"]
            if use_hint:
                self.assertTrue(store.request_hint(learner,key,0)["assisted"])
            result=store.submit(learner,key,"15",0)
            return key,result,store.snapshot(learner),store.guided_progress(learner)
        with ThreadPoolExecutor(max_workers=2) as pool:
            fa=pool.submit(run,"parallel-a",True)
            fb=pool.submit(run,"parallel-b",False)
            ka,ra,sa,ga=fa.result()
            kb,rb,sb,gb=fb.result()
        self.assertNotEqual(ka,kb)
        self.assertEqual((ra["accepted"],ra["assisted"],ra["eligible_evidence"]),(True,True,False))
        self.assertEqual((rb["accepted"],rb["assisted"]),(True,False))
        self.assertEqual(sa["user_id"],"parallel-a")
        self.assertEqual(sb["user_id"],"parallel-b")
        self.assertIn("f01-a-sign-positive",gb["completed"])
        self.assertNotIn("f01-a-sign-positive",ga["completed"])
        self.assertEqual([],Store(self.path).snapshot("parallel-c")["mastery_evidence"])
        self.assertEqual(ga["stage"],gb["stage"])
        with self.assertRaises((KeyError,ValueError)):
            self.store.submit("parallel-b",ka,"15",0)
