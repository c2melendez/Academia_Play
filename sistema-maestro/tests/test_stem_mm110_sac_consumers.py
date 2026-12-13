"""Exercise only the Academia Play handoff from UNI continuity to STEM-08."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import test_stem_branch_continuity as continuity_tests

import branch_continuity

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stem"))
from implementation_audit import derive_cell, observation


MAIN = continuity_tests.A
CURRICULUM = continuity_tests.B


class Mm110SacConsumers(unittest.TestCase):
    def test_reviewed_signal_reaches_current_stem08_without_promoting_acceptance(self):
        provider = continuity_tests.BranchContinuityTests()
        provider.setUp()
        macro = {
            "source_blobs": {"manifest": MAIN},
            "approved_competency_denominator": None,
            "accepted_competencies": None,
        }
        window = {
            "line": "UNI",
            "repository": branch_continuity.REPOSITORY,
            "scope": "unah-mm110",
            "criterion": "synthetic",
            "cohort_sha256": "a" * 64,
            "denominator": 1,
            "before_sha": MAIN,
            "after_sha": CURRICULUM,
            "source_kind": "REVIEWED_LOCAL_LEDGER",
            "start": "2026-11-27T00:00:00Z",
            "end": "2026-11-27T01:00:00Z",
            "evidence_ref": "fixture",
            "accepted_before": ["fixture"],
            "accepted_after": [],
        }
        with patch.object(branch_continuity, "observe_uni", return_value=macro):
            pending = branch_continuity.audit(provider.get)
            current = branch_continuity.audit(provider.get, {"windows": [window]})
            stale = branch_continuity.audit(
                provider.get, {"windows": [dict(window, after_sha=MAIN)]}
            )

        self.assertEqual("MEASURE_AND_CONTINUE", pending["uni_work_selection"]["action"])
        self.assertEqual("REVIEW_INPUT", stale["uni_work_selection"]["action"])
        self.assertEqual([], stale["uni_work_selection"]["sac"])
        self.assertIsNone(current["uni_macro"]["approved_competency_denominator"])
        self.assertIsNone(current["uni_macro"]["accepted_competencies"])
        self.assertFalse(current["certification_transfer"])
        received = observation("AP", MAIN, {}, {}, current, {}, uni_head=CURRICULUM)
        selection = received["uni_work_selection"]
        self.assertEqual("REVIEW_SAC", selection["action"])
        self.assertEqual(["REVOCATION"], selection["sac"][0]["signals"])
        self.assertFalse(selection["dispatch_authorized"])
        cell = derive_cell("AP", 8, (), {}, None, received, {}, MAIN)
        self.assertIn("acciones SAC por criterio en MM-110", cell["next_action"])
        self.assertFalse(cell["closure_authorized"])

        self.assertNotIn(
            "uni_work_selection", observation("AP", MAIN, {}, {}, current, {}, uni_head=MAIN)
        )
        current["uni_work_selection"] = dict(selection, dispatch_authorized=True)
        self.assertNotIn(
            "uni_work_selection", observation("AP", MAIN, {}, {}, current, {}, uni_head=CURRICULUM)
        )
