"""Independent transfer fixtures and real SQLite persistence checks."""
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_f01_activities import assess, public_item
from mm110_f01_store import Store

PRE = [
    ("f01-a-sign-positive","15",0),
    ("f01-a-fraction-negative","-3/2",1),
    ("f01-b-group","28",1),
    ("f01-b-predict","4x+12",2),
    ("f01-route-expand","14x-21",1),
    ("f01-route-repair","5x-20",0),
    ("f01-tutor-inverse","6(3x-2)",0),
]
TRANSFER = [
    ("f01-route-transfer","8x+48",1,"8x+6"),
    ("f01-transfer-perimeter","2x+16",0,"2x+10"),
    ("f01-transfer-discount","3/4x+9",1,"3/4x+12"),
    ("f01-transfer-balance","-3x-12",2,"-3x+12"),
]

RESERVE = [
    ("f01-transfer-reserve-fuel","2x+1",0,"2x+2"),
    ("f01-transfer-reserve-temperature","-4x-8",1,"-4x+8"),
    ("f01-transfer-reserve-scale","2x+3",2,"2x+15"),
    ("f01-transfer-reserve-sharing","2x-3",0,"2x-9"),
    ("f01-transfer-reserve-bundles","6(9x-11)",0,"6(9x-66)"),
    ("f01-transfer-reserve-net","14x+38",1,"14x+92"),
]

class TransferTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"test.sqlite"
        self.s=Store(self.path)
        self.user="synthetic-transfer"
    def prep(self):
        for item,answer,reason in PRE:
            key=self.s.start_guided(self.user,item)["attempt_id"]
            self.assertTrue(self.s.submit(self.user,key,answer,reason)["accepted"])
        self.assertEqual("T",self.s.guided_progress(self.user)["stage"])
    def test_independent_math_and_reason(self):
        for item,answer,reason,wrong in TRANSFER+RESERVE:
            with self.subTest(item=item):
                self.assertTrue(assess(item,answer,reason)["accepted"])
                self.assertFalse(assess(item,wrong,reason)["accepted"])
                self.assertFalse(assess(item,answer,(reason+1)%3)["accepted"])
    def test_contextual_reasoning_does_not_supply_the_setup(self):
        for item, premature in (
            ("f01-route-transfer", "8(x+6)"),
            ("f01-transfer-perimeter", "se multiplica por 2"),
            ("f01-transfer-discount", "Tres cuartas partes"),
            ("f01-transfer-balance", "por -3"),
            ("f01-transfer-reserve-net", "factor −3"),
        ):
            with self.subTest(item=item):
                public=public_item(item)
                self.assertNotIn(premature, " ".join([public["reasoning_prompt"], *public["choices"]]))
    def test_sign_recovery_does_not_supply_numeric_answer(self):
        item = "f01-a-sign-recovery"
        public = public_item(item)
        preview = " ".join([public["reasoning_prompt"], *public["choices"]])
        self.assertNotIn("24", preview)
        self.assertNotIn("¿Por qué el producto es positivo?", preview)
        self.assertTrue(assess(item, "24", 0)["accepted"])
        self.assertFalse(assess(item, "-24", 0)["accepted"])
        self.assertFalse(assess(item, "24", 1)["accepted"])
        self.assertFalse(assess(item, "24", 0)["eligible_evidence"])

    def test_exposure_in_free_practice_replaces_item(self):
        item,answer,reason,wrong=TRANSFER[0]
        key=self.s.start(self.user,item,"learning_path")["attempt_id"]
        self.s.request_hint(self.user,key,0)
        self.prep()
        self.assertEqual([TRANSFER[1][0]],self.s.guided_progress(self.user)["pending"])
        with self.assertRaises(ValueError):self.s.start_guided(self.user,item)
    def test_failed_transfer_replaced_and_persisted(self):
        self.prep()
        item,answer,reason,wrong=TRANSFER[0]
        key=self.s.start_guided(self.user,item)["attempt_id"]
        self.assertFalse(self.s.submit(self.user,key,wrong,reason)["accepted"])
        self.s=Store(self.path)
        item,answer,reason,wrong=TRANSFER[1]
        self.assertEqual([item],self.s.guided_progress(self.user)["pending"])
        key=self.s.start_guided(self.user,item)["attempt_id"]
        self.assertTrue(self.s.submit(self.user,key,answer,reason)["eligible_evidence"])
        self.assertEqual("COMPLETE",self.s.guided_progress(self.user)["stage"])
    def test_invalid_format_preserves_foundation_and_first_transfer(self):
        item,answer,reason=PRE[0]
        key=self.s.start_guided(self.user,item)["attempt_id"]
        before=self.s.guided_progress(self.user)
        diagnostic=self.s.diagnostic_coverage(self.user)
        invalid=self.s.submit(self.user,key,"1/0",reason)
        self.assertEqual("INVALID_INPUT",invalid["status"])
        self.assertIsNone(invalid["diagnostic_hypothesis"])
        self.s=Store(self.path)
        self.assertEqual(before,self.s.guided_progress(self.user))
        self.assertEqual(diagnostic,self.s.diagnostic_coverage(self.user))
        self.assertTrue(self.s.submit(self.user,key,answer,reason)["accepted"])
        for item,answer,reason in PRE[1:]:
            key=self.s.start_guided(self.user,item)["attempt_id"]
            self.assertTrue(self.s.submit(self.user,key,answer,reason)["accepted"])
        item,answer,reason,_=TRANSFER[0]
        before=self.s.guided_progress(self.user)
        key=self.s.start_guided(self.user,item)["attempt_id"]
        invalid=self.s.submit(self.user,key,"8x+48/0",reason)
        self.assertEqual("INVALID_INPUT",invalid["status"])
        self.assertFalse(invalid["eligible_evidence"])
        self.s=Store(self.path)
        self.assertEqual(before,self.s.guided_progress(self.user))
        accepted=self.s.submit(self.user,key,answer,reason)
        self.assertFalse(accepted["previously_exposed"])
        self.assertTrue(accepted["eligible_evidence"])
        self.assertEqual("COMPLETE",self.s.guided_progress(self.user)["stage"])
    def test_guided_transfer_withdraws_hints_through_retry_and_reserve(self):
        self.prep()
        for item,answer,reason,wrong in TRANSFER+RESERVE:
            before=self.s.guided_progress(self.user)
            self.assertEqual([item],before["pending"])
            attempt=self.s.start_guided(self.user,item)
            self.assertTrue(attempt["hints_withdrawn"])
            key=attempt["attempt_id"]
            with self.assertRaises(ValueError):
                self.s.request_hint(self.user,key,0)
            invalid=self.s.submit(self.user,key,"1/0",reason)
            self.assertEqual("INVALID_INPUT",invalid["status"])
            self.assertNotIn("reasoning_correct",invalid)
            self.s=Store(self.path)
            with self.assertRaises(ValueError):
                self.s.request_hint(self.user,key,1)
            self.assertEqual(before,self.s.guided_progress(self.user))
            final=item==RESERVE[-1][0]
            result=self.s.submit(self.user,key,answer if final else wrong,reason)
            self.assertFalse(result["assisted"])
            self.assertFalse(result["previously_exposed"])
            self.assertEqual(final,result["eligible_evidence"])
        self.assertEqual("COMPLETE",self.s.guided_progress(self.user)["stage"])

    def test_parallel_attempts_do_not_reuse_exposure(self):
        self.prep()
        item,answer,reason,wrong=TRANSFER[0]
        a=self.s.start(self.user,item,"learning_path")["attempt_id"]
        b=self.s.start_guided(self.user,item)["attempt_id"]
        self.s.request_hint(self.user,a,0)
        result=self.s.submit(self.user,b,answer,reason)
        self.assertTrue(result["previously_exposed"])
        self.assertFalse(result["eligible_evidence"])
        self.assertEqual([TRANSFER[1][0]],self.s.guided_progress(self.user)["pending"])
    def test_reserve_recovery_and_persistence(self):
        self.prep()
        self.assertEqual("STANDARD",self.s.guided_progress(self.user)["transfer_status"])
        for item,answer,reason,wrong in TRANSFER:
            key=self.s.start_guided(self.user,item)["attempt_id"]
            self.s.submit(self.user,key,wrong,reason)
        self.s=Store(self.path)
        state=self.s.guided_progress(self.user)
        self.assertEqual("RESERVE",state["transfer_status"])
        self.assertEqual([RESERVE[0][0]],state["pending"])
        item,answer,reason,wrong=RESERVE[0]
        key=self.s.start_guided(self.user,item)["attempt_id"]
        self.assertTrue(self.s.submit(self.user,key,answer,reason)["eligible_evidence"])
        self.assertEqual("COMPLETE",self.s.guided_progress(self.user)["stage"])

    def test_p156_inverse_transfer_form_and_recovery(self):
        self.assertFalse(assess("f01-transfer-reserve-bundles","54x-66",0)["accepted"])
        self.assertTrue(assess("f01-transfer-reserve-bundles","6(9x-11)",0)["eligible_evidence"])
        self.assertFalse(assess("f01-transfer-reserve-bundles","6(9x-11)",0,True)["eligible_evidence"])
        self.prep()
        for item,answer,reason,wrong in TRANSFER+RESERVE[:-2]:
            key=self.s.start_guided(self.user,item)["attempt_id"]
            self.assertFalse(self.s.submit(self.user,key,wrong,reason)["eligible_evidence"])
        self.s=Store(self.path)
        for item,answer,reason,wrong in RESERVE[-2:-1]:
            self.assertEqual([item],self.s.guided_progress(self.user)["pending"])
            key=self.s.start_guided(self.user,item)["attempt_id"]
            self.assertFalse(self.s.submit(self.user,key,wrong,reason)["eligible_evidence"])
        self.s=Store(self.path)
        item,answer,reason,wrong=RESERVE[-1]
        self.assertEqual([item],self.s.guided_progress(self.user)["pending"])
        key=self.s.start_guided(self.user,item)["attempt_id"]
        self.assertTrue(self.s.submit(self.user,key,answer,reason)["eligible_evidence"])
        self.assertEqual("COMPLETE",self.s.guided_progress(self.user)["stage"])
        self.assertEqual("MASTERED",self.s.snapshot(self.user)["mastery_estimate"])
        self.assertEqual(1,len(self.s.snapshot(self.user)["access_grants"]))
        print("MM110_P156_F01_DIVERSE_RECOVERY",flush=True)
    def test_exhaustion_does_not_complete(self):
        self.prep()
        for item,answer,reason,wrong in TRANSFER+RESERVE:
            key=self.s.start_guided(self.user,item)["attempt_id"]
            self.s.submit(self.user,key,wrong,reason)
        state=self.s.guided_progress(self.user)
        self.assertEqual("T",state["stage"])
        self.assertEqual([],state["pending"])
        self.assertEqual("EXHAUSTED",state["transfer_status"])
        for item,_,_,_ in TRANSFER+RESERVE:
            with self.assertRaises(ValueError):self.s.start_guided(self.user,item)
        self.assertNotEqual("MASTERED",self.s.snapshot(self.user)["mastery_estimate"])
