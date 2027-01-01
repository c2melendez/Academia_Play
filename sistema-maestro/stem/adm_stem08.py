"""ADM productivity and SAC. Only the reviewed historical cohorts are comparable."""
from adm_evidence import need
from closure_vigence import digest

MATRIX = "qa/certification/stem-adm-matrix-2026-12-16.json"
INPUTS = {'PLAY': {'.github/scripts/implementation_audit.py': 'd954556c12a5ec7a612114a93889aa316d624fc0',
          '.github/scripts/test_implementation_audit.py': 'e3cc91e10909459a22e63fdd1343250a77040e25',
          '.github/workflows/ci.yml': '1e72cab4f95179f7b9e89c27fb13458e2e293a95',
          'qa/certification/batch-state.json': '45b55cc310e1f21f3121f22c5fb89a2dbfb3d5dd',
          'qa/certification/rdg/continuity-v242.json': '3e571d86470957b40647e37a168f014a60ee10db',
          'qa/certification/rdg/criterion-impact.mjs': '6e2f397753f422a3062496b74be2df94fb57a181',
          'qa/certification/rdg/incremental-index.mjs': '00c38a849007f717f37bc7d2cd378870edbd9f6d',
          'qa/certification/rdg/test-incremental-index.mjs': '7736634ee33364284273142840fd9be070676ef4',
          'scripts/policy_sentinel.py': '337e38d89057225c6be5aa5d5778b805ddb8b02d',
          'qa/certification/stem-adm-matrix-2026-12-16.json': 'aaa21783d4c93ca506b94f543b0870b768f48bc1'},
 'SIM': {'.github/scripts/stem_audit.py': '5cd6ee7bb1ee4fbac0180fef421086bcc4d2c6b5',
         '.github/scripts/test_stem_audit.py': '47e2c0de0d308ffcd12726e8da2dfcd747de014e',
         '.github/workflows/deploy.yml': 'f1661c3bcb7da8ef8d057b3ad70bec8eded31a79',
         'qa/certification/cell-c09-adjudication.mjs': 'cfe39a8fc43cdf854f3cb74f6d52f9f903c0f3d7',
         'qa/certification/criterion-impact.mjs': '3eb13f12820a4ae8c2a48884ca27f3dc6f5a0866',
         'qa/certification/macro-coverage.mjs': 'e226048d9a2bd30bf28a349025f3ecd0887108b2',
         'scripts/phuma-pair-baseline.mjs': 'acabd38041d6ddffe0d5222af0ba74b0774eaeeb',
         'scripts/policy_sentinel.py': '337e38d89057225c6be5aa5d5778b805ddb8b02d',
         'tests/stem-adm-mechanisms.test.js': '247addfe3198666950efcad13334398cf7c700b5',
         'qa/certification/stem-adm-matrix-2026-12-16.json': '59941f6f358373225a21c2d50904c7097d5597f3'}}

# Bind the complete reviewed reference, including its original run and planner.
REFERENCE = {
    "PLAY": "70010378c478bfb4198dffc92fe6699de5ff2594348525c50e8321888a8df74d",
    "SIM": "4a239593065abe7c635dc96da879f4b187212ea9d01051c0fb2b9bfb32112ab8",
}


def revision(member, blob):
    return blob == INPUTS[member][MATRIX]


def review(member, q, checkout, ref):
    need(digest(ref) == REFERENCE[member], "unreviewed productivity reference")
    play = member == "PLAY"
    planner = q["stem05"]
    need((q["continuity"] if play else q)["checkout"] == planner["checkout"] == checkout
         and planner["revision"] == "7.11" and planner["decision"] == "REVIEW_FULL_NATIVE_SCOPE"
         and planner["reuse_authorized"] is planner["dispatch_authorized"] is False
         and planner["new_pass"] == 0, "productivity checkout or planner drift")
    productivity = q["productivity"]
    cohort = productivity["cell_games" if play else "cell_sim"]
    sac = q["continuity" if play else "next"]["sac"]
    # Includes the unknown global metrics, and the six held IDs in SIM's partial build.
    need(digest(productivity) == ref["productivity_sha256"], "productivity drift")
    need(digest(sac) == digest(cohort) == ref["sac_sha256"], "SAC consumption drift")
    return dict(cohort, global_observation={k: v for k, v in productivity.items()
                                         if k not in ("cell_sim", "cell_games")},
                pace=ref["pace"], reuse_authorized=False, dispatch_authorized=False)
