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

HEAD = "3cfbe3ff85795bfda1677f3506905eeaa901b604"
WF = ".github/workflows/academia-play-contracts.yml"


def dependency_map(checkout, baseline):
    ref={"path":"sistema-maestro/scripts/mm110_closure_inventory.py",
         "sha256":"a"*64,"git_blob_sha":"b"*40}
    families=[]
    for i in range(1,68):
        objective=f"mm110-f{i:02d}"
        module=f"M{i//7}"
        route=f"mm110-f{i:02d}-route"
        refs={
            "contract":{"objective_id":objective,"module_id":module,"activity_id":f"A{i}",
                        "route_id":route,"objective_contract_sha256":"c"*64,
                        "module_contract_sha256":"d"*64,"trace_contract_sha256":"e"*64,
                        "activity_contract_sha256":"f"*64,"route_contract_sha256":"1"*64,
                        "acceptance_test_ids":[f"test-{objective}"],"implementation_files":[ref]},
            "oracle":{"oracle_id":f"O{i}","diagnostic_oracle_id":f"DO{i}",
                      "oracle_contract_sha256":"2"*64,"diagnostic_oracle_contract_sha256":"3"*64,
                      "files":[ref],"independent_test_files":[]},
            "fixtures":{"fixture_ids":[f"FX{i}"],"scenario_ids":[f"S{i}"],"item_ids":[],
                        "acceptance_test_ids":[f"test-{objective}"],"files":[ref]},
            "components":{"component_ids":[f"C{i}"],"files":[ref]},
            "route":{"route_id":route,"route_path":f"/m{i//7}","files":[ref]},
            "design":{"design_reference_sha256":"4"*64,"files":[ref]},
            "lab":{"family_sha256":"5"*64,"scenario_ids":[f"S{i}"],
                   "analytical_modules":[ref],"analytical_oracle_files":[ref],
                   "applicability":{"course_oracle_id":f"CO{i}","formative_oracle":"lab.exact/check",
                                    "scenario_test":f"test_lab_{i}","status":"REVIEW_REQUIRED",
                                    "external_lab":"NOT_PROPOSED","certification_transfer":False}},
            "math_adapter":{"files":[],"equivalence_test_files":[],"oracle_files":[ref],
                            "oracle_equivalence_test_files":[ref],"receipt_projection_files":[ref],
                            "receipt_projection_test_files":[ref],"scope_files":[],
                            "projection_function":"mm110_acceptance_receipts.project_amsmath"},
            "probe":{"group_sha256":"6"*64},
            "support":{"support_links":[]},
            "guide":{"supplements_sha256":"7"*64},
            "source":{"source_refs":[f"SRC{i}"],"source_refs_sha256":"8"*64},
            "prerequisites":{"prerequisite_ids":[],"module_dependencies":[],"module_objective_ids":[objective]}}
        families.append({"family":f"F{i:02d}","objective_id":objective,"module_id":module,
                         "prerequisite_ids":[],"module_dependencies":[],"module_objective_ids":[objective],
                         "fingerprint_sha256":f"{i:064x}",
                         "suite_fingerprints":{"contracts":f"{i+100:064x}","browser":f"{i+200:064x}"},
                         "suite_environment_fingerprints":{"contracts":"9"*64,"browser":"a"*64},
                         "dependency_refs":refs,"complete":True,"missing":[]})
    return {"schema":"stem-05-dependency-fingerprint/v2",
            "aggregation":"SUITE_SPECIFIC_TYPED_DEPENDENCIES_V2",
            "authority":"DEPENDENCY_FINGERPRINT_DIAGNOSTIC_ONLY_NO_PASS",
            "graph_complete":True,
            "baseline":{"last_verified_checkpoint_sha":baseline},
            "head":{"checkout_sha":checkout},
            "candidate":{"checkout_sha":checkout},
            "suite_environments":{"contracts":{"python_version":"3.12","runner_os":"Linux"},
                                  "browser":{"python_version":"3.12","runner_os":"Linux"}},
            "suite_shared_fingerprints":{"contracts":"b"*64,"browser":"c"*64},
            "shared_fingerprint_sha256":"d"*64,
            "shared_dependencies":[ref],
            "families":families,
            "comparison":{"complete":False,"status":"FIRST_NATIVE_TRACKED_BASELINE","family_impacts":[]}}


