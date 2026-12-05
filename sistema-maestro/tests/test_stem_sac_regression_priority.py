import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stem"))
from pace import sac_action, summarize

def case(**changes):
    x = dict(source_kind='REVIEWED_CAUSAL_PROJECTION', scope='synthetic:test', material_insufficiency=True, independent_work=True, authorized=True, cause_state='NEW', reviewed_cause_evidence=True, cause_evidence_ref='synthetic:review', active_equivalent_intervention=False, outcome='REGRESSION', alternatives_exhausted=False)
    x.update(changes)
    return x

class RegressionPriority(unittest.TestCase):
    def action(self, **changes):
        r=sac_action(case(**changes))
        self.assertEqual(r['authority'],'DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH')
        self.assertTrue(r['continue_independent'])
        return r['action']
    def test_candidate_regression(self):
        self.assertEqual(self.action(cause_state='CORREGIDA_CANDIDATA'),'REVERT_AND_DIAGNOSE')
    def test_integrated_regression(self):
        self.assertEqual(self.action(cause_state='INTEGRADA'),'REVERT_AND_DIAGNOSE')
    def test_new_regression(self):
        self.assertEqual(self.action(),'REVERT_AND_DIAGNOSE')
    def test_no_authority(self):
        self.assertEqual(self.action(authorized=False,cause_state='INTEGRADA'),'REVIEW_AUTHORITY')
    def test_existing_writer(self):
        self.assertEqual(self.action(active_equivalent_intervention=True,cause_state='INTEGRADA'),'RECOVER_EXISTING')
    def test_unreviewed(self):
        self.assertEqual(self.action(reviewed_cause_evidence=False),'INVESTIGATE')
    def test_unknown_cause(self):
        self.assertEqual(self.action(cause_state='UNKNOWN'),'INVESTIGATE')
    def test_superseded_cause(self):
        self.assertEqual(self.action(cause_state='SUPERADA'),'REOPEN_AND_INVESTIGATE')
    def test_candidate_pending(self):
        self.assertEqual(self.action(cause_state='CORREGIDA_CANDIDATA',outcome='PENDING'),'VERIFY_CANDIDATE')
    def test_integrated_pending(self):
        self.assertEqual(self.action(cause_state='INTEGRADA',outcome='PENDING'),'VERIFY_CONSUMPTION')
    def test_no_material(self):
        self.assertEqual(self.action(material_insufficiency=False,outcome='PENDING'),'CONTINUE')
    def test_measured_signal(self):
        w=dict(line='UNI',repository='c2melendez/Academia_Play',scope='synthetic:test',criterion='TECH',cohort_sha256='a'*64,denominator=2,before_sha='a'*40,after_sha='b'*40,start='2026-12-04T00:00:00Z',end='2026-12-04T01:00:00Z',source_kind='REVIEWED_LOCAL_LEDGER',evidence_ref='synthetic:window',accepted_before=['x'],accepted_after=[])
        p=case(cause_state='INTEGRADA',material_insufficiency=False)
        p.update({k:w[k] for k in ('line','repository','scope','criterion','cohort_sha256','before_sha','after_sha','start','end','evidence_ref')})
        r=summarize({'windows':[w],'causal_projections':[p]})['sac'][0]
        self.assertEqual(r['signals'],['REVOCATION'])
        self.assertEqual(r['action'],'REVERT_AND_DIAGNOSE')

if __name__=='__main__': unittest.main()
