"""Provider-binding negatives for UNI receipt observation; synthetic, no PASS."""
import hashlib
import io
import json
import sys
import unittest
import zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "stem"))
from uni_receipts import observe_receipt, REPO, BRANCH, SPECS

class UniReceiptTests(unittest.TestCase):
    def fixture(self):
        sha = "a"*40
        path, name, test, upload, artifact = SPECS["browser"]
        receipt = {"checkout": sha, "suite": "browser", "tests_run": 1}
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w") as z:
            z.writestr(artifact+".json", json.dumps(receipt))
        raw = out.getvalue()
        digest = "sha256:"+hashlib.sha256(raw).hexdigest()
        run = {"id": 10, "head_sha": sha, "head_branch": BRANCH, "event": "push",
               "path": path, "repository": {"full_name": REPO}, "head_repository": {"full_name": REPO},
               "status": "completed", "conclusion": "success", "run_attempt": 2}
        job = {"id": 20, "name": name, "status": "completed", "conclusion": "success",
               "steps": [{"name": s, "conclusion": "success"} for s in (test, upload)]}
        a = {"id": 30, "name": artifact, "expired": False, "digest": digest,
             "workflow_run": {"id": 10, "head_sha": sha, "head_branch": BRANCH}}
        data = {"actions/runs/10": run, "actions/runs/10/attempts/2/jobs?per_page=100": {"total_count": 1, "jobs": [job]},
                "actions/runs/10/artifacts?per_page=100": {"total_count": 1, "artifacts": [a]}}
        log = f"Artifact {artifact}.zip successfully finalized. Artifact ID 30\nSHA256 digest of uploaded artifact zip is {digest[7:]}".encode()
        binary = {"actions/jobs/20/logs": log, "actions/artifacts/30/zip": raw}
        return sha, run, job, a, data, binary

    def test_exact_push_and_attempt_bound_artifact(self):
        sha, _, _, _, data, binary = self.fixture()
        receipt, meta = observe_receipt("browser", sha, 10, lambda r,p:data[p], lambda r,p:binary[p])
        self.assertEqual(sha, receipt["checkout"])
        self.assertEqual(2, meta["attempt"])
        self.assertEqual(30, meta["artifact_id"])

    def test_reject_wrong_run_step_artifact_and_digest(self):
        for mutate in (
            lambda run,job,a,d,b: run.update(event="pull_request"),
            lambda run,job,a,d,b: run.update(head_sha="b"*40),
            lambda run,job,a,d,b: job["steps"][0].update(conclusion="skipped"),
            lambda run,job,a,d,b: a["workflow_run"].update(head_sha="b"*40),
            lambda run,job,a,d,b: a.update(expired=True),
            lambda run,job,a,d,b: b.update({"actions/jobs/20/logs": b"unrelated log"}),
            lambda run,job,a,d,b: b.update({"actions/artifacts/30/zip": b"tampered"}),
            lambda run,job,a,d,b: d["actions/runs/10/artifacts?per_page=100"].update(total_count=2),
        ):
            sha, run, job, a, data, binary = self.fixture()
            mutate(run,job,a,data,binary)
            with self.assertRaises(ValueError):
                observe_receipt("browser", sha, 10, lambda r,p:data[p], lambda r,p:binary[p])
