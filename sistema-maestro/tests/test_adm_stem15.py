import sys
import unittest
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stem"))
import implementation_audit as audit
import adm_stem15 as reader

# Only the identity, digest and state of the reviewed pilot are needed.
RECORD = {'authority': 'STEM v2.2 / ADM v2.2',
 'branch': 'main',
 'continuity': 'SAC · WAIT ante escritor equivalente · verificar E1 del sucesor en el registro ADM',
 'date': '2026-12-28',
 'mechanism': 'STEM-15',
 'new_pass': 0,
 'observed_sha': 'ecb0b487658cda4a31d57408be214f7c40f1c500',
 'projection': {'advice': {'action': 'INVESTIGATE',
                           'after_sha': 'ecb0b487658cda4a31d57408be214f7c40f1c500',
                           'authority': 'DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH',
                           'before_sha': '50e00f41ccaf22308884a1b9bade9071d14fe5a7',
                           'cohort_sha256': 'b72bea8650b2c213c9ca8089335bf06cba3c39ef6a52ac5b995e39b1e5db813d',
                           'continue_independent': None,
                           'criterion': 'PASS_SEMANTIC',
                           'end': '2026-12-28T10:25:43.956964+00:00',
                           'evidence_ref': 'GitHub run 52259366952 at 2026-12-28T09:04:07.652669+00:00 -> 52271956299 '
                                           'at 2026-12-28T10:25:43.956964+00:00',
                           'line': 'ADM',
                           'repository': 'c2melendez/academia-paa-phuma',
                           'scope': 'MAT-ARIT-01',
                           'signals': ['STALLED'],
                           'start': '2026-12-28T09:04:07.652669+00:00'},
                'artifact': 18041015877,
                'binding': '52f3a77c9becb144c318a23b206dbbba3d7c2791943c83f25d39fe6d1b3c30a9',
                'digest': 'sha256:dda0c63143552e419f3a7860e7a983895ecca7a381d37928936ed7a739161134',
                'job': 161650896240,
                'mechanism': 'STEM-15',
                'revision': '7.11',
                'run': 52271956299,
                'timing': {'critical_path_s': None,
                           'failed_jobs': 0,
                           'job_union_s': 602,
                           'net_savings_s': None,
                           'queue_s': 3,
                           'runner_s': 669,
                           'skipped_jobs': 0,
                           'wall_s': 606},
                'window': {'accepted_count': 0,
                           'added': 0,
                           'after_sha': 'ecb0b487658cda4a31d57408be214f7c40f1c500',
                           'baseline': None,
                           'before_sha': '50e00f41ccaf22308884a1b9bade9071d14fe5a7',
                           'cohort_sha256': 'b72bea8650b2c213c9ca8089335bf06cba3c39ef6a52ac5b995e39b1e5db813d',
                           'comparable_windows': 7,
                           'coverage': 0.0,
                           'criterion': 'PASS_SEMANTIC',
                           'decision': 'DIAGNOSE',
                           'denominator': 18,
                           'end': '2026-12-28T10:25:43.956964+00:00',
                           'evidence_ref': 'GitHub run 52259366952 at 2026-12-28T09:04:07.652669+00:00 -> 52271956299 '
                                           'at 2026-12-28T10:25:43.956964+00:00',
                           'history_boundary': 'START_OF_HISTORY',
                           'line': 'ADM',
                           'net': 0,
                           'rate_active': None,
                           'rate_basis': 'rate_wall',
                           'rate_wall': 0.0,
                           'remaining_in_cohort': 18,
                           'repository': 'c2melendez/academia-paa-phuma',
                           'revoked': 0,
                           'scope': 'MAT-ARIT-01',
                           'signals': ['STALLED'],
                           'start': '2026-12-28T09:04:07.652669+00:00',
                           'wall_hours': 1.3600845263888888}},
 'repository': 'c2melendez/academia-paa-phuma',
 'source_blobs': {'.github/workflows/deploy.yml': 'f1661c3bcb7da8ef8d057b3ad70bec8eded31a79',
                  'qa/certification/current-continuity-cursor.mjs': 'c9f4cb22e3e090450765f3dbbd3be7a833e882f2',
                  'qa/certification/macro-coverage.mjs': '864fa5d8cbcd796dc9fa84b373d7c31c141687a8',
                  'scripts/phuma-pair-baseline.mjs': 'b8fb96fe8fecfde1bc435b0a13d899d2f7326083',
                  'tests/phuma-pair-certification.test.js': '3d64a0f8b6abc963f03d95ab2cc35e1ea1490f94'}}
