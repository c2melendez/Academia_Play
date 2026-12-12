"""Independent transfers leave the calculation and procedure to the learner."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from mm110_m7_assess import ALL_INDEX as M7, assess as assess_m7
from mm110_m9_assess import ALL_INDEX as M9, assess as assess_m9


class IndependentProcedure(unittest.TestCase):
    def test_optimum_requires_an_admissible_point(self):
        item = M7["m7-f51-t-4"]
        self.assertNotIn("ancho 11 m", " ".join(item["choices"]))
        step, exact = item["expected"]
        reason = item["correct_reason"]
        self.assertTrue(assess_m7(item["id"], exact, reason, step)["eligible_evidence"])
        self.assertFalse(assess_m7(item["id"], "11,121", reason, step)["accepted"])
        self.assertFalse(assess_m7(item["id"], exact, (reason + 1) % 3, step)["accepted"])

    def test_curves_and_exact_logarithm_do_not_show_the_procedure(self):
        cases = (
            ("m9-f61-t-3", "A=f(0)", "2/5,5,7"),
            ("m9-f61-t-4", "A=f(0)", "4,4,6"),
            ("m9-f61-t-5", "A=f(0)", "3,12,-9"),
            ("m9-f62-t-4", "(7/2)/(3/4)", "14/3"),
            ("m9-f63-t-3", "argumentos 1 y a", "3,8,1,-4,2"),
            ("m9-f63-t-4", "argumentos 1 y a", "1/2,4,1,5,-3"),
            ("m9-f63-t-5", "argumentos 1 y a", "4,9,-1,6,7"),
        )
        for ident, clue, wrong in cases:
            with self.subTest(variant=ident):
                item = M9[ident]
                self.assertEqual("T", item["stage"])
                self.assertNotIn(clue, " ".join(item["choices"]))
                step, exact = item["expected"]
                reason = item["correct_reason"]
                self.assertTrue(assess_m9(ident, exact, reason, step)["eligible_evidence"])
                self.assertFalse(assess_m9(ident, wrong, reason, step)["accepted"])
                self.assertFalse(assess_m9(ident, exact, (reason + 1) % 3, step)["accepted"])
