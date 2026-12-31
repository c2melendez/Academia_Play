"""STEM-05/06 UNI 2026-12-31: coordinator receipt import and record successors."""
import hashlib
import io
import json
import sys
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stem"))
import implementation_audit as a  # noqa: E402

HEAD = "5edb6be58ded91a497667344e5825db3e22834ff"
WF = ".github/workflows/academia-play-contracts.yml"


def receipt():
    r = a.UNI_RECEIPT_REVIEW
    return {"status": "OBSERVED", "authority": "DIAGNOSTIC_ONLY_NO_PASS",
            "selection": "PINNED_PRIOR_VERIFIED_CHECKPOINT", "checkout": r["checkout"],
            "manifest_blob": r["manifest_blob"],
            "suite_observations": {"contracts": "COMPLETE", "browser": "COMPLETE"},
            "registered_modules_observed": r["modules"], "registered_modules_total": r["modules"],
            "provenance": json.loads(json.dumps(r["provenance"])),
            "lab": {"authority": "DIAGNOSTIC_ONLY_NO_PASS", "checkout": r["checkout"],
                    "inventory_blob": r["lab_inventory_blob"], "families_total": r["families"],
                    "families_all_scenarios_observed_ok": r["families"],
                    "scenarios_total": r["scenarios"], "scenarios_observed_ok": r["scenarios"],
                    "browser_receipt_complete": True}}


def archive(payload, name="stem-uni-receipts.json"):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(name, json.dumps(payload))
    return buf.getvalue()


class Provider:
    def __init__(self, payload=None, *, run=None, artifacts=None, raw=None, ancestor=True):
        self.raw = raw if raw is not None else archive(payload or receipt())
        self.run = {"id": 7, "path": WF, "event": "push", "head_branch": "curriculum/mm110",
                    "head_sha": HEAD, "status": "completed", "conclusion": "success",
                    "run_attempt": 1} | (run or {})
        art = {"id": 9, "name": "stem-uni-receipts", "expired": False,
               "digest": "sha256:" + hashlib.sha256(self.raw).hexdigest(),
               "workflow_run": {"head_sha": HEAD}}
        self.artifacts = [art] if artifacts is None else artifacts
        self.ancestor = ancestor
        self.reads = []

    def page(self):
        return {"workflow_runs": [self.run]}

    def get(self, repo, path):
        self.reads.append(path)
        if path.startswith("actions/runs/"):
            return {"total_count": len(self.artifacts), "artifacts": self.artifacts}
        if path.startswith("compare/"):
            base = path.split("/", 1)[1].split("...")[0]
            return {"status": "ahead" if self.ancestor else "diverged",
                    "merge_base_commit": {"sha": base if self.ancestor else "0" * 40}}
        raise AssertionError(path)

    def get_bytes(self, repo, path):
        assert path == "actions/artifacts/9/zip"
        return self.raw


class CoordinatorReceiptImportTests(unittest.TestCase):
    def run_import(self, p):
        return a.import_consumer_uni_receipt(p.get, p.get_bytes, HEAD, p.page())

    def test_positive_exact_head_receipt_feeds_existing_reader(self):
        p = Provider()
        out = self.run_import(p)
        self.assertEqual(out["status"], "IMPORTED")
        self.assertEqual(out["pinned_checkout"], a.UNI_RECEIPT_REVIEW["checkout"])
        self.assertEqual(out["authority"], "COORDINATOR_IMPORT_ONLY_NO_PASS_NO_REUSE")
        cell = {"state": "PARCIAL", "closure_authorized": False}
        review = a.apply_uni_receipt_closure(cell, out["payload"])
        self.assertTrue(review["closure_authorized"])
        self.assertFalse(review["reuse_authorized"])
        self.assertFalse(review["certification_transfer"])
        self.assertFalse(review["current_live_verified_by_ci"])
        self.assertEqual(cell["state"], "IMPLEMENTADO")

    def test_negative_identity_and_integrity(self):
        cases = {
            "pull_request": Provider(run={"event": "pull_request"}),
            "other_branch": Provider(run={"head_branch": "main"}),
            "other_head": Provider(run={"head_sha": "1" * 40}),
            "failed": Provider(run={"conclusion": "failure"}),
            "no_artifact": Provider(artifacts=[]),
            "two_artifacts": None,
            "expired": None,
            "digest": None,
            "member": Provider(raw=archive(receipt(), "other.json")),
            "not_ancestor": Provider(ancestor=False),
        }
        p = Provider(); cases["two_artifacts"] = p; p.artifacts = p.artifacts * 2
        p = Provider(); cases["expired"] = p; p.artifacts[0]["expired"] = True
        p = Provider(); cases["digest"] = p; p.artifacts[0]["digest"] = "sha256:" + "0" * 64
        for name, p in cases.items():
            with self.subTest(name=name):
                out = self.run_import(p)
                self.assertEqual(out["status"], "REVIEW_REQUIRED")
                self.assertIsNone(out["payload"])

    def test_pending_run_is_not_success(self):
        out = self.run_import(Provider(run={"status": "in_progress", "conclusion": None}))
        self.assertEqual(out["status"], "CURRENT_RUN_PENDING")
        self.assertIsNone(out["payload"])

    def test_stale_or_changed_receipt_still_rejected_by_reader(self):
        old = receipt(); old["checkout"] = "a42069b0a64fe2e196cd56dda81408a28a6bf1f5"
        out = self.run_import(Provider(old))
        self.assertEqual(out["status"], "IMPORTED")
        self.assertFalse(a.reviewed_uni_receipt_closure(out["payload"])["closure_authorized"])
        bad = receipt(); bad["provenance"]["contracts"]["digest"] = "sha256:" + "1" * 64
        self.assertFalse(a.reviewed_uni_receipt_closure(bad)["closure_authorized"])


