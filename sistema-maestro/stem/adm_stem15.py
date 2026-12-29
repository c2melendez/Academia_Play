"""Check a native diagnostic selection against a fixed, reviewed pace window."""
from adm_evidence import need
from closure_vigence import digest
from pace import sac_from_pace

MATRIX = "qa/certification/stem-adm-matrix-2026-12-16.json"
INPUTS = {'PLAY': {'.github/scripts/implementation_audit.py': 'adc9a4d8711c155658d8c0d690c9ba8eff989051',
          '.github/scripts/test_implementation_audit.py': '53718b3e183765a2958fe0a3bdd5292c55f2887a',
          '.github/workflows/ci.yml': '1e72cab4f95179f7b9e89c27fb13458e2e293a95',
          'qa/certification/rdg/incremental-index.mjs': '2b9e167461a6e9620922af12bd7cb083fdb4549b',
          'qa/certification/rdg/production-batches.mjs': '22207ce3c9694580081c6950e81056db17e4c727',
          'qa/certification/rdg/test-incremental-index.mjs': '0eb6297ed4f73895ef9afe5d0bed852c7a6f89b0',
          'qa/certification/stem-adm-matrix-2026-12-16.json': '502c435e5c9176b90385d629a59608f16d7d889f'},
 'SIM': {'.github/scripts/stem_audit.py': 'b02b9368ac408e9b925e69ede48bfbe98b994dd8',
         '.github/scripts/test_stem_audit.py': '41e2e8a9d028ac600a6a2be38bd04e4610da69dd',
         '.github/workflows/deploy.yml': 'f1661c3bcb7da8ef8d057b3ad70bec8eded31a79',
         'qa/certification/current-continuity-cursor.mjs': 'c9f4cb22e3e090450765f3dbbd3be7a833e882f2',
         'qa/certification/macro-coverage.mjs': '864fa5d8cbcd796dc9fa84b373d7c31c141687a8',
         'qa/certification/stem-adm-matrix-2026-12-16.json': '72436723a3cceacbb7ae12ac03ca5d91c2453dcb',
         'scripts/phuma-pair-baseline.mjs': 'b8fb96fe8fecfde1bc435b0a13d899d2f7326083',
         'tests/phuma-pair-certification.test.js': '3d64a0f8b6abc963f03d95ab2cc35e1ea1490f94',
         'tests/stem-adm-mechanisms.test.js': 'bcc0a8f7573ee0d2dc799974d2044cf5aac707eb'}}
REFERENCES = {'PLAY': '8992bd23dfac4bfdc4d8573e1a043a2ca7bf9d35b95fc6d5fca18d2ae626e02c',
 'SIM': '49efe6f930c20a6c0a83fc8098771e46bc3095f7e9caa0f75b33facd99b78b1a'}
PROFILES = {'PLAY': '0472293e8ddeca6eade6c89a74007d31637595d6b2855316e0156069228e9b5e',
 'SIM': 'e6579c74542c29b6b408cb900f69edd62df059a1de1a835be7555ae5df59dbbd'}
SELECTION = {'PLAY': 'd7e4570ed7e183b5eafd18c4c1bc7e56bae03cfac710bd0fd25c413e6aa1c9bd',
 'SIM': '75536cef2e41e7b289c8cf8adfa0e2f2f18cb2dcee8c0bbbff51f66739334b17'}


def revision(member, blob):
    return blob == INPUTS[member][MATRIX]


