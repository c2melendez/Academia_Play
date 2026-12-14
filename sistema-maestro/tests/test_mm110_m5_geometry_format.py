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
    def test_recognized_geometric_answers_still_need_the_right_classification(self):
        cases = (
            ("m5-f29-t-3", "0", "si", "0", "@@@"),
            ("m5-f29-t-4", "1,-19/2", "III", "1,-19/2", "@@@"),
            ("m5-f29-t-2", "I", "0,6", "I", "0,@@@"),
            ("m5-f32-t-1", "0,0", "vertical", "0,1", "@@@"),
            ("m5-f34-t-4", "1,-222", "secantes", "1,-222", "@@@"),
        )
        for ident, wrong_step, wrong_solution, mixed_step, malformed in cases:
            with self.subTest(item=ident):
                item = ALL_INDEX[ident]
                operation, stimulus = item["operation"], item["stimulus"]
                proof, result = item["expected"]
                self.assertEqual("VERIFIED", verify(operation, stimulus, proof, result).status)
                self.assertEqual("CARTESIAN_MISMATCH", verify(operation, stimulus, wrong_step, wrong_solution).reason)
                self.assertEqual("INVALID_FORMAT_OR_DOMAIN", verify(operation, stimulus, mixed_step, malformed).reason)

    def test_unrecognized_membership_keeps_the_transfer_attempt(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "geometry.sqlite"
            store = Store(path, "F29")
            for _ in range(4):
                self.assertTrue(answer(store, "learner", store.start("learner"))["accepted"])
            active = store.start("learner")
            self.assertEqual("m5-f29-t-3", active["id"])
            _, _, reason = values(active)
            progress = store.progress("learner")
            self.assertEqual({"status": "INVALID_INPUT"}, store.submit("learner", active["attempt_id"], "@@@", reason, "0"))
            reopened = Store(path, "F29")
            self.assertEqual(active, reopened.start("learner"))
            self.assertEqual(progress, reopened.progress("learner"))
            self.assertTrue(answer(reopened, "learner", active)["eligible_evidence"])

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
