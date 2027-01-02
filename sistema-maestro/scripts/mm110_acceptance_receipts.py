"""Execute the existing suites once; emit per-test observations, never gate PASS."""
import argparse
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUITES = {"contracts": ("tests", "test*.py"), "browser": ("pilot", "test_*_browser.py")}
ALIASES = {
    "test-f01-oracle": ("test_mm110_f01_oracle", "test_mm110_f01_oracle_worker"),
    "test-f01-transfer": ("test_mm110_f01_transfer",),
    "test-f01-progress": ("test_mm110_f01_store", "test_mm110_f01_integration"),
    "test-f01-accessibility": ("test_f01_browser",),
}
SHARED = ("test_mm110_course", "test_mm110_course_browser",
          "test_mm110_guided_bridges", "test_mm110_lab_applicability",
          "test_mm110_design_trace", "test_mm110_crosscourse_audit")

class ReceiptResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.rows = {}
    def startTest(self, test):
        super().startTest(test)
        self.rows[test.id()] = "STARTED"
    def addSuccess(self, test):
        super().addSuccess(test)
        if self.rows.get(test.id()) == "STARTED":
            self.rows[test.id()] = "OK"
    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.rows[test.id()] = "FAIL"
        print("\nIMMEDIATE_TEST_FAILURE "+test.id()+"\n"+self._exc_info_to_string(err,test), file=sys.stderr, flush=True)
    def addError(self, test, err):
        super().addError(test, err)
        self.rows[test.id()] = "ERROR"
        print("\nIMMEDIATE_TEST_ERROR "+test.id()+"\n"+self._exc_info_to_string(err,test), file=sys.stderr, flush=True)
    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.rows[test.id()] = "SKIPPED"
    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        self.rows[test.id()] = "EXPECTED_FAILURE"
    def addUnexpectedSuccess(self, test):
        super().addUnexpectedSuccess(test)
        self.rows[test.id()] = "UNEXPECTED_SUCCESS"
    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            self.rows[test.id()] = "FAIL" if issubclass(err[0], test.failureException) else "ERROR"
            print("\nIMMEDIATE_SUBTEST_FAILURE "+subtest.id()+"\n"+self._exc_info_to_string(err,test), file=sys.stderr, flush=True)

def required_modules(module):
    return sorted(set(SHARED).union(
        name for ident in module["acceptance_test_ids"]
        for name in ALIASES.get(ident, (ident,))))

RESULTS = {"STARTED", "OK", "FAIL", "ERROR", "SKIPPED", "EXPECTED_FAILURE", "UNEXPECTED_SUCCESS"}
SHA = re.compile(r"[0-9a-f]{40}")
TEST_ID = re.compile(r"test[A-Za-z0-9_]*\.[A-Za-z_][A-Za-z0-9_.]*")

def planned_ids(suite):
    """Discover the complete test identity list before the runner consumes the suite."""
    rows = []
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            rows.extend(planned_ids(test))
        else:
            rows.append(test.id())
    return rows

def validate_receipt(receipt, checkout):
    if not SHA.fullmatch(checkout) or receipt.get("checkout") != checkout:
        raise ValueError("wrong checkout")
    suite = receipt.get("suite")
    if suite not in SUITES or receipt.get("authority") != "RAW_TEST_OBSERVATIONS_NO_PASS":
        raise ValueError("wrong suite or authority")
    planned = receipt.get("planned_tests")
    tests = receipt.get("tests")
    count = receipt.get("tests_run")
    if not isinstance(planned, list) or not planned or not all(isinstance(x, str) for x in planned):
        raise ValueError("missing nonempty planned test inventory")
    if len(planned) != len(set(planned)):
        raise ValueError("duplicate planned test identity")
    if not isinstance(tests, dict) or type(count) is not int or count < 0:
        raise ValueError("invalid test rows/count")
    if type(receipt.get("suite_success")) is not bool:
        raise ValueError("invalid suite conclusion")
    for ident in planned:
        if not TEST_ID.fullmatch(ident):
            raise ValueError("invalid planned test identity")
        browser = ident.split(".")[0].endswith("_browser")
        if browser != (suite == "browser"):
            raise ValueError("test inventory assigned to wrong suite")
    if any(not isinstance(result, str) or result not in RESULTS for result in tests.values()):
        raise ValueError("unknown test result")
    # Incomplete or inconsistent observations stay OPEN. A failing setUpClass
    # may produce an extra unittest error-holder row rather than a planned ID.
    complete = (set(planned) == set(tests) and count == len(planned)
                and receipt["suite_success"] is True
                and all(result == "OK" for result in tests.values()))
    return complete

