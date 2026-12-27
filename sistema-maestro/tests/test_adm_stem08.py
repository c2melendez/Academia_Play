import sys
import unittest
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stem"))
import implementation_audit as audit
import adm_stem08 as reader

PRODUCTIVITY = {'PLAY': {'authority': 'PRODUCTIVITY_OBSERVATION_ONLY_NO_PASS',
          'status': 'MEASURE',
          'windows_observed': 0,
          'net_semantic_pass': None,
          'integrated': None,
          'published': None,
          'eligible_to_published': None,
          'consecutive_windows_without_advance': None,
          'intervention_required': None,
          'new_pass': 0,
          'cell_games': {'action': 'COMPLETE_COHORT',
                         'scope': 'NATURALES-01/JUEGOS',
                         'published': 450,
                         'eligible_to_published': 1,
                         'authority': 'OBSERVATION_ONLY_NO_DISPATCH',
                         'new_pass': 0,
                         'observed_checkout': '88be4425ffe5200e6318b811116b27861827d6e6',
                         'live_verified_now': False,
                         'signals': [],
                         'windows_observed': 3,
                         'historical_through': '88be4425ffe5200e6318b811116b27861827d6e6',
                         'net_semantic_pass': 0,
                         'revoked': 0,
                         'integrated': 450,
                         'denominator': 450,
                         'active_hours': None,
                         'wall_hours': 0.15833333333333333}},
 'SIM': {'authority': 'PRODUCTIVITY_OBSERVATION_ONLY_NO_PASS',
         'status': 'MEASURE',
         'windows_observed': 0,
         'net_semantic_pass': None,
         'integrated': None,
         'published': None,
         'eligible_to_published': None,
         'consecutive_windows_without_advance': None,
         'intervention_required': None,
         'new_pass': 0,
         'cell_sim': {'action': 'REVIEW_CURRENT_PAGES',
                      'scope': 'NATURALES-01/SIM',
                      'published': 18,
                      'eligible_to_published': 1,
                      'authority': 'OBSERVATION_ONLY_NO_DISPATCH',
                      'new_pass': 0,
                      'next': 'PRESERVE_HISTORICAL_PAGES_OBSERVATION',
                      'partial_build': {'action': 'DIAGNOSE',
                                        'scope': 'NATURALES-01/SIM',
                                        'published': None,
                                        'eligible_to_published': None,
                                        'authority': 'OBSERVATION_ONLY_NO_DISPATCH',
                                        'new_pass': 0,
                                        'signals': ['STALLED'],
                                        'windows_observed': 2,
                                        'historical_through': '0b15897cd5786ec9cd64f305f7a913089180d5a1',
                                        'net_semantic_pass': 0,
                                        'revoked': 0,
                                        'integrated': 12,
                                        'denominator': 18,
                                        'active_hours': None,
                                        'wall_hours': 0.4697222222222222,
                                        'next': 'RECONCILE_PARTIAL_BUILD_WITH_PAGES',
                                        'partial_build_held_ids': ['adm-simulacro-celula-avanzado-003',
                                                                   'adm-simulacro-celula-basico-002',
                                                                   'adm-simulacro-celula-basico-003',
                                                                   'adm-simulacro-celula-basico-004',
                                                                   'adm-simulacro-celula-intermedio-001',
                                                                   'adm-simulacro-celula-intermedio-005']},
                      'observed_checkout': '0b15897cd5786ec9cd64f305f7a913089180d5a1',
                      'windows_observed': 2,
                      'integrated': 18,
                      'eligible': 18,
                      'denominator': 18,
                      'net_semantic_pass': 0,
                      'live_verified_now': False,
                      'active_hours': None,
                      'wall_hours': 1.8622222222222222,
                      'published_cohort_action': 'COMPLETE_COHORT',
                      'revoked': 0}}}

