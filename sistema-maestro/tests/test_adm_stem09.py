import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stem"))
import implementation_audit as audit
import adm_stem09 as reader
from closure_vigence import digest


class StageTests(unittest.TestCase):
    def test_previous_and_current_sources(self):
        for member in reader.INPUTS:
            tree = {}
            for source in (audit.ADM01_INPUTS, audit.ADM02_SHARED, audit.ADM02_INPUTS,
                           audit.ADM03_INPUTS, audit.ADM04_INPUTS, audit.ADM05_INPUTS,
                           audit.ADM06_INPUTS, audit.ADM07_INPUTS, audit.adm_stem08.INPUTS, reader.INPUTS):
                tree.update(source[member])
            for n in range(1, 10):
                self.assertEqual(audit.adm_instrument_delta(member, n, tree), [])
            for path in reader.INPUTS[member]:
                if path == reader.MATRIX:
                    self.assertFalse(reader.revision(member, "bad"))
                else:
                    self.assertIn(path, audit.adm_instrument_delta(member, 9, tree | {path: "bad"}))

    def test_paa_rejects_changed_or_duplicated_tests_and_skips(self):
        tests = ["case" + str(i) + (" # SKIP" if i <= 5 else "") for i in range(1, 538)]
        log = "> node --test tests/*.test.js\n" + "\n".join(
            f"ok {i} - {t}" for i, t in enumerate(tests, 1))
        log += "\n# tests 537\n# pass 532\n# skipped 5\n# fail 0\n# cancelled 0\n# todo 0"
        with patch.dict(reader.TAP, {"validate": (digest(sorted(tests)), 5)}):
            self.assertEqual(reader.suite(log, "validate")["omitted"], 5)
            for bad in (log + "\n" + log, log.replace("case7\n", "case7 # SKIP\n"),
                        log.replace("case7\n", "case8\n"), log.replace("# fail 0", "# fail 1")):
                self.assertRaises(ValueError, reader.suite, bad, "validate")

    def setUp(self):
        self.repo = audit.REPOS["PLAY"]
        self.sha = "a" * 40
        self.pin = dict(head=self.sha, ci_run=10, job_id=2, pages_run=11)
        self.ref = dict(repository=self.repo, reuse_authorized=False, m0_contract="contract")
        proof = dict(checkout=self.sha, run_id=10, job_id=2, artifact_id=80, digest="sha256:" + "b"*64)
        self.native = dict(receipt=proof, contract="contract", decision="OBSERVED_NATIVE_M0",
                           checkout=self.sha, obligations=31, actual_executions=29)
        def job(n, name, run):
            return dict(id=n, name=name, run_id=run, head_sha=self.sha, run_attempt=1,
                        status="completed", conclusion="success", steps=[])
        self.ci = [job(1, "preflight", 10), job(2, "verificar", 10),
                   job(3, "M4 - navegadores reales y privacidad de solicitudes", 10)]
        self.pages = [job(4, "build", 11), job(5, "deploy", 11)]
        for title in ("Verificar revisión exacta y CI de main", "Compilación nativa previa (regenera todas las rutas)",
                      "Compilación estática aislada", "Preparar únicamente salida cliente",
                      "Prueba navegador sin servidor de aplicación", "Preparar artefacto Pages"):
            self.pages[0]["steps"].append(dict(name=title, status="completed", conclusion="success"))
        self.pages[1]["steps"].append(dict(name="Verificar SHA servido por GitHub Pages",
                                           status="completed", conclusion="success"))
        self.public = dict(current_live_verified=True, checkout=self.sha, run_id=10, pages_run=11,
                           pages_attempt=1, deploy_job=5)
        self.line = "CI_EXACTO_RECIBO " + json.dumps(dict(
            repository=self.repo, workflow="ci.yml", checkout=self.sha, run=10, attempt=1,
            jobs={"required": [dict(name=j["name"], id=j["id"]) for j in self.ci]}))
        self.log = "PAGES_PUBLICATION_REQUIRED=true\n" + self.line

        self.bound = dict(checkout=self.sha, run=10, attempt=1, job=2, artifact=80,
                          digest=proof["digest"], elapsed_ms=100)
        coverage = dict(integrity="PASS", closure_ready=True, executed_pass=29, shared_obligations=2,
                        not_run=0, fail=0, missing=[], problems=[], **{"pass": 31})
        self.log += "\nSTEM-09 M0 verificar " + json.dumps(self.bound | coverage)

    def test_consumer_identity_and_duplicate_gate(self):
        proof = self.native["receipt"]
        row = self.bound | dict(tests=537, producer_tests_ms=30170)
        line = "STEM-09 M0 validate " + json.dumps(row)
        self.assertEqual(reader.consumption([line], False, proof), row)
        for bad in ([], [line, line], [line, "> node --test tests/*.test.js"], [line, "ok 1 - repeated"]):
            self.assertRaises(ValueError, reader.consumption, bad, False, proof)
        for key in row:
            altered = "STEM-09 M0 validate " + json.dumps(row | {key: None})
            self.assertRaises(ValueError, reader.consumption, [altered], False, proof)
        self.assertRaises(ValueError, reader.consumption, [line], True, proof)

    def read(self):
        def get(repo, path):
            jobs = self.pages if "/11/" in path else self.ci
            return dict(jobs=jobs, total_count=len(jobs))
        return reader.observe("PLAY", self.repo, self.pin, self.native, self.ref, "", get,
                              lambda *_: self.log.encode(), self.public)

    def test_release_requires_matching_served_marker(self):
        self.assertTrue(self.read()["live_verified"])
        self.public["checkout"] = "c"*40
        self.assertRaises(ValueError, self.read)

    def test_skipped_release_is_not_publication(self):
        self.pages[1]["conclusion"] = self.pages[0]["steps"][-1]["conclusion"] = "skipped"
        self.log = self.log.replace("=true", "=false")
        self.assertFalse(self.read()["live_verified"])

    def test_consume_once(self):
        self.log += "\n" + self.line
        self.assertRaises(ValueError, self.read)

    def test_stage_drift(self):
        for target, key, value in [(self.pages[0], "run_attempt", 2), (self.ci[1], "head_sha", "b"*40),
                                   (self.native["receipt"], "digest", ""), (self.native["receipt"], "artifact_id", 0),
                                   (self.native, "contract", "other"), (self.ci[2], "conclusion", "failure"),
                                   (self.pages[0]["steps"][4], "conclusion", "skipped")]:
            with patch.dict(target, {key: value}):
                self.assertRaises(ValueError, self.read)