def lab_test_method(scenario):
    if not isinstance(scenario,str) or not re.fullmatch(r"F(?:0[1-9]|[1-5][0-9]|6[0-7])(?:-[a-z0-9]+(?:-[a-z0-9]+)*)?",scenario):
        raise ValueError("invalid scenario identity")
    return "test_lab_"+scenario.replace("-","_")

def project_lab(applicability, receipts, checkout):
    """Read-only scenario observations; no academic or G-LAB authority."""
    if applicability.get("authority")!="APPLICABILITY_CANDIDATE_NO_GATE_PROMOTION":
        raise ValueError("wrong applicability authority")
    families=applicability["families"]
    if len(families)!=67 or {f["family"] for f in families}!={f"F{i:02d}" for i in range(1,68)}:
        raise ValueError("incomplete family inventory")
    by_suite={}
    for receipt in receipts:
        complete=validate_receipt(receipt,checkout)
        suite=receipt["suite"]
        if suite in by_suite:raise ValueError("duplicate suite")
        by_suite[suite]=(receipt,complete)
    browser,complete=by_suite.get("browser",({},False))
    planned=set(browser.get("planned_tests",[]))
    observed=browser.get("tests",{})
    prefix="test_mm110_family_lab_browser.FamilyLabBrowser."
    seen=set()
    rows=[]
    for f in families:
        ids=f["scenario_ids"]
        if (not ids or ids[0]!=f["family"] or f["status"]!="REVIEW_REQUIRED"
            or f["certification_transfer"] is not False):
            raise ValueError("invalid family scope or authority")
        scenarios=[]
        for scenario in ids:
            if scenario!=f["family"] and not scenario.startswith(f["family"]+"-"):
                raise ValueError("scenario outside family")
            ident=prefix+lab_test_method(scenario)
            if ident in seen:raise ValueError("duplicate scenario identity")
            seen.add(ident)
            result=observed.get(ident,"NOT_EXECUTED") if ident in planned else "NOT_PLANNED"
            scenarios.append({"scenario_id":scenario,"test_id":ident,"result":result})
        rows.append({"family":f["family"],"objective_id":f["objective_id"],
                     "module_id":f["module_id"],"scenarios":scenarios,
                     "observed_ok":sum(s["result"]=="OK" for s in scenarios),
                     "required":len(scenarios),"gate_authority":"NONE",
                     "review_status":"REVIEW_REQUIRED"})
    if len(seen)!=162:raise ValueError("incomplete scenario inventory")
    if any(ident.startswith(prefix) and ident not in seen for ident in planned):
        raise ValueError("unexpected scenario test identity")
    return {"authority":"DIAGNOSTIC_ONLY_NO_PASS","checkout":checkout,
            "browser_receipt_complete":complete,"families":rows,
            "families_total":67,"scenarios_total":162,
            "scenarios_observed_ok":sum(f["observed_ok"] for f in rows),
            "families_all_scenarios_observed_ok":sum(f["observed_ok"]==f["required"] for f in rows)}

INTEGRATED_ROUTE_TEST = "test_mm110_course.CourseTests.test_identity_and_real_prerequisites"
INTEGRATED_ROUTE_MARKER = "MM110_P18_INTEGRATED_ROUTE 10 modules 67 local family completions; M5-M9 HTTP exams; no exam credit; reopened storage; separate learner"
LOG_STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\S+Z\s+")
TEST_OK_END = re.compile(r"^test\w+ \(test[^\n]+\) \.\.\. ok$")

def project_integrated_route(receipts, checkout, log=None):
    """Advisory route observation; caller authenticates log and receipt to one job.
    Do not infer complete traversal from a green suite, another revision,
    a marker alone, or a successful method lacking the precise marker.
    """
    contracts=None
    suites=set()
    for receipt in receipts:
        complete=validate_receipt(receipt,checkout)
        if receipt["suite"] in suites:raise ValueError("duplicate suite")
        suites.add(receipt["suite"])
        if receipt["suite"]=="contracts":contracts=(receipt,complete)
    if log is not None and not isinstance(log,str):raise ValueError("invalid contract log")
    observed=False
    if contracts and log is not None:
        receipt,complete=contracts
        lines=[LOG_STAMP.sub("",line).strip() for line in log.splitlines()]
        end=INTEGRATED_ROUTE_TEST.rsplit(".",1)[1]+" ("+INTEGRATED_ROUTE_TEST+") ... ok"
        hits=[i for i,line in enumerate(lines) if line==INTEGRATED_ROUTE_MARKER]
        ends=[i for i,line in enumerate(lines) if line==end]
        bound=(len(hits)==len(ends)==1 and hits[0]<ends[0] and not any(
            TEST_OK_END.fullmatch(line) for line in lines[hits[0]+1:ends[0]]))
        observed=bool(complete and INTEGRATED_ROUTE_TEST in receipt["planned_tests"]
                      and receipt["tests"].get(INTEGRATED_ROUTE_TEST)=="OK" and bound)
    return {"authority":"DIAGNOSTIC_ONLY_NO_PASS","checkout":checkout,
            "test_id":INTEGRATED_ROUTE_TEST,
            "observation":"EXACT_MARKER_AND_TEST_OBSERVED" if observed else "OPEN",
            "local_modules_observed":10 if observed else None,
            "local_families_observed":67 if observed else None,
            "accepted_curricular_units":None,"gate_authority":"NONE",
            "limitations":"Simulated learner only; M2 uses authentic store fixtures. No source, academic, empirical, manual accessibility or deployment acceptance."}

