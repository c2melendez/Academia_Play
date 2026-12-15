"""Exercise only the Academia Play handoff from UNI continuity to STEM-08."""
import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import test_stem_branch_continuity as continuity_tests

import branch_continuity

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stem"))
from implementation_audit import derive_cell, observation


MAIN = continuity_tests.A
CURRICULUM = continuity_tests.B
REPOSITORY_PREFIX = branch_continuity.REPOSITORY + "/"


class Mm110SacConsumers(unittest.TestCase):
    def test_reviewed_signal_reaches_current_stem08_without_promoting_acceptance(self):
        provider = continuity_tests.BranchContinuityTests()
        provider.setUp()
        macro = {
            "source_blobs": {p: MAIN for p in branch_continuity.UNI_PATHS.values()},
            "checkout": CURRICULUM,
            "authority": "OBSERVATION_ONLY_NO_PASS_NO_REUSE",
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
        self.assertIn("stem_vigence_checkpoint", current)
        for bad in ({}, dict(macro, checkout=MAIN), dict(macro, source_blobs={"manifest": MAIN}),
                    dict(macro, authority="PASS")):
            denied=branch_continuity.uni_work_selection(CURRICULUM,bad,{"windows":[window]})
            self.assertEqual("REVIEW_INPUT",denied["action"])
            self.assertFalse(denied["dispatch_authorized"])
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
        missing_branch={**current,"branches":[r for r in current["branches"] if r["branch"]=="main"]}
        self.assertNotIn("uni_work_selection",observation("AP",MAIN,{}, {}, missing_branch,{},uni_head=CURRICULUM))
        bad_authority={**current,"uni_work_selection":dict(selection,authority="PASS")}
        self.assertNotIn("uni_work_selection",observation("AP",MAIN,{}, {},bad_authority,{},uni_head=CURRICULUM))
        self.assertNotIn("uni_work_selection",observation("AP",MAIN,{}, {},{**current,"certification_transfer":True},{},uni_head=CURRICULUM))
        current["uni_work_selection"] = dict(selection, dispatch_authorized=True)
        self.assertNotIn(
            "uni_work_selection", observation("AP", MAIN, {}, {}, current, {}, uni_head=CURRICULUM)
        )

        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "synthetic-reviewed.json"
            def invoke(args):
                output = io.StringIO()
                with (patch.object(sys, "argv", ["branch_continuity.py", *args]),
                      patch.object(branch_continuity, "get_json",
                                   side_effect=lambda url, _: provider.get(url.split(REPOSITORY_PREFIX, 1)[1])),
                      patch.object(branch_continuity, "observe_uni", return_value=macro),
                      redirect_stdout(output)):
                    self.assertEqual(0, branch_continuity.main())
                return json.loads(output.getvalue())["uni_work_selection"]

            missing = invoke([])
            self.assertEqual({"state": "NOT_SUPPLIED", "sha256": None}, missing["reviewed_input"])
            args = ["--reviewed-uni-pace", str(path)]
            unreadable = invoke(args)
            self.assertEqual("UNREADABLE", unreadable["reviewed_input"]["state"])
            self.assertEqual("REVIEW_INPUT", unreadable["action"])
            for raw, state, action in (
                (b"\xff", "INVALID", "REVIEW_INPUT"),
                (b'{"windows": []}', "EMPTY", "MEASURE_AND_CONTINUE"),
                (json.dumps({"windows": [dict(window, after_sha=MAIN)]}).encode(),
                 "REJECTED", "REVIEW_INPUT"),
                (json.dumps({"windows": [window]}, indent=2).encode(),
                 "CONSUMED", "REVIEW_SAC"),
            ):
                with self.subTest(reviewed_input=state):
                    path.write_bytes(raw)
                    read = invoke(args)
                    self.assertEqual(action, read["action"])
                    self.assertEqual({"state": state, "sha256": sha256(raw).hexdigest()},
                                     read["reviewed_input"])
                    self.assertFalse(read["dispatch_authorized"])
