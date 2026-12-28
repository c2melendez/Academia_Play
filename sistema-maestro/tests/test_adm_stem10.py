import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stem"))
import implementation_audit as audit


class ImpactTests(unittest.TestCase):
    def test_inherits_reviewed_consumers_only_on_exact_revision(self):
        for member, pins in audit.ADM10_INPUTS.items():
            tree = {}
            for source in (audit.ADM01_INPUTS, audit.ADM02_SHARED, audit.ADM02_INPUTS,
                           audit.ADM03_INPUTS, audit.ADM04_INPUTS, audit.ADM05_INPUTS,
                           audit.ADM06_INPUTS, audit.ADM07_INPUTS, audit.adm_stem08.INPUTS,
                           audit.adm_stem09.INPUTS, audit.ADM10_INPUTS):
                tree.update(source[member])
            for n in range(1, 11):
                self.assertEqual(audit.adm_instrument_delta(member, n, tree), [])
            for path in pins:
                if path == audit.ADM_MATRIX:
                    self.assertFalse(audit.adm10_revision(member, "other"))
                else:
                    self.assertIn(path, audit.adm_instrument_delta(member, 10, tree | {path: "other"}))
            self.assertFalse(audit.adm10_revision(member, audit.adm_stem09.INPUTS[member][audit.ADM_MATRIX]))

    def observe(self, member, passed, log="", run=1):
        sha = "a" * 40
        proof = dict(checkout=sha, job_id=2, run_id=run, artifact_id=3, digest="sha256:" + "a"*64)
        pin = dict(head=sha, ci_run=1, job_id=2)
        native = dict(receipt=proof, decision="OBSERVED_NATIVE_M0", checkout=sha,
                      obligations=31 if member == "PLAY" else 7)
        sources = {p: b for p, b in audit.ADM10_INPUTS[member].items()
                   if p != audit.ADM_MATRIX and not p.startswith(".github/scripts/")}
        ref = dict(repository=audit.REPOS[member], source_blobs=sources, mechanism="STEM-10",
                   criteria_revision="7.11", reuse_authorized=False, publication_authorized=False, new_pass=0)
        return audit.adm10_observe(member, pin, native, ref, passed, None, lambda *_: log.encode())

    def test_sim_needs_every_control_and_the_bound_run(self):
        titles = set(audit.ADM10_SIM_TESTS)
        self.assertEqual(len(titles), 3)
        self.assertFalse(self.observe("SIM", titles)["reuse_authorized"])
        for title in titles:
            with self.assertRaises(ValueError):
                self.observe("SIM", titles - {title})
        with self.assertRaises(ValueError):
            self.observe("SIM", titles, run=8)

    def test_play_checks_exact_execution_and_checkout(self):
        steps = [dict(name=n, status="completed", conclusion="success") for n in (
            "Test early lint planning without dependencies",
            "Determine early lint scope before installing dependencies",
            "Reject source errors before expensive certification and browser jobs")]
        jobs = {"preflight": dict(id=4, steps=steps), "verificar": dict(id=2)}
        marker = "STEM-10: lineage, shared inputs and both lint failures verified\n"
        checkout = "git log -1 --format=%H\n" + "a"*40 + "\n"
        with patch.object(audit.adm_stem09, "jobs_for", return_value=jobs):
            self.assertEqual(self.observe("PLAY", set(), checkout + marker)["selector_job"], 4)
            for log in (checkout, checkout + marker*2, marker):
                with self.assertRaises(ValueError):
                    self.observe("PLAY", set(), log)