def review(member, q, checkout, record):
    need(digest(record) == REFERENCES[member], "unreviewed STEM-15 baseline")
    projection = record["projection"]
    window = projection["window"]
    advice, = sac_from_pace([window], [], [])
    need(advice == projection["advice"], "inconsistent SAC advice")
    planner = q["stem05"]
    need(planner["checkout"] == checkout and planner["revision"] == "7.11"
         and planner["decision"] == "REVIEW_FULL_NATIVE_SCOPE"
         and planner["dispatch_authorized"] is planner["reuse_authorized"] is False,
         "wrong SAC planner")
    play = member == "PLAY"
    if play:
        source, = [f for f in q["fronts"] if f["block_id"] == "MAT-ARIT-01"
                   and f["scope"]["subtopic"] == "Operaciones"]
        rows = source["entries"]
        lane = next((l for l in q["dispatch"]["lanes"] if l["semantic_eligible"]
                     and l["block_id"] != "MAT-ARIT-01"), None)
        need(lane and lane["scope"]["subtopic"] == "Idea principal", "wrong eligible lane")
        target, = [f for f in q["fronts"] if f["scope"] == lane["scope"]]
        ids = [r["id"] for r in target["entries"] if r["queue"] != "EVIDENCIA_VIGENTE"]
        fields = ("live_content_sha256", "queue")
    else:
        rows = [r for r in q["entries"] if (r["area"], r["topic"], r["subtopic"]) ==
                ("matematicas", "Aritmética", "Operaciones")]
        ids = sorted(r["id"] for r in rows)
        fields = ("content_hash", "semantic_status")
        attempt = q["continuity_attempt"]
        need(attempt["checkout"] == checkout and not any(
            k in attempt["writers"] for k in ["MAT-ARIT-01"] + ["id:" + x for x in ids]),
            "occupied SAC scope")
    binding = sorted([[r["id"], r[fields[0]], r[fields[1]]] for r in rows])
    need(len(rows) == len({r["id"] for r in rows}) == window["denominator"]
         and digest(binding) == projection["binding"] and digest(ids) == SELECTION[member],
         "SAC cohort or target drift")
    expected = dict(checkout=checkout, authority=advice["authority"], new_pass=0,
                    active_hours=None, savings_seconds=None, measurement="MEASURE_AND_CONTINUE",
                    source_run=projection["run"], through=window["after_sha"], signals=advice["signals"],
                    cohort=window["cohort_sha256"], decision=window["decision"], advice=advice["action"],
                    scope=lane["block_id"] if play else "MAT-ARIT-01",
                    action="MEASURE_AND_CONTINUE" if play else "INVESTIGATE", ids=ids)
    need(digest(q["stem15"]) == digest(expected), "native SAC selection mismatch")
    return dict(expected, timing=projection["timing"], window=window,
                dispatch_authorized=False, reuse_authorized=False)


def paa_dependencies(q, successor14):
    # PAA #417 changed only the baseline producer within the A-H input graph.
    need(successor14 and q["criterion_dependency_snapshot"]["hashes"]["scripts/phuma-pair-baseline.mjs"]
         == "29f6e68b277c8baf2268a6b88df80d7aa623c51c0e726c222d4ec4b6e7ff42b8",
         "unexpected SAC producer dependency")
    return ("9292152e5fb57bb2f4ee8e1147654d519ea177333476439ee70b6516ccf8ae6b",
            "88faab821ae530e9fcb0e91f2aebfb53922c7bd11de84f840b242bef4bc53196")


# The earlier served releases remain distinct from the reviewed SAC revisions.
# These are the complete non-document changes in #607 and #417 + #418.
PUBLISHED = {"PLAY": "974f05ed3cdb0dffcad8cb424a1bbc7f667c3fe7",
             "SIM": "ecb0b487658cda4a31d57408be214f7c40f1c500"}
DELTA = {
    "PLAY": (".github/scripts/implementation_audit.py", ".github/scripts/test_implementation_audit.py",
             "qa/certification/rdg/incremental-index.mjs", "qa/certification/rdg/test-incremental-index.mjs", MATRIX),
    "SIM": (".github/scripts/stem_audit.py", ".github/scripts/test_stem_audit.py",
            "qa/certification/macro-coverage.mjs", "scripts/phuma-pair-baseline.mjs",
            "tests/phuma-pair-certification.test.js", MATRIX),
}
SHEETS = {"PLAY": "87392119da61ac38fcbaa8e0bff23fcb72a582b6",
          "SIM": "3722473f5be385b1233103d7c3ebdbf34cc864ea"}


def diagnostic_delta(member, published, before, after):
    """Only the reviewed diagnostic diff, never a substitute for live deployment."""
    need(published == PUBLISHED[member] and before.keys() == after.keys(), "different served release")
    pins = {k: INPUTS[member][k] for k in DELTA[member]}
    pins["qa/stem/STEM-15.md"] = SHEETS[member]
    changes = {k for k in after if before[k] != after[k]}
    report = "qa/stem/Auditoria-STEM-UNI-ADM-SCI.html"
    if member == "PLAY":
        changes.discard(report)
        need(before[report][:2] == after[report][:2] == ("100644", "blob"), "report mode drift")
    need(changes == set(pins) and all(before[k][:2] == ("100644", "blob")
         and after[k] == ("100644", "blob", v) for k, v in pins.items()), "unreviewed diagnostic change")
    return sorted(k for k in after if before[k] != after[k])