ROWS = [('matematicas-v2-avanzado-0', 'fca8c514ef4774fbc5f60e8573213a766a1f0168fc1f0e3b8c64b45134082d42', 'REVIEW'),
 ('matematicas-v2-avanzado-15', '92b423f1c5a763c68eaa770fd322b8fe67dcf3287de4ad24e56680b3271de74b', 'REVIEW'),
 ('matematicas-v2-avanzado-30', '710daafdb918ab1e34ef175055426de4f75b36b84b9958772e39cd3bb89eb4ba', 'REVIEW'),
 ('matematicas-v2-avanzado-45', 'd75d744ea44cbbf17e33aebd7c0cef7cba7bcb1015ffa45ad17f930b7e788654', 'REVIEW'),
 ('matematicas-v2-avanzado-60', 'aabac732b225de8618049cb1d7c164252ffe97e36a1c58bc8306cc836568ee55', 'REVIEW'),
 ('matematicas-v2-avanzado-75', '7c03a2c293e63badb34a4ed0125c7baec8c87db99599ba7e466e99476dae5696', 'REVIEW'),
 ('matematicas-v2-basico-0', 'a7e353ec2e8df5806fec5dd91d844dc0b91814f4029eddfdc2e9aa7e9c072019', 'REVIEW'),
 ('matematicas-v2-basico-15', 'dc782dd0c5a3824e2aecf013671ec6e9555a9892b6d6a742ab71e0f34b34a647', 'REVIEW'),
 ('matematicas-v2-basico-30', 'f60d04bf7f5387755e60286fe5ca31199db37149c375251d9ad2bbebba271787', 'REVIEW'),
 ('matematicas-v2-basico-45', 'fc36b7d4f2d7af35d8aae1623eca0a5406d48a027be0864878aa4bf8edd72c56', 'REVIEW'),
 ('matematicas-v2-basico-60', '97d1bb268f6b0d857a01536bf6e57eaeeaa3c211a44f3958ec14ec6b2b2d1a26', 'REVIEW'),
 ('matematicas-v2-basico-75', 'fa7f5d718c82a9fd671820122191be2a6572199f1d4a37a3ec4bff493046f426', 'REVIEW'),
 ('matematicas-v2-intermedio-0', '85398cb1ddb411433fe66dc850f5744b4f17abd8f47d65ddaefb8b8c237ef1fe', 'REVIEW'),
 ('matematicas-v2-intermedio-15', '53f492b94f0ddebad08e1b20da3340e25dc35ff9c7f69925ff69a6c1d28f1815', 'REVIEW'),
 ('matematicas-v2-intermedio-30', '0de9381b0defa076f0c09c2392e97f601a7650512ef206aab4ec112c7a287b73', 'REVIEW'),
 ('matematicas-v2-intermedio-45', '537a1641a737a8866bf3460758514eb4c7159eb0f06664a6145d83e624075025', 'REVIEW'),
 ('matematicas-v2-intermedio-60', '799fb98f5672bfda74a339e094dca9d7a49eddbe009c89006c76332378b571b2', 'REVIEW'),
 ('matematicas-v2-intermedio-75', 'bd402fc85859754ee757be0a56a3a6d08b505728e8879df44257ab6b3a794eb8', 'REVIEW')]
SELECTION = {'action': 'INVESTIGATE',
 'active_hours': None,
 'advice': 'INVESTIGATE',
 'authority': 'DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH',
 'checkout': '556a09e0976fbd49c1971cde8d6620bf760bac5b',
 'cohort': 'b72bea8650b2c213c9ca8089335bf06cba3c39ef6a52ac5b995e39b1e5db813d',
 'decision': 'DIAGNOSE',
 'ids': ['matematicas-v2-avanzado-0',
         'matematicas-v2-avanzado-15',
         'matematicas-v2-avanzado-30',
         'matematicas-v2-avanzado-45',
         'matematicas-v2-avanzado-60',
         'matematicas-v2-avanzado-75',
         'matematicas-v2-basico-0',
         'matematicas-v2-basico-15',
         'matematicas-v2-basico-30',
         'matematicas-v2-basico-45',
         'matematicas-v2-basico-60',
         'matematicas-v2-basico-75',
         'matematicas-v2-intermedio-0',
         'matematicas-v2-intermedio-15',
         'matematicas-v2-intermedio-30',
         'matematicas-v2-intermedio-45',
         'matematicas-v2-intermedio-60',
         'matematicas-v2-intermedio-75'],
 'measurement': 'MEASURE_AND_CONTINUE',
 'new_pass': 0,
 'savings_seconds': None,
 'scope': 'MAT-ARIT-01',
 'signals': ['STALLED'],
 'source_run': 52271956299,
 'through': 'ecb0b487658cda4a31d57408be214f7c40f1c500'}


