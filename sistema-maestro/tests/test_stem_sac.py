"""SAC diagnostics, never product acceptance; synthetic cases only."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"stem"))
from pace import sac_action, summarize

def case(**kw):
    return dict(source_kind="REVIEWED_CAUSAL_PROJECTION",scope="member/criterion",
                material_insufficiency=True,independent_work=True,authorized=True,
                cause_state="NEW",reviewed_cause_evidence=True,cause_evidence_ref="synthetic:cause",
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
    def test_regression_is_material_even_without_shortfall_flag(self):
        self.assertEqual(self.action(material_insufficiency=False, outcome="REGRESSION"),
                         "REVERT_AND_DIAGNOSE")
        self.assertEqual(self.action(material_insufficiency=False, outcome="REGRESSION",
                                     reviewed_cause_evidence=False), "INVESTIGATE")
        self.assertEqual(self.action(material_insufficiency=False, outcome="REGRESSION",
                                     authorized=False), "REVIEW_AUTHORITY")
        self.assertEqual(self.action(material_insufficiency=False, outcome="FAVORABLE"),
                         "CONTINUE")

    def test_reviewed_regression_precedes_equivalent_active_intervention(self):
        # DEP-09: recovery cannot hide deterioration of an active correction.
        for cause_state in ("NEW", "CORREGIDA_CANDIDATA", "INTEGRADA"):
            with self.subTest(cause_state=cause_state):
                self.assertEqual(self.action(cause_state=cause_state,
                                             active_equivalent_intervention=True,
                                             outcome="REGRESSION"),
                                 "REVERT_AND_DIAGNOSE")
        # Preserve independent-work continuity and the authority/evidence gates.
        self.assertEqual(self.action(active_equivalent_intervention=True,
                                     outcome="REGRESSION",authorized=False),
                         "REVIEW_AUTHORITY")
        self.assertEqual(self.action(active_equivalent_intervention=True,
                                     outcome="REGRESSION",reviewed_cause_evidence=False),
                         "INVESTIGATE")
        self.assertEqual(self.action(active_equivalent_intervention=True,
                                     outcome="NOT_EXECUTED"),
                         "RECOVER_EXISTING")
        for missing in (None, "yes"):
            with self.subTest(missing=missing), self.assertRaisesRegex(
                    ValueError, "missing boolean active_equivalent_intervention"):
                self.action(active_equivalent_intervention=missing,
                            outcome="REGRESSION")
        self.assertEqual(self.action(cause_state="SUPERADA",
                                     active_equivalent_intervention=True,
                                     outcome="REGRESSION"),
                         "REOPEN_AND_INVESTIGATE")

    def test_feedback_not_report(self):
        self.assertEqual(self.action(outcome="FAVORABLE",no_regression_verified=False),"VERIFY_OUTCOME")
        self.assertEqual(self.action(outcome="FAVORABLE",no_regression_verified=True,
                                     comparison_verified=True,comparison_ref="synthetic:comparison",
                                     regression_ref="synthetic:regression",feedback_consumed=False),"APPLY_FEEDBACK")
        self.assertEqual(self.action(outcome="FAVORABLE",no_regression_verified=True,
                                     comparison_verified=True,comparison_ref="synthetic:comparison",
                                     regression_ref="synthetic:regression",feedback_consumed=True,feedback_ref="synthetic:feedback"),"CONTINUE")
    def test_exhaustion_requires_receipts(self):
        self.assertEqual(self.action(alternatives_exhausted=True,outcome="INSUFFICIENT"),
                         "INVESTIGATE_ALTERNATIVES")
        self.assertEqual(self.action(alternatives_exhausted=True,outcome="INSUFFICIENT",
                                     attempt_refs=["reviewed:attempt"],alternatives_reviewed=True,
                                     residual_verified=True,owner_decision_identified=True,
                                     alternatives_ref="synthetic:alternatives",residual_ref="synthetic:residual",
                                     owner_decision_ref="synthetic:decision"),"ESCALATE_EXHAUSTED")
    def test_reserved_decision(self):
        self.assertEqual(self.action(authorized=False),"REVIEW_AUTHORITY")
        self.assertEqual(self.action(authorized=False,owner_decision_ref="synthetic:decision"),"ESCALATE_RESERVED_DECISION")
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

    def test_missing_causal_and_feedback_references(self):
        self.assertEqual(self.action(cause_evidence_ref=""),"INVESTIGATE")
        self.assertEqual(self.action(outcome="FAVORABLE",no_regression_verified=True,comparison_verified=True),"VERIFY_OUTCOME")
        self.assertEqual(self.action(outcome="FAVORABLE",no_regression_verified=True,comparison_verified=True,
                                     comparison_ref="synthetic:comparison",regression_ref="synthetic:regression",
                                     feedback_consumed=True),"APPLY_FEEDBACK")
    def pace_windows(self):
        def w(n):
            return dict(line="ADM",scope="MAT-ARIT-01",repository="c2melendez/desafio-gramatical",
                        criterion="PASS_SEMANTIC",cohort_sha256="a"*64,denominator=10,
                        before_sha=f"{n:040x}",after_sha=f"{n+1:040x}",source_kind="REVIEWED_LOCAL_LEDGER",
                        evidence_ref="synthetic:window",start=f"2026-11-01T{n-1:02d}:00:00Z",
                        end=f"2026-11-01T{n:02d}:00:00Z",accepted_before=[],accepted_after=[])
        return [w(1),w(2)]
    def test_duplicate_measured_identity_is_rejected(self):
        from pace import sac_from_pace
        report = summarize({"windows": self.pace_windows()})["members"][0]
        self.assertEqual(len(sac_from_pace([report], [], [])), 1)
        with self.assertRaisesRegex(ValueError, "duplicate measured report identity"):
            sac_from_pace([report, dict(report)], [], [])
        with self.assertRaisesRegex(ValueError, "duplicate measured report identity"):
            sac_from_pace([report, dict(report, signals=[])], [], [])

    def test_native_pace_signal_requires_causal_investigation(self):
        w=self.pace_windows()
        r=summarize({"windows":w})
        self.assertEqual(r["sac"][0]["action"],"INVESTIGATE")
        self.assertEqual(r["sac"][0]["signals"],["STALLED"])
        self.assertEqual(summarize({"windows":w[:1]})["sac"][0]["action"],"MEASURE_AND_CONTINUE")
    def test_projection_is_bound_and_cannot_suppress_signal(self):
        w=self.pace_windows()
        fields=("line","repository","scope","criterion","cohort_sha256","before_sha","after_sha","start","end","evidence_ref")
        projection=case()
        projection.update({k:w[-1][k] for k in fields})
        projection["material_insufficiency"]=False
        self.assertEqual(summarize({"windows":w,"causal_projections":[projection]})["sac"][0]["action"],"INTERVENE")
        projection["active_equivalent_intervention"]=True
        self.assertEqual(summarize({"windows":w,"causal_projections":[projection]})["sac"][0]["action"],"RECOVER_EXISTING")
        with self.assertRaises(ValueError):
            summarize({"windows":w,"causal_projections":[projection,projection]})
        projection["after_sha"]="c"*40
        with self.assertRaises(ValueError):
            summarize({"windows":w,"causal_projections":[projection]})
    def test_bilateral_lag_and_early_shortfall(self):
        w=self.pace_windows()[0]
        w["mapping_sha256"]="b"*64
        b=dict(w,repository="c2melendez/academia-paa-phuma",accepted_after=["x","y","z"])
        r=summarize({"windows":[w,b]})
        lag=next(x for x in r["sac"] if x["repository"]==w["repository"])
        self.assertIn("BILATERAL_LAG",lag["signals"])
        self.assertEqual(lag["action"],"INVESTIGATE")
        fields=("line","repository","scope","criterion","cohort_sha256","before_sha","after_sha","start","end","evidence_ref")
        projection=case()
        projection.update({k:w[k] for k in fields})
        self.assertEqual(summarize({"windows":[w],"causal_projections":[projection]})["sac"][0]["action"],"INTERVENE")

    def test_favorable_projection_preserves_missing_baseline_measurement(self):
        # Regression for ADM DEP-11 / STEM-DEP-09: reviewed feedback
        # cannot erase an outstanding measurement obligation.
        w = self.pace_windows()[:1]
        fields = ("line", "repository", "scope", "criterion", "cohort_sha256",
                  "before_sha", "after_sha", "start", "end", "evidence_ref")
        projection = case()
        projection.update({k: w[-1][k] for k in fields})
        projection.update(material_insufficiency=False, outcome="FAVORABLE",
                          no_regression_verified=True, comparison_verified=True,
                          comparison_ref="synthetic:comparison",
                          regression_ref="synthetic:regression",
                          feedback_consumed=True, feedback_ref="synthetic:feedback")
        observed = summarize({"windows": w, "causal_projections": [projection]})
        self.assertEqual(observed["members"][0]["decision"], "MEASURE")
        self.assertEqual(observed["sac"][0]["action"], "MEASURE_AND_CONTINUE")
        self.assertEqual(observed["sac"][0]["signals"], [])

        # A material shortfall still takes precedence even with favorable evidence.
        projection["material_insufficiency"] = True
        observed = summarize({"windows": w, "causal_projections": [projection]})
        self.assertEqual(observed["sac"][0]["action"], "MEASURE_AND_CONTINUE")

        # Without reviewed feedback the SAC recommendation is not CONTINUE.
        projection["material_insufficiency"] = True
        projection["feedback_consumed"] = False
        self.assertEqual(
            summarize({"windows": w, "causal_projections": [projection]})["sac"][0]["action"],
            "APPLY_FEEDBACK"
        )

    def test_favorable_projection_cannot_suppress_measured_stall(self):
        w = self.pace_windows()
        fields = ("line", "repository", "scope", "criterion", "cohort_sha256",
                  "before_sha", "after_sha", "start", "end", "evidence_ref")
        projection = case()
        projection.update({k: w[-1][k] for k in fields})
        projection.update(outcome="FAVORABLE", no_regression_verified=True,
                          comparison_verified=True, comparison_ref="synthetic:comparison",
                          regression_ref="synthetic:regression", feedback_consumed=True,
                          feedback_ref="synthetic:feedback")
        row = summarize({"windows": w, "causal_projections": [projection]})["sac"][0]
        self.assertEqual(row["signals"], ["STALLED"])
        self.assertEqual(row["action"], "REOPEN_AND_INVESTIGATE")

    def test_causal_projection_requires_full_window_and_checkout_identity(self):
        w=self.pace_windows()[0]
        fields=("line","repository","scope","criterion","cohort_sha256","before_sha","after_sha","start","end","evidence_ref")
        projection=case()
        projection.update({k:w[k] for k in fields})
        self.assertEqual(summarize({"windows":[w],"causal_projections":[projection]})["sac"][0]["action"],"INTERVENE")
        for changes in ({"start":"2026-10-31T23:00:00Z"},{"before_sha":"c"*40}):
            with self.assertRaisesRegex(ValueError,"stale or unmatched"):
                summarize({"windows":[dict(w,**changes)],"causal_projections":[projection]})
        for field in ("start","before_sha"):
            incomplete=dict(projection)
            del incomplete[field]
            with self.assertRaisesRegex(ValueError,"incomplete causal projection identity"):
                summarize({"windows":[w],"causal_projections":[incomplete]})
        self.assertEqual(summarize({"windows":[w]})["sac"][0]["action"],"MEASURE_AND_CONTINUE")
