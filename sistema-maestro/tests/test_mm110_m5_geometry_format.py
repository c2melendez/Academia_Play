"""The notation of a point or an intercept stays independent of the reasoning."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from mm110_cartesian_checks import verify
from mm110_m5_assess import ALL_INDEX
from test_mm110_m5_route import Store, answer, values


CASES = (
    ("F31","m5-f31-t-3","0,0","1,@@@"),
    ("F33","m5-f33-t-5","0,1,1","ninguno;@@@"),
)


class GeometryFormat(unittest.TestCase):
    def test_exact_and_malformed_result_after_a_wrong_step(self):
        for family, ident, wrong, malformed in CASES:
            with self.subTest(family=family):
                item=ALL_INDEX[ident]
                step, solution=item["expected"]
                op, stimulus=item["operation"],item["stimulus"]
                self.assertEqual("VERIFIED",verify(op,stimulus,step,solution).status)
                self.assertEqual("CARTESIAN_MISMATCH",verify(op,stimulus,wrong,solution).reason)
                for first in (step,wrong):
                    self.assertEqual("INVALID_FORMAT_OR_DOMAIN",verify(op,stimulus,first,malformed).reason)

    def test_reopen_database_after_a_format_error_in_transfer(self):
        for family, ident, wrong, malformed in CASES:
            with self.subTest(family=family), TemporaryDirectory() as tmp:
                database=Path(tmp)/"geometry.sqlite"
                s=Store(database,family)
                for _ in range(4):
                    self.assertTrue(answer(s,"learner",s.start("learner"))["accepted"])
                a=s.start("learner")
                if family=="F33":
                    step, _, reason=values(a)
                    self.assertFalse(s.submit("learner",a["attempt_id"],"3,8,37",reason,step)["accepted"])
                    a=s.start("learner")
                self.assertEqual(ident,a["id"])
                self.assertEqual("T",a["stage"])
                step, solution, reason=values(a)
                prior=s.progress("learner")
                self.assertEqual({"status":"INVALID_INPUT"},s.submit("learner",a["attempt_id"],malformed,reason,wrong))
                s=Store(database,family)
                self.assertEqual(prior,s.progress("learner"))
                self.assertEqual(a,s.start("learner"))
                self.assertTrue(s.submit("learner",a["attempt_id"],solution,reason,step)["eligible_evidence"])
