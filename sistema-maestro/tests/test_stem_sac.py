"""SAC diagnostics, never product acceptance; synthetic cases only."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"stem"))
from pace import sac_action

def case(**kw):
    return dict(source_kind="REVIEWED_CAUSAL_PROJECTION",scope="member/criterion",
                material_insufficiency=True,independent_work=True,authorized=True,
                cause_state="NEW",reviewed_cause_evidence=True,
                active_equivalent_intervention=False,outcome="NOT_EXECUTED",
                alternatives_exhausted=False,**kw)

class SacTest(unittest.TestCase):
    def action(self,**kw):
        x=case()
        x.update(kw)
        r=sac_action(x)
        self.assertEqual(r["authority"],"DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH")
        self.assertTrue(r["continue_independent"])
        return r["action"]
    def test_no_diagnosis_without_evidence(self):
        self.assertEqual(self.action(reviewed_cause_evidence=False),"INVESTIGATE")
        self.assertEqual(self.action(cause_state="UNKNOWN"),"INVESTIGATE")
    def test_recover_not_duplicate(self):
        self.assertEqual(self.action(active_equivalent_intervention=True),"RECOVER_EXISTING")
        self.assertEqual(self.action(cause_state="CORREGIDA_CANDIDATA"),"VERIFY_CANDIDATE")
        self.assertEqual(self.action(cause_state="INTEGRADA"),"VERIFY_CONSUMPTION")
    def test_recurrence(self):
        self.assertEqual(self.action(cause_state="SUPERADA"),"REOPEN_AND_INVESTIGATE")
    def test_intervention_and_regression(self):
        self.assertEqual(self.action(),"INTERVENE")
        self.assertEqual(self.action(outcome="REGRESSION"),"REVERT_AND_DIAGNOSE")
        self.assertEqual(self.action(outcome="INSUFFICIENT"),"CHANGE_METHOD")
    def test_feedback_not_report(self):
        self.assertEqual(self.action(outcome="FAVORABLE",no_regression_verified=False),"VERIFY_OUTCOME")
        self.assertEqual(self.action(outcome="FAVORABLE",no_regression_verified=True,
                                     comparison_verified=True,feedback_consumed=False),"APPLY_FEEDBACK")
        self.assertEqual(self.action(outcome="FAVORABLE",no_regression_verified=True,
                                     comparison_verified=True,feedback_consumed=True),"CONTINUE")
    def test_exhaustion_requires_receipts(self):
        self.assertEqual(self.action(alternatives_exhausted=True,outcome="INSUFFICIENT"),
                         "INVESTIGATE_ALTERNATIVES")
        self.assertEqual(self.action(alternatives_exhausted=True,outcome="INSUFFICIENT",
                                     attempt_refs=["reviewed:attempt"],alternatives_reviewed=True,
                                     residual_verified=True,owner_decision_identified=True),"ESCALATE_EXHAUSTED")
    def test_reserved_decision(self):
        self.assertEqual(self.action(authorized=False),"ESCALATE_RESERVED_DECISION")
    def test_invalid_input(self):
        for bad in [dict(source_kind="CI_SUCCESS"),dict(authorized="yes"),dict(cause_state="PASS")]:
            x=case()
            x.update(bad)
            with self.assertRaises(ValueError):
                sac_action(x)
    def test_initial_audit_coverage(self):
        p=Path(__file__).resolve().parents[1]/"stem/v2/HALLAZGOS.md"
        ids=[l.split("|")[1].strip() for l in p.read_text(encoding="utf-8").splitlines()
             if l.startswith(("| ADM DEP-","| SCI-DEP-","| STEM-DEP-"))]
        expected=[f"ADM DEP-{i:02}" for i in range(1,12)]+[f"SCI-DEP-{i:02}" for i in range(1,14)]+[f"STEM-DEP-{i:02}" for i in range(1,13)]
        self.assertEqual(sorted(ids),sorted(expected))
