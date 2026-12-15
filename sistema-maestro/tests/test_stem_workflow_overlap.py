import copy
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"stem"))
from workflow_overlap import SNAPSHOT,audit,seconds,audit_backend_pairs

class StemWorkflowOverlapTests(unittest.TestCase):
    def setUp(self):
        self.observations=json.loads(SNAPSHOT.read_text(encoding="utf-8"))["observations"]
    def test_real_observations(self):
        result=audit(self.observations)
        self.assertEqual(len(result["candidates"]),8)
        self.assertFalse(result["reuse_authorized"])
        self.assertTrue(all(not c["reuse_authorized"] for c in result["candidates"]))
        self.assertTrue(all(c["classification"]=="CONTEXT_DIFF_REVIEW" for c in result["candidates"] if c["repository"].endswith("lite")))
        self.assertTrue(all(c["classification"]=="SAME_DECLARED_CONTEXT_REVIEW" for c in result["candidates"] if c["repository"].endswith("plus")))
        self.assertGreater(result["paired_runner_seconds_lower_bound"],0)
    def test_sha_separation(self):
        observations=copy.deepcopy(self.observations)
        observations[1]["commit"]="f"*40
        self.assertEqual(len(audit(observations)["candidates"]),4)
    def test_corrupt_workflow_fails(self):
        observations=copy.deepcopy(self.observations)
        observations[0]["workflow_yaml"]+="\n# mutated"
        with self.assertRaises(ValueError):
            audit(observations)
    def test_duplicate_run_fails(self):
        with self.assertRaises(ValueError):
            audit(self.observations+[self.observations[0]])
    def test_skipped_not_counted(self):
        self.assertIsNone(seconds({"conclusion":"skipped","started_at":"2026-11-28T00:00:00Z","completed_at":"2026-11-28T00:00:10Z"}))

    def test_five_real_backend_pairs_do_not_authorize_gate_reuse(self):
        pairs=json.loads(SNAPSHOT.read_text(encoding="utf-8"))["backend_pairs"]
        report=audit_backend_pairs(pairs)
        self.assertEqual(report["pair_count"],5)
        self.assertAlmostEqual(report["paired_suite_seconds"],5196.01,places=2)
        self.assertTrue(all(r["classification"]=="CONTEXT_DIFF_REVIEW" and r["different_fields"]==["install","command"] and r["result_counts_equal"] for r in report["pairs"]))
        self.assertIsNone(report["savings_seconds"])
        self.assertFalse(report["equivalence_proven"])
        self.assertFalse(report["reuse_authorized"])
        self.assertTrue(all(not r["reuse_authorized"] for r in report["pairs"]))

    def test_backend_pair_rejects_wrong_checkout_missing_inputs_and_duplicate_execution(self):
        pairs=json.loads(SNAPSHOT.read_text(encoding="utf-8"))["backend_pairs"]
        for mutate in (lambda p:p[0]["observations"][1].update(checkout="0"*40),
                       lambda p:p[0]["inputs"].pop("backend/requirements.txt"),
                       lambda p:p[0]["observations"][1].update(run_id=p[0]["observations"][0]["run_id"]),
                       lambda p:p[0]["observations"][0].update(seconds=-1)):
            candidate=copy.deepcopy(pairs)
            mutate(candidate)
            with self.assertRaises(ValueError):audit_backend_pairs(candidate)
        with self.assertRaises(ValueError):audit_backend_pairs(pairs+[pairs[0]])
