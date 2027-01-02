"""Synthetic receipts check the projection, never a learner-facing result."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from mm110_acceptance_receipts import project_amsmath


class AMSMathTests(unittest.TestCase):
    def setUp(self):
        self.sha = "a" * 40
        self.row = dict(unit="F01", mode="Examen", field="answer", structure="cases")
        self.receipts = []
        for suite, module, checks in (
            ("contracts", "test_oracle", ("oracle negative regression", "roundtrip non_equivalence regression")),
            ("browser", "test_ui_browser", ("render accessible narrow wide", "edit negative keyboard accessible recover no_aids")),
        ):
            tests = {}
            for criterion, names in zip(("U09", "U10"), checks):
                for name in names.split():
                    ident = f"{module}.Cases.test_{criterion}_{name}"
                    self.row.setdefault(criterion, {})[name] = ident
                    tests[ident] = "OK"
            self.receipts.append(dict(checkout=self.sha, suite=suite, suite_success=True,
                                      planned_tests=list(tests), tests_run=len(tests), tests=tests,
                                      authority="RAW_TEST_OBSERVATIONS_NO_PASS"))

    def observe(self):
        return project_amsmath([self.row], self.receipts, self.sha)["rows"][0]

    def test_complete_requires_review(self):
        for key in ("U09", "U10"):
            self.assertEqual(self.observe()[key]["observation"], "REVIEW")

    def test_exam_and_non_editable_surfaces(self):
        del self.row["U10"]["no_aids"]
        self.assertEqual(self.observe()["U10"]["missing_or_unverified"], ["no_aids"])
        self.row["mode"] = "Ruta"
        self.assertEqual(self.observe()["U10"]["observation"], "REVIEW")
        self.row["U10"] = {"reason": "Solo lectura", "evidence": "actividad/1"}
        self.assertEqual(self.observe()["U10"]["observation"], "REVIEW_NA")
        self.row["mode"] = "Examen"
        with self.assertRaisesRegex(ValueError, "U10 no_aids is mandatory"):
            self.observe()
        self.row["mode"] = "Ruta"
        self.row["U10"]["evidence"] = " "
        with self.assertRaises(ValueError):
            self.observe()

    def test_independent_criteria(self):
        del self.row["U09"]["narrow"]
        self.assertEqual(self.observe()["U09"]["observation"], "OPEN")
        self.assertEqual(self.observe()["U10"]["observation"], "REVIEW")
        del self.row["U10"]
        self.assertEqual(self.observe()["U10"]["observation"], "OPEN")

    def test_repeated_and_wrong_suite(self):
        self.row["U09"]["wide"] = self.row["U09"]["narrow"]
        self.row["U10"]["roundtrip"] = self.row["U09"]["render"]
        self.assertEqual(self.observe()["U09"]["missing_or_unverified"], ["wide"])
        self.assertEqual(self.observe()["U10"]["missing_or_unverified"], ["roundtrip"])

    def test_incomplete_or_adverse_receipts(self):
        self.receipts[0]["tests"][self.row["U09"]["oracle"]] = "FAIL"
        self.receipts[1]["tests_run"] -= 1
        for key in ("U09", "U10"):
            self.assertEqual(self.observe()[key]["observation"], "OPEN")

    def test_reject_stale_and_duplicate(self):
        for scope in ([], [self.row, self.row]):
            with self.assertRaises(ValueError):
                project_amsmath(scope, self.receipts, self.sha)
        with self.assertRaises(ValueError):
            project_amsmath([self.row], self.receipts * 2, self.sha)
        self.receipts[0]["checkout"] = "b" * 40
        with self.assertRaises(ValueError):
            self.observe()
