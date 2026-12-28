"""STEM-01 UN-01: explicit consumer dependency boundary (observation only)."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stem"))
import implementation_audit as m

HEAD = "82507f37a7470696acbf4c7a15164f5326159a62"
BASE = {p: blob for p, (_, blob) in m.UNI_BOUNDARY_OBSERVED.items()}
FLAGS = ("reuse_authorized", "dispatch_authorized", "product_pass")


class UniBoundaryTests(unittest.TestCase):
    def boundary(self, tree, head=HEAD):
        return m.uni_dependency_boundary(tree, {}, head, {"PROMPT_EJECUTOR_REPOSITORIO.md"})

    def test_observed_baseline_never_claims_completeness(self):
        r = self.boundary(dict(BASE))
        self.assertEqual(r["unreviewed_changes"], [])
        self.assertFalse(r["boundary_complete"])
        self.assertEqual(r["impact"], "NO_INDEPENDENCE_PROOF")
        self.assertEqual(r["consumer_head"], HEAD)
        self.assertTrue(all(r[k] is False for k in FLAGS))

    def test_pertinent_instrument_change_is_surfaced(self):
        for path in BASE:
            tree = dict(BASE, **{path: "6" * 40})
            r = self.boundary(tree)
            self.assertEqual(r["unreviewed_changes"], [path])
            self.assertEqual(r["untracked_pertinent"][path]["status"], "CHANGED_UNREVIEWED")
            self.assertEqual(r["impact"], "UNKNOWN")
            self.assertTrue(all(r[k] is False for k in FLAGS))

    def test_missing_instrument_is_not_absence_of_change(self):
        path = "sistema-maestro/stem/uni_receipts.py"
        tree = {p: b for p, b in BASE.items() if p != path}
        r = self.boundary(tree)
        self.assertEqual(r["untracked_pertinent"][path]["status"], "MISSING")
        self.assertIn(path, r["unreviewed_changes"])

    def test_unrelated_change_is_not_reported(self):
        tree = dict(BASE, **{"sistema-maestro/docs/mm110/MM110_M1_BANK.json": "0" * 40})
        self.assertEqual(self.boundary(tree)["unreviewed_changes"], [])

    def test_invalid_consumer_checkout_is_rejected(self):
        for head in ("", "main", None, "8aff410"):
            with self.assertRaises(Exception):
                self.boundary(dict(BASE), head)


if __name__ == "__main__":
    unittest.main()