REFERENCES = {'PLAY': {'date': '2026-12-27',
          'project': 'ADM',
          'repository': 'c2melendez/desafio-gramatical',
          'branch': 'main',
          'authority': 'PRODUCTIVITY_OBSERVATION_ONLY_NO_PASS',
          'mandate': 'ADM/STEM v2.2 · Academia_Play 824397ee',
          'reference': {'checkout': 'd88b155b50e27532fac59c2163f2265368f4b39b',
                        'run': 52171715439,
                        'job': 161328276920,
                        'attempt': 1,
                        'artifact': 18000623069,
                        'sha256': 'bcd749ad85589cc28bf5e99dc0a71987d1a5806d221558698be7193f0663993e'},
          'source_blobs': {'.github/scripts/implementation_audit.py': 'd954556c12a5ec7a612114a93889aa316d624fc0',
                           '.github/scripts/test_implementation_audit.py': 'e3cc91e10909459a22e63fdd1343250a77040e25',
                           '.github/workflows/ci.yml': '1e72cab4f95179f7b9e89c27fb13458e2e293a95',
                           'qa/certification/batch-state.json': '45b55cc310e1f21f3121f22c5fb89a2dbfb3d5dd',
                           'qa/certification/rdg/continuity-v242.json': '3e571d86470957b40647e37a168f014a60ee10db',
                           'qa/certification/rdg/criterion-impact.mjs': '6e2f397753f422a3062496b74be2df94fb57a181',
                           'qa/certification/rdg/incremental-index.mjs': '00c38a849007f717f37bc7d2cd378870edbd9f6d',
                           'qa/certification/rdg/test-incremental-index.mjs': '7736634ee33364284273142840fd9be070676ef4',
                           'scripts/policy_sentinel.py': '337e38d89057225c6be5aa5d5778b805ddb8b02d'},
          'productivity_sha256': '498965f0fde73c419c6fbbd5a371a3811cdc7b62d169f23c06c0620a45c89cff',
          'sac_sha256': '6685eeb3f212424a570ae4185f32ed560f4cab7803280b8d64ada55ae9ff951a',
          'scope': 'NATURALES-01/JUEGOS',
          'planner': {'revision': '7.11',
                      'sha256': 'd1087b066c21389b4a565d08295eb9ae290493cb17cb37c7e20b380e39ee06ee',
                      'decision': 'EXCLUDED_FROM_ACADEMIC_REUSE'},
          'writer': 'STEM-08 · qa/stem/STEM-08.md + matrix · Git PR',
          'pace': {'action': 'MEASURE_AND_CONTINUE', 'comparable_windows': 0},
          'delta_ids': 0,
          'new_pass': 0,
          'reuse_authorized': False,
          'dispatch_authorized': False,
          'residual': 'No extrapolar las cohortes históricas ni atribuir ahorro. Tiempo activo y rendimiento '
                      'global desconocidos.',
          'next_action': 'Contrastar ZIP y controles en main. Mantener separadas observación histórica y '
                         'publicación vigente. Sincronizar desde el coordinador.'},
 'SIM': {'date': '2026-12-27',
         'project': 'ADM',
         'repository': 'c2melendez/academia-paa-phuma',
         'branch': 'main',
         'authority': 'PRODUCTIVITY_OBSERVATION_ONLY_NO_PASS',
         'mandate': 'ADM/STEM v2.2 · Academia_Play 824397ee',
         'reference': {'checkout': 'cd93dcdad55881a0d645aea301367ce60a2bc689',
                       'run': 52168786187,
                       'job': 161318717061,
                       'attempt': 1,
                       'artifact': 17999681329,
                       'sha256': '9729bb42728dc4046a4cebeaa11019ee401a89ee19236351a72794ab60a4eac4'},
         'source_blobs': {'.github/scripts/stem_audit.py': '5cd6ee7bb1ee4fbac0180fef421086bcc4d2c6b5',
                          '.github/scripts/test_stem_audit.py': '47e2c0de0d308ffcd12726e8da2dfcd747de014e',
                          '.github/workflows/deploy.yml': 'f1661c3bcb7da8ef8d057b3ad70bec8eded31a79',
                          'qa/certification/cell-c09-adjudication.mjs': 'cfe39a8fc43cdf854f3cb74f6d52f9f903c0f3d7',
                          'qa/certification/criterion-impact.mjs': '3eb13f12820a4ae8c2a48884ca27f3dc6f5a0866',
                          'qa/certification/macro-coverage.mjs': 'e226048d9a2bd30bf28a349025f3ecd0887108b2',
                          'scripts/phuma-pair-baseline.mjs': 'acabd38041d6ddffe0d5222af0ba74b0774eaeeb',
                          'scripts/policy_sentinel.py': '337e38d89057225c6be5aa5d5778b805ddb8b02d',
                          'tests/stem-adm-mechanisms.test.js': '247addfe3198666950efcad13334398cf7c700b5'},
         'productivity_sha256': 'a69b9a64cdc691ed9feb266eeb8892c8dda00e4e9f439e99510b75fc964a0d59',
         'sac_sha256': '86af76453b6fc5321daeb1508dd03f2d427e3095408108cc4c67fffb34e3ac0e',
         'scope': 'NATURALES-01/SIM',
         'planner': {'revision': '7.11',
                     'sha256': '9081c1b0d0b7b5456007bf7fd81cf58b89e972206d95ac310c46d486b2951789',
                     'decision': 'EXCLUDED_FROM_ACADEMIC_REUSE'},
         'writer': 'STEM-08 · qa/stem/STEM-08.md + matrix · Git PR',
         'pace': {'action': 'MEASURE_AND_CONTINUE', 'comparable_windows': 0},
         'delta_ids': 0,
         'new_pass': 0,
         'reuse_authorized': False,
         'dispatch_authorized': False,
         'residual': 'No extrapolar las cohortes históricas ni atribuir ahorro. Tiempo activo y rendimiento '
                     'global desconocidos.',
         'next_action': 'Contrastar ZIP y controles en main. Mantener separadas observación histórica y '
                        'publicación vigente. Sincronizar desde el coordinador.'}}


