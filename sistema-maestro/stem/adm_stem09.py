"""Reconcile native M0 with its own Pages consumer. No dispatch or promotion."""
from datetime import datetime
import json
import re

from adm_evidence import need
from closure_vigence import digest, exact_native_receipt

MATRIX = "qa/certification/stem-adm-matrix-2026-12-16.json"
INPUTS = {'PLAY': {'.github/scripts/implementation_audit.py': 'c173ccb2738d57da6314f5673b109e1bf34c011b',
          '.github/scripts/test_implementation_audit.py': '559188e35f05da7812e860be453fee1363de6876',
          '.github/workflows/ci.yml': '1e72cab4f95179f7b9e89c27fb13458e2e293a95',
          '.github/workflows/pages-docente.yml': '191db837afebc5c1479679a5ac1f6ffc1bffcdb3',
          'package.json': 'bfc7037c7192c6737eeeee374511ffa398a657b1',
          'qa/certification/rdg/criterion-impact.mjs': '6e2f397753f422a3062496b74be2df94fb57a181',
          'qa/certification/rdg/test-incremental-index.mjs': '7736634ee33364284273142840fd9be070676ef4',
          'qa/certification/stem-adm-matrix-2026-12-16.json': '51159f06773b4811d57cd2c0dc09eec3f89a90a5',
          'scripts/m0-checked-inputs.mjs': '568b945faf58b94da020e409e9b745405cf23b60',
          'scripts/qa_m0.py': '03532a5bfa15789aab7f4f58c00ec8a091a42c65',
          'scripts/test_qa_m0.py': 'dc8c842e35794d3cfd1ed2b85aa6921b9411fcbf',
          'scripts/wait-exact-ci.mjs': '8b12e9ce41a49ed3a673bfcd0154f2b92e084604',
          'src/test/wait-exact-ci.test.ts': '47a7e571545880ecf5064c64d7688a738381a547',
          'vite.pages.config.ts': 'dec6db57faa897943226bc6e372b88c3c1372c51'},
 'SIM': {'.github/scripts/stem_audit.py': 'bba9c0e8fe9e88fe5e1b7537792b59322d14e78e',
         '.github/scripts/test_stem_audit.py': 'df24c672bb26b7e927f96e705b8fa57c91c4fc5b',
         '.github/workflows/deploy.yml': 'f1661c3bcb7da8ef8d057b3ad70bec8eded31a79',
         '.github/workflows/pages-docente.yml': '2920dfb4830f730097af1e400c8ac16312c5a77b',
         'package.json': '63f5bb3d8791a3095baea212f66e2f25afb67018',
         'qa/certification/criterion-impact.mjs': '3eb13f12820a4ae8c2a48884ca27f3dc6f5a0866',
         'qa/certification/stem-adm-matrix-2026-12-16.json': '6fa4d121ddd08f9edbe39e191ebfa0767aa3bdb1',
         'scripts/build-current.mjs': 'f313d5ba8ffdf9c632686971540f2969861bde1d',
         'scripts/qa-module.mjs': 'e2a2fc4e0274c7c4f8e40a37516f67e9deee1563',
         'scripts/wait-exact-ci.mjs': '9742d4cef7c0c7babb1fc69b4dfa2d066de5d804',
         'tests/qa-module.test.js': '8380d387e68836a37b53cb705794395e21ba95a5',
         'tests/stem-adm-mechanisms.test.js': '247addfe3198666950efcad13334398cf7c700b5',
         'tests/wait-exact-ci.test.js': 'f09bf214e1fb4769e7b709d80c747492297d17c8'}}

# The profile assertion runs only when Play is present. Never substitute these suites.
TAP = {
    "validate": ("4b7e1192f19324eb2481747bb81fb55503af4fe19040bc74c62abeed870f0699", 5),
    "build": ("c2161a9e6e0daa28cfb7963348dd419ad8d9e2006da96083aa6464e3a7ec15f2", 6),
}


def revision(member, blob):
    return blob == INPUTS[member][MATRIX]


def lines(log):
    return [re.sub(r"^\ufeff?\d{4}-\d\d-\d\dT\S+Z ", "", s) for s in log.splitlines()]


def suite(log, role):
    expected, skipped = TAP[role]
    output = lines(log)
    rows = [m.groups() for s in output if (m := re.fullmatch(r"ok (\d+) - (.+)", s))]
    tests = [name for _, name in rows]
    need(output.count("> node --test tests/*.test.js") == 1
         and [int(n) for n, _ in rows] == list(range(1, 538))
         and digest(sorted(tests)) == expected, "unreviewed TAP inventory or repetition")
    for field, value in dict(tests=537, skipped=skipped, fail=0, cancelled=0, todo=0,
                             **{"pass": 537 - skipped}).items():
        need([s for s in output if s.startswith("# " + field + " ")] == [f"# {field} {value}"],
             "ambiguous TAP outcome")
    return {"tests": 537, "omitted": skipped, "inventory": expected}


