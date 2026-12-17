import copy
import json
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"stem"))
from workflow_overlap import SNAPSHOT,audit,seconds,deduplicate_checks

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

    def test_deduplicate_exact_duplicate_preserves_apparent_duplicate(self):
        base={"id":"check-1","scope":"mat-01","owner":"M1","evidence":"receipt-1"}
        exact=dict(base)
        apparent=dict(base,scope="mat-02")
        other={ "id":"check-2","scope":"mat-01","owner":"M2","evidence":"receipt-2"}
        result=deduplicate_checks([base,exact,apparent,other])
        self.assertEqual(len(result["kept"]),3)
        self.assertEqual(len(result["removed"]),1)
        self.assertTrue(result["coverage_preserved"])
        self.assertEqual(result["unique_ids_kept"],["check-1","check-2"])
        self.assertIn(apparent,result["kept"])
        self.assertEqual(result["authority"],"DIAGNOSTIC_ONLY_NO_PASS")
        for bad in ([],None,[base,{k:v for k,v in base.items() if k!="owner"}],
                    [dict(base,evidence="")]):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                deduplicate_checks(bad)