def receipt():
    r = a.UNI_RECEIPT_REVIEW
    return {"status": "OBSERVED", "authority": "DIAGNOSTIC_ONLY_NO_PASS",
            "selection": "PINNED_PRIOR_VERIFIED_CHECKPOINT", "checkout": r["checkout"],
            "schema_version": "stem-uni-receipts/v2",
            "raw_receipt_schemas": {"baseline": "mm110-suite-receipt/v2", "head": "mm110-suite-receipt/v2"},
            "dependency_fingerprints": dependency_map(r["checkout"], r["checkout"]),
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
        if path.startswith("actions/runs/7/"):
            return {"total_count": len(self.artifacts), "artifacts": self.artifacts}
        if path.startswith("actions/"):
            return self.provider.get(path) if hasattr(self, "provider") else {}
        if path.startswith("compare/"):
            base = path.split("/", 1)[1].split("...")[0]
            return {"status": "ahead" if self.ancestor else "diverged",
                    "merge_base_commit": {"sha": base if self.ancestor else "0" * 40}}
        raise AssertionError(path)

    def get_bytes(self, repo, path):
        assert path == "actions/artifacts/9/zip"
        return self.raw


class ProvenanceRuns:
    """Provider view of the receipt's own contract and browser runs."""
    PATHS = {"contracts": (WF, "mm110-contract-receipt"),
             "browser": (".github/workflows/f01-browser.yml", "mm110-browser-receipt")}

    def __init__(self, payload, **override):
        self.data = {}
        for kind, p in payload["provenance"].items():
            path, name = self.PATHS[kind]
            run = {"id": p["run_id"], "path": path, "event": "push", "head_branch": "curriculum/mm110",
                   "head_sha": payload["checkout"], "status": "completed", "conclusion": "success",
                   "run_attempt": p["attempt"]} | override.get(kind + "_run", {})
            job = {"run_id": p["run_id"], "head_sha": payload["checkout"], "conclusion": "success",
                   "run_attempt": p["attempt"]} | override.get(kind + "_job", {})
            art = {"id": p["artifact_id"], "name": name, "digest": p["digest"]} | override.get(kind + "_art", {})
            self.data[f"actions/runs/{p['run_id']}"] = run
            self.data[f"actions/jobs/{p['job_id']}"] = job
            self.data[f"actions/runs/{p['run_id']}/artifacts?per_page=100"] = {"artifacts": [art]}

    def get(self, path):
        return self.data[path]


def moved_receipt():
    """A later checkpoint chosen by the consumer, not the reviewed pin."""
    r = receipt()
    r["checkout"] = HEAD; r["lab"]["checkout"] = HEAD
    dependency=r["dependency_fingerprints"]
    dependency["head"]["checkout_sha"]=HEAD
    dependency["candidate"]["checkout_sha"]=HEAD
    dependency["comparison"]={"complete":True,"status":"COMPLETE","family_impacts":[]}
    r["provenance"] = {"contracts": {"run_id": 52907050737, "attempt": 1, "job_id": 163795263393,
                                     "artifact_id": 18306306842, "digest": "sha256:" + "a" * 64,
                                     "tests_run": 1349},
                       "browser": {"run_id": 52907050735, "attempt": 1, "job_id": 163795263532,
                                   "artifact_id": 18305768741, "digest": "sha256:" + "b" * 64,
                                   "tests_run": 324}}
    return r


class LiveProvenanceTests(unittest.TestCase):
    def run_import(self, payload, **override):
        p = Provider(payload)
        p.provider = ProvenanceRuns(payload, **override)
        return a.import_consumer_uni_receipt(p.get, p.get_bytes, HEAD, p.page())

    def test_moved_checkpoint_accepted_only_with_live_provenance(self):
        r = moved_receipt()
        self.assertFalse(a.reviewed_uni_receipt_closure(r)["closure_authorized"])
        out = self.run_import(r)
        self.assertTrue(out["provenance_verification"]["verified"])
        cell = {"state": "PARCIAL", "closure_authorized": False}
        review = a.apply_uni_receipt_closure(cell, out["payload"], out["provenance_verification"])
        self.assertTrue(review["closure_authorized"])
        self.assertEqual(review["provenance_source"], "LIVE_PROVIDER_READ")
        self.assertFalse(review["reuse_authorized"])
        self.assertEqual(cell["state"], "IMPLEMENTADO")

    def test_live_provenance_negatives(self):
        cases = {"run_head": {"contracts_run": {"head_sha": "1" * 40}},
                 "run_branch": {"browser_run": {"head_branch": "main"}},
                 "run_event": {"contracts_run": {"event": "workflow_dispatch"}},
                 "run_failed": {"browser_run": {"conclusion": "failure"}},
                 "run_workflow": {"contracts_run": {"path": ".github/workflows/other.yml"}},
                 "attempt": {"contracts_run": {"run_attempt": 2}},
                 "job_run": {"browser_job": {"run_id": 1}},
                 "job_failed": {"contracts_job": {"conclusion": "failure"}},
                 "art_digest": {"browser_art": {"digest": "sha256:" + "0" * 64}},
                 "art_name": {"contracts_art": {"name": "other"}}}
        for name, override in cases.items():
            with self.subTest(name=name):
                out = self.run_import(moved_receipt(), **override)
                live = out["provenance_verification"]
                self.assertFalse(live["verified"])
                self.assertFalse(a.reviewed_uni_receipt_closure(out["payload"], live)["closure_authorized"])

    def test_live_read_does_not_relax_blob_pins_or_mismatched_payload(self):
        r = moved_receipt(); r["manifest_blob"] = "0" * 40
        out = self.run_import(r)
        self.assertFalse(a.reviewed_uni_receipt_closure(out["payload"], out["provenance_verification"])["closure_authorized"])
        r = moved_receipt()
        out = self.run_import(r)
        other = json.loads(json.dumps(out["payload"])); other["provenance"]["browser"]["tests_run"] = 1
        self.assertFalse(a.reviewed_uni_receipt_closure(other, out["provenance_verification"])["closure_authorized"])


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
        for ok in ("STEM-01 UNI corte", "STEM-05 UNI corte", "STEM-15 UNI corte",
                   "Corte STEM UNI curricular"):
            self.assertIsNotNone(a.UNI_STEM_RECORD_NOTE.match(ok))
        for bad in ("STEM-16 UNI x", "STEM-00 UNI x", "STEM-05 ADM x", "MM-110 M10 x", "STEM-05UNI",
                    "Corte STEM ADM x", "Corte STEM UNIx", "corte STEM UNI x"):
            self.assertIsNone(a.UNI_STEM_RECORD_NOTE.match(bad))

    def test_reviewed_instrument_baselines_match_current_consumer(self):
        rows = a.UNI_BOUNDARY_OBSERVED
        self.assertEqual(rows["sistema-maestro/stem/uni_receipts.py"][1],
                         "0f50710f4a635f4ad6eec58ff500d50670b25daf")
        self.assertEqual(rows["sistema-maestro/stem/implementation_audit.py"][1],
                         "ccfe3afb68a2d9ce09ed9131c609727ece24a2ba")
        tree = {p: b for p, (_, b) in rows.items()}
        out = a.uni_dependency_boundary(tree, {}, HEAD, list(rows))
        self.assertEqual(out["unreviewed_changes"], [])
        tree["sistema-maestro/stem/uni_receipts.py"] = "5913c210f11594544efe9611882173557c86905c"
        out = a.uni_dependency_boundary(tree, {}, HEAD, list(rows))
        self.assertEqual(out["unreviewed_changes"], ["sistema-maestro/stem/uni_receipts.py"])
        self.assertFalse(out["reuse_authorized"])


if __name__ == "__main__":
    unittest.main()