def step(job, title, result="success"):
    found = [s for s in job["steps"] if s["name"] == title]
    need(len(found) == 1 and found[0]["status"] == "completed"
         and found[0]["conclusion"] == result, "Pages step mismatch: " + title)


def jobs_for(get, repo, run, sha, names):
    page = get(repo, f"actions/runs/{run}/attempts/1/jobs?per_page=100")
    jobs = {j["name"]: j for j in page["jobs"]}
    need(set(jobs) == set(names) and page["total_count"] == len(page["jobs"]) == len(jobs)
         and len({j["id"] for j in jobs.values()}) == len(jobs), "ambiguous stage inventory")
    for name, j in jobs.items():
        need(j["run_id"] == run and j["head_sha"] == sha and j["run_attempt"] == 1
             and type(j["id"]) is int and j["id"] > 0 and j["status"] == "completed"
             and (j["conclusion"] == "success" or name == "deploy" and j["conclusion"] == "skipped"),
             "stage attempt or checkout mismatch")
    return jobs


def duration(row):
    if not row.get("started_at") or not row.get("completed_at"):
        return None
    delta = datetime.fromisoformat(row["completed_at"]) - datetime.fromisoformat(row["started_at"])
    need(delta.total_seconds() >= 0, "negative duration")
    return delta.total_seconds()


def observe(member, repo, pin, native, ref, producer_log, get, fetch, publication):
    sha, ci, pages = pin["head"], pin["ci_run"], pin["pages_run"]
    play = member == "PLAY"
    proof = native["receipt"]
    need(ref["repository"] == repo and ref["reuse_authorized"] is False
         and ref["m0_contract"] == native["contract"] and native["decision"] == "OBSERVED_NATIVE_M0"
         and native["checkout"] == sha and exact_native_receipt(proof, sha)
         and proof["run_id"] == ci and proof["job_id"] == pin["job_id"], "unbound M0 proof")
    jobs = jobs_for(get, repo, pages, sha, ["build", "deploy"])
    build, deploy = jobs["build"], jobs["deploy"]
    gate = "Verificar revisión exacta y CI de main"
    step(build, gate)
    gate_seconds = duration(next(s for s in build["steps"] if s["name"] == gate))
    required = (["Compilación nativa previa (regenera todas las rutas)", "Compilación estática aislada",
                 "Preparar únicamente salida cliente", "Prueba navegador sin servidor de aplicación"] if play else
                ["Pruebas y proyección nativa de publicación", "Verificar salida pública y registrar revisión",
                 "Verificar acceso docente directo e inspección por ID en Chromium"])
    for title in required:
        step(build, title)
    log = fetch(repo, f"actions/jobs/{build['id']}/logs").decode("utf-8")
    output = lines(log)
    published = deploy["conclusion"] == "success"
    flags = [s.removesuffix("\\n") for s in output if s.startswith("PAGES_PUBLICATION_REQUIRED=")]
    need(flags == ["PAGES_PUBLICATION_REQUIRED=" + str(published).lower()], "publication scope mismatch")
    step(build, "Preparar artefacto Pages", "success" if published else "skipped")
    result = dict(checkout=sha, ci_run=ci, m0=proof, pages_run=pages, build_job=build["id"],
                  deploy_job=deploy["id"], deploy=deploy["conclusion"], live_verified=False,
                  exact_ci_seconds=gate_seconds, build_job_seconds=duration(build),
                  new_pass=0, dispatch_authorized=False, reuse_authorized=False)
    if play:
        names = ["preflight", "verificar", "M4 - navegadores reales y privacidad de solicitudes"]
        producers = jobs_for(get, repo, ci, sha, names)
        receipts = [json.loads(s.removeprefix("CI_EXACTO_RECIBO ")) for s in output
                    if s.startswith("CI_EXACTO_RECIBO ")]
        expected = dict(repository=repo, workflow="ci.yml", checkout=sha, run=ci, attempt=1,
                        jobs={"required": [{"name": n, "id": producers[n]["id"]} for n in names]})
        need(digest(receipts) == digest([expected]) and producers["verificar"]["id"] == proof["job_id"]
             and native["obligations"] == 31 and native["actual_executions"] == 29,
             "missing or conflicting exact CI consumption")
        result.update(scope="PLAY_M0_AND_EXACT_CI", producer_jobs=expected["jobs"], shared=2)
    else:
        need(native["obligations"] == 7 and native["syntax_invocations"] == 1
             and not any(s.startswith("STEM-09 M0 validate ") for s in output),
             "unreviewed PAA test substitution")
        result.update(scope="PAA_SHARED_SYNTAX_FRESH_PAGES_TESTS", shared=1,
                      validate=suite(producer_log, "validate"), build=suite(log, "build"))
    if published:
        step(deploy, "Verificar SHA servido por GitHub Pages")
        need(publication.get("current_live_verified") is True and publication["checkout"] == sha
             and publication["run_id"] == ci and publication["pages_run"] == pages
             and publication["pages_attempt"] == 1 and publication["deploy_job"] == deploy["id"],
             "missing exact public marker")
        result["live_verified"] = True
    return result
