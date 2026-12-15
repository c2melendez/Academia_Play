"""Transfer choices preserve the reasoning target without giving evaluated values."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from mm110_m2_f08 import ALL_INDEX as M2, assess as assess_m2
from mm110_m3_f14 import ALL_INDEX as M3, assess as assess_m3
from mm110_m4_f22 import ALL_INDEX as M4, assess as assess_m4


class TransferChoices(unittest.TestCase):
    def test_m2_choices_keep_roots_and_conjugate_products_to_be_computed(self):
        cases = (
            ("m2-f10-t-2", ("x=8", "x=0"), ["8"], "0", "1", "x-8"),
            ("m2-f11-t-2", ("solo 1", "tanto 3", "divisor, 1", "solo 3"), ["3", "1"], "1", "x-1", None),
            ("m2-f13-t-1", ("10−4",), [], "sqrt(10)+2", "1", None),
        )
        for ident, clues, exclusions, numerator, denominator, lcd in cases:
            with self.subTest(item=ident):
                item = M2[ident]
                self.assertEqual("T", item["stage"])
                for clue in clues:
                    self.assertNotIn(clue, " ".join(item["choices"]))
                reason = item["correct_reason"]
                self.assertTrue(assess_m2(ident, exclusions, reason, numerator, denominator, lcd)["eligible_evidence"])
                self.assertFalse(assess_m2(ident, exclusions, reason, "2", denominator, lcd)["accepted"])
                self.assertFalse(assess_m2(ident, exclusions, (reason + 1) % 3, numerator, denominator, lcd)["accepted"])

    def test_m2_cancellation_and_nested_division_do_not_disclose_results(self):
        cases = (
            ("m2-f10-t-2", ("el cero", "cero obtenido", "x=8"), ["8"], "0", "1", "x-8", ([],)),
            ("m2-f11-t-1", ("recuperar cero", "x=0", "x=2"), ["0","2"], "x+7", "x-2", None, ([], ["0"], ["2"])),
        )
        for ident,clues,exclusions,numerator,denominator,lcd,wrong_domains in cases:
            with self.subTest(id=ident):
                item=M2[ident]
                preview=(item["prompt"]+" "+" ".join(item["choices"])).casefold()
                for clue in clues:
                    self.assertNotIn(clue.casefold(),preview)
                reason=item["correct_reason"]
                self.assertTrue(assess_m2(ident,exclusions,reason,numerator,denominator,lcd)["eligible_evidence"])
                self.assertFalse(assess_m2(ident,exclusions,(reason+1)%3,numerator,denominator,lcd)["accepted"])
                for wrong in wrong_domains:
                    self.assertFalse(assess_m2(ident,wrong,reason,numerator,denominator,lcd)["accepted"])
                self.assertIn("x=8" if ident=="m2-f10-t-2" else "x≠0",item["feedback"])
        self.assertFalse(assess_m2("m2-f10-t-2",["8"],1,"0","1","1")["accepted"])

    def test_m3_choices_keep_candidate_roots_to_be_computed(self):
        for ident, clue, incomplete in (
            ("m3-f19-t-1", "cero y uno", "-3"),
            ("m3-f19-t-2", "Descartar 5", "3"),
        ):
            with self.subTest(item=ident):
                item = M3[ident]
                self.assertEqual("T", item["stage"])
                self.assertNotIn(clue, " ".join(item["choices"]))
                proof, exact = item["expected"]
                reason = item["correct_reason"]
                self.assertTrue(assess_m3(ident, proof, exact, reason)["eligible_evidence"])
                self.assertFalse(assess_m3(ident, proof, incomplete, reason)["accepted"])
                self.assertFalse(assess_m3(ident, proof, exact, (reason + 1) % 3)["accepted"])

    def test_m4_choices_keep_excluded_points_to_be_computed(self):
        for ident, clue, admitted_hole in (
            ("m4-f26-t-3", "valor 11", "[-11,inf)"),
            ("m4-f26-t-4", "incluido 12", "[-7,-7] union [12,12]"),
        ):
            with self.subTest(item=ident):
                item = M4[ident]
                self.assertEqual("T", item["stage"])
                self.assertNotIn(clue, " ".join(item["choices"]))
                proof, exact = item["expected"]
                reason = item["correct_reason"]
                self.assertTrue(assess_m4(ident, exact, reason, proof)["eligible_evidence"])
                self.assertFalse(assess_m4(ident, admitted_hole, reason, proof)["accepted"])
                self.assertFalse(assess_m4(ident, exact, (reason + 1) % 3, proof)["accepted"])