class RecordSuccessorTests(unittest.TestCase):
    def scoped(self, head, contract):
        tree = dict(a.UNI_STEM06_CURRENT["blobs"])
        cell = {"state": "PARCIAL", "head": head, "closure_authorized": False}
        return cell, a.apply_uni_base_closure(cell, 6, {"UNI": tree}, contract)

    def test_stem06_record_successor_keeps_scope(self):
        nxt = "c" * 40
        eq = {"verified": True, "baseline": HEAD, "head": nxt,
              "authority": "STEM01_RECORD_EQUIVALENCE_ONLY_NO_PASS_NO_REUSE"}
        cell, review = self.scoped(nxt, {"stem06_record_equivalence": eq})
        self.assertTrue(review["closure_authorized"])
        self.assertEqual(review["reviewed_checkout"], HEAD)
        self.assertEqual(review["record_equivalence"], eq)
        self.assertFalse(review["reuse_authorized"])
        from closure_vigence import native_record
        cell |= {"repository": a.REPOS["AP"], "stem": "STEM-06", "branch": "curriculum/mm110",
                 "scope": "Reconciliación de ramas", "missing_paths": []}
        self.assertIsNotNone(native_record(cell, "a" * 40, {"AP": "a" * 40, "UNI": nxt}))

    def test_stem06_successor_without_proof_fails_closed(self):
        nxt = "c" * 40
        for eq in (None, {"verified": False, "baseline": HEAD, "head": nxt,
                          "authority": "STEM01_RECORD_EQUIVALENCE_ONLY_NO_PASS_NO_REUSE"},
                   {"verified": True, "baseline": "1" * 40, "head": nxt,
                    "authority": "STEM01_RECORD_EQUIVALENCE_ONLY_NO_PASS_NO_REUSE"},
                   {"verified": True, "baseline": HEAD, "head": "d" * 40,
                    "authority": "STEM01_RECORD_EQUIVALENCE_ONLY_NO_PASS_NO_REUSE"}):
            with self.subTest(eq=eq):
                cell, review = self.scoped(nxt, {"stem06_record_equivalence": eq} if eq else None)
                self.assertFalse(review["closure_authorized"])
                self.assertNotEqual(cell["state"], "IMPLEMENTADO")

    def test_record_note_prefix_is_stem_mechanism_only(self):
        for ok in ("STEM-01 UNI corte", "STEM-05 UNI corte", "STEM-15 UNI corte"):
            self.assertIsNotNone(a.UNI_STEM_RECORD_NOTE.match(ok))
        for bad in ("STEM-16 UNI x", "STEM-00 UNI x", "STEM-05 ADM x", "MM-110 M10 x", "STEM-05UNI"):
            self.assertIsNone(a.UNI_STEM_RECORD_NOTE.match(bad))

    def test_reviewed_instrument_baselines_match_current_consumer(self):
        rows = a.UNI_BOUNDARY_OBSERVED
        self.assertEqual(rows["sistema-maestro/stem/uni_receipts.py"][1],
                         "0f50710f4a635f4ad6eec58ff500d50670b25daf")
        self.assertEqual(rows["sistema-maestro/stem/implementation_audit.py"][1],
                         "b94c4c388ee1aa84e2a73796fa5d02a0b971e22a")
        tree = {p: b for p, (_, b) in rows.items()}
        out = a.uni_dependency_boundary(tree, {}, HEAD, list(rows))
        self.assertEqual(out["unreviewed_changes"], [])
        tree["sistema-maestro/stem/uni_receipts.py"] = "5913c210f11594544efe9611882173557c86905c"
        out = a.uni_dependency_boundary(tree, {}, HEAD, list(rows))
        self.assertEqual(out["unreviewed_changes"], ["sistema-maestro/stem/uni_receipts.py"])
        self.assertFalse(out["reuse_authorized"])


if __name__ == "__main__":
    unittest.main()