def project(manifest, receipts, checkout):
    """Structural projection only. Receipt contents require provider provenance."""
    by_module = {}
    seen_suites = set()
    seen_ids = set()
    suite_checks = {}
    structure_checks = {}
    for receipt in receipts:
        complete = validate_receipt(receipt, checkout)
        suite = receipt["suite"]
        if suite in seen_suites:
            raise ValueError("duplicate suite")
        ids = set(receipt["planned_tests"])
        if seen_ids & ids:
            raise ValueError("duplicate test identity across suites")
        seen_ids.update(ids)
        seen_suites.add(suite)
        suite_checks[suite] = complete
        # A structurally complete receipt is trustworthy even when an unrelated
        # test fails: its adverse outcome is attributed only to modules that
        # require that test. Incomplete receipt structure fails closed.
        structure_checks[suite] = (set(receipt["planned_tests"]) == set(receipt["tests"])
                                   and receipt["tests_run"] == len(receipt["planned_tests"]))
        for ident in receipt["planned_tests"]:
            by_module.setdefault(ident.split(".")[0], []).append(receipt["tests"].get(ident, "STARTED"))
    trusted = seen_suites == set(SUITES) and all(structure_checks.values())
    rows = []
    for module in manifest["modules"]:
        needed = required_modules(module)
        missing = [x for x in needed if x not in by_module]
        adverse = [x for x in needed if x in by_module and any(v != "OK" for v in by_module[x])]
        complete = trusted and not missing and not adverse
        rows.append({"module_id": module["module_id"], "required_test_modules": needed,
                     "missing": missing, "non_success": adverse,
                     "observation": "ALL_REQUIRED_OBSERVED" if complete else "OPEN",
                     "gate_authority": "NONE"})
    return {"checkout": checkout, "authority": "DIAGNOSTIC_ONLY_NO_PASS",
            "suite_observations": {suite: ("COMPLETE" if suite_checks.get(suite) else "OPEN")
                                   for suite in SUITES}, "modules": rows}


# One independently reviewed mapping per unit, mode, field and structure.
# Contract tests exercise the independent oracle, browser tests the actual UI.
AMS_CHECKS = {
    "U09": {"contracts": ("oracle", "negative", "regression"),
            "browser": ("render", "accessible", "narrow", "wide")},
    "U10": {"contracts": ("roundtrip", "non_equivalence", "regression"),
            "browser": ("edit", "negative", "keyboard", "accessible", "recover")},
}


def project_amsmath(scope, receipts, checkout):
    """Project named observations only. Verify provider and curricular scope upstream."""
    if not isinstance(scope, list) or not scope:
        raise ValueError("empty AMSMath scope")
    suites = {}
    for receipt in receipts:
        complete = validate_receipt(receipt, checkout)
        suite = receipt["suite"]
        if suite in suites:
            raise ValueError("duplicate suite")
        suites[suite] = receipt["tests"] if complete else {}

    rows = []
    seen = set()
    for row in scope:
        key = tuple(row.get(k) for k in ("unit", "mode", "field", "structure"))
        if not all(isinstance(v, str) and v.strip() == v and v for v in key):
            raise ValueError("invalid AMSMath scope identity")
        if key in seen or key[1] not in ("Ruta", "Práctica", "Exploración libre", "Laboratorios", "Docente", "Examen", "Simulacro"):
            raise ValueError("duplicate scope or invalid mode")
        seen.add(key)
        result = dict(zip(("unit", "mode", "field", "structure"), key))
        for criterion, checks in AMS_CHECKS.items():
            refs = row.get(criterion, {})
            if not isinstance(refs, dict):
                raise ValueError("expected test references")
            if set(refs) == {"reason", "evidence"} and all(
                    isinstance(v, str) and v.strip() for v in refs.values()):
                if criterion == "U10" and key[1] in ("Examen", "Simulacro"):
                    raise ValueError("U10 no_aids is mandatory for Examen and Simulacro")
                result[criterion] = {"observation": "REVIEW_NA", **refs}
                continue
            required = {name: suite for suite, names in checks.items() for name in names}
            if criterion == "U10" and key[1] in ("Examen", "Simulacro"):
                required["no_aids"] = "browser"
            if refs.keys() - required.keys():
                raise ValueError("unknown AMSMath check or incomplete N/A")
            missing = []
            used = set()
            for name, suite in required.items():
                ident = refs.get(name)
                if (not isinstance(ident, str) or ident in used
                        or suites.get(suite, {}).get(ident) != "OK"):
                    missing.append(name)
                else:
                    used.add(ident)
            result[criterion] = {
                "observation": "OPEN" if missing else "REVIEW",
                "missing_or_unverified": missing, "tests": refs,
            }
        rows.append(result)
    return {"authority": "DIAGNOSTIC_ONLY_NO_PASS", "checkout": checkout, "rows": rows}