class SacReview(unittest.TestCase):
    def test_inputs_and_compatibility(self):
        for member in reader.INPUTS:
            tree = {}
            for pins in (audit.ADM01_INPUTS, audit.ADM02_SHARED, audit.ADM02_INPUTS,
                         audit.ADM03_INPUTS, audit.ADM04_INPUTS, audit.ADM05_INPUTS,
                         audit.ADM06_INPUTS, audit.ADM07_INPUTS, audit.adm_stem08.INPUTS,
                         audit.adm_stem09.INPUTS, audit.ADM10_INPUTS, audit.ADM11_INPUTS,
                         audit.ADM12_INPUTS, audit.ADM13_INPUTS, audit.ADM09_STRICT, audit.ADM14_INPUTS):
                tree.update(pins[member])
            self.assertFalse(reader.revision(member, tree[reader.MATRIX]))
            tree.update(reader.INPUTS[member])
            for n in range(1, 16):
                self.assertEqual(audit.adm_instrument_delta(member, n, tree), [], (member, n))
            for path in reader.INPUTS[member]:
                if path != reader.MATRIX:
                    self.assertIn(path, audit.adm_instrument_delta(member, 15, tree | {path: "bad"}))

    def test_stalled_scope_and_mutations(self):
        sha = SELECTION["checkout"]
        native = dict(stem15=SELECTION, continuity_attempt=dict(checkout=sha, writers={}),
                      stem05=dict(checkout=sha, revision="7.11", decision="REVIEW_FULL_NATIVE_SCOPE",
                                  dispatch_authorized=False, reuse_authorized=False),
                      entries=[dict(area="matematicas", topic="Aritmética", subtopic="Operaciones",
                                    id=i, content_hash=h, semantic_status=s) for i, h, s in ROWS])
        observed = reader.review("SIM", native, sha, RECORD)
        self.assertEqual(observed["action"], "INVESTIGATE")
        self.assertEqual(len(observed["ids"]), 18)
        self.assertFalse(observed["dispatch_authorized"])
        for key, value in (("action", "CONTINUE"), ("signals", []), ("active_hours", 1),
                           ("new_pass", 1), ("ids", SELECTION["ids"][1:]), ("checkout", "0"*40)):
            with self.assertRaises(ValueError):
                reader.review("SIM", native | {"stem15": SELECTION | {key: value}}, sha, RECORD)
        bad = deepcopy(native)
        bad["entries"][0]["content_hash"] = "0"*64
        with self.assertRaises(ValueError):
            reader.review("SIM", bad, sha, RECORD)
        with self.assertRaises(ValueError):
            reader.review("SIM", native, sha, RECORD | {"observed_sha": sha})
        with self.assertRaises(ValueError):
            reader.review("PLAY", native, sha, RECORD)
        busy = deepcopy(native)
        busy["continuity_attempt"]["writers"]["id:" + ROWS[0][0]] = "existing"
        with self.assertRaises(ValueError):
            reader.review("SIM", busy, sha, RECORD)

    def test_diagnostic_scope_preserves_served_identity(self):
        for m, sha in reader.PUBLISHED.items():
            after = {k: ("100644", "blob", reader.INPUTS[m][k]) for k in reader.DELTA[m]}
            after["qa/stem/STEM-15.md"] = ("100644", "blob", reader.SHEETS[m])
            if m == "PLAY":
                after["qa/stem/Auditoria-STEM-UNI-ADM-SCI.html"] = ("100644", "blob", "b"*40)
            before = {p: ("100644", "blob", "a"*40) for p in after}
            before["src/app.js"] = after["src/app.js"] = ("100644", "blob", "c"*40)
            self.assertIn(reader.MATRIX, reader.diagnostic_delta(m, sha, before, after))
            for path in ("src/app.js", reader.MATRIX, reader.DELTA[m][0]):
                with self.assertRaises(ValueError):
                    reader.diagnostic_delta(m, sha, before, after | {path: ("100644", "blob", "d"*40)})
            with self.assertRaises(ValueError):
                reader.diagnostic_delta(m, "d"*40, before, after)