class ProductivityTests(unittest.TestCase):
    def test_source_drift_and_previous_cells(self):
        for member in REFERENCES:
            tree = {}
            for source in (audit.ADM01_INPUTS, audit.ADM02_SHARED, audit.ADM02_INPUTS,
                           audit.ADM03_INPUTS, audit.ADM04_INPUTS, audit.ADM05_INPUTS,
                           audit.ADM06_INPUTS, audit.ADM07_INPUTS, reader.INPUTS):
                tree.update(source[member])
            for n in range(1, 9):
                self.assertEqual(audit.adm_instrument_delta(member, n, tree), [], (member, n))
            for path in reader.INPUTS[member]:
                if path == reader.MATRIX:
                    self.assertFalse(audit.adm01_matrix(member, "bad"))
                    continue
                self.assertIn(path, audit.adm_instrument_delta(member, 8, tree | {path: "bad"}))

    def test_native_consumption(self):
        for member, reference in REFERENCES.items():
            play = member == "PLAY"
            key = "cell_games" if play else "cell_sim"
            head = "a" * 40
            planner = dict(checkout=head, revision="7.11", decision="REVIEW_FULL_NATIVE_SCOPE",
                           reuse_authorized=False, dispatch_authorized=False, new_pass=0)
            q = dict(checkout=head, stem05=planner, productivity=deepcopy(PRODUCTIVITY[member]))
            route = "continuity" if play else "next"
            q[route] = dict(checkout=head, sac=deepcopy(q["productivity"][key]))
            pin = dict(head=head, matrix_blob=reader.INPUTS[member][reader.MATRIX])

            def check(data, ref=reference):
                return audit.adm_check(member, 8, {"stem_revalidation_20261227_08": ref}, data, pin)

            result = check(q)
            self.assertEqual(result["published"], 450 if play else 18)
            self.assertIsNone(result["global_observation"]["net_semantic_pass"])
            self.assertFalse(result["live_verified_now"])
            if not play:
                self.assertEqual(result["partial_build"]["integrated"], 12)
                altered = deepcopy(q)
                altered["productivity"][key]["partial_build"]["partial_build_held_ids"].pop()
                self.assertRaises(ValueError, check, altered)
            for path, field, value in [(route, "sac", {}), ("stem05", "checkout", "b"*40),
                                       ("stem05", "reuse_authorized", True),
                                       ("productivity", "net_semantic_pass", 0)]:
                self.assertRaises(ValueError, check, q | {path: q[path] | {field: value}})
            self.assertRaises(ValueError, check, q, reference | {"new_pass": 1})