def attach_dependency_fingerprints(payload,packet):
    dependency=packet.get("dependency_fingerprints") if isinstance(packet,dict) else None
    if not isinstance(dependency,dict):
        raise ValueError("native dependency fingerprint packet unavailable")
    payload["schema_version"]="mm110-suite-receipt/v2"
    payload["dependency_fingerprints"]=dependency
    return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run")
    run.add_argument("--suite", choices=SUITES, required=True)
    run.add_argument("--output", type=Path, required=True)
    projection = sub.add_parser("project")
    projection.add_argument("--manifest", type=Path, required=True)
    projection.add_argument("--checkout", required=True)
    projection.add_argument("--receipt", type=Path, action="append", required=True)
    projection.add_argument("--lab", type=Path, help="Pinned lab applicability inventory for advisory scenario projection")
    projection.add_argument("--contract-log", type=Path, help="Provider-authenticated contract job log for the same checkout and receipt")
    projection.add_argument("--amsmath", type=Path, help="Reviewed UNI §9.2 scope and U09/U10 test IDs")
    args = parser.parse_args()
    if args.command == "project":
        receipts=[json.loads(p.read_text(encoding="utf8")) for p in args.receipt]
        report = project(json.loads(args.manifest.read_text(encoding="utf8")),receipts,args.checkout)
        report["amsmath"] = {"observation": "OPEN", "reason": "scope not supplied"}
        if args.amsmath:
            scope = json.loads(args.amsmath.read_text(encoding="utf8"))
            report["amsmath"] = project_amsmath(scope, receipts, args.checkout)
        if args.contract_log:
            report["integrated_route"]=project_integrated_route(receipts,args.checkout,args.contract_log.read_text(encoding="utf8"))
        if args.lab:
            report["lab"]=project_lab(json.loads(args.lab.read_text(encoding="utf8")),receipts,args.checkout)
        print(json.dumps(report, indent=2, sort_keys=True))
        return 0
    checkout = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    folder, pattern = SUITES[args.suite]
    suite = unittest.defaultTestLoader.discover(str(ROOT/folder), pattern=pattern)
    planned = planned_ids(suite)
    if args.suite == "browser":
        # Preserve complete discovery and class/module grouping; move course
        # tests before long family suites so diagnostics survive a time limit.
        def priority(group):
            ids=planned_ids(group)
            return 0 if ids and all(i.startswith("test_mm110_course_browser.") for i in ids) else 1
        groups=sorted(list(suite),key=priority)
        suite=unittest.TestSuite(groups)
        if sorted(planned_ids(suite))!=sorted(planned):raise RuntimeError("browser discovery inventory changed")
        planned=planned_ids(suite)
    result = unittest.TextTestRunner(verbosity=2, resultclass=ReceiptResult).run(suite)
    from mm110_closure_inventory import native_active_review_packet
    dependency_packet=native_active_review_packet()
    payload = {"checkout": checkout, "suite": args.suite, "tests": result.rows,
               "planned_tests": planned, "tests_run": result.testsRun,
               "suite_success": result.wasSuccessful() and bool(planned)
               and len(planned) == len(set(planned)) == result.testsRun
               and set(planned) == set(result.rows),
               "authority": "RAW_TEST_OBSERVATIONS_NO_PASS"}
    payload=attach_dependency_fingerprints(payload,dependency_packet)
    args.output.write_text(json.dumps(payload, indent=2, sort_keys=True)+"\n", encoding="utf8")
    return 0 if payload["suite_success"] else 1

if __name__ == "__main__":
    sys.exit(main())
