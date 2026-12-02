"""Execute the existing suites once; emit per-test observations, never gate PASS."""
import argparse
import json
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
    def addError(self, test, err):
        super().addError(test, err)
        self.rows[test.id()] = "ERROR"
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

def required_modules(module):
    return sorted(set(SHARED).union(
        name for ident in module["acceptance_test_ids"]
        for name in ALIASES.get(ident, (ident,))))

def project(manifest, receipts, checkout):
    """Structural projection only. Receipt contents require provider provenance."""
    by_module = {}
    seen_suites = set()
    for receipt in receipts:
        if receipt["checkout"] != checkout or receipt["suite"] not in SUITES:
            raise ValueError("wrong checkout or suite")
        if receipt["suite"] in seen_suites:
            raise ValueError("duplicate suite")
        seen_suites.add(receipt["suite"])
        for ident, result in receipt["tests"].items():
            by_module.setdefault(ident.split(".")[0], []).append(result)
    both = seen_suites == set(SUITES)
    rows = []
    for module in manifest["modules"]:
        needed = required_modules(module)
        missing = [x for x in needed if x not in by_module]
        adverse = [x for x in needed if x in by_module and any(v != "OK" for v in by_module[x])]
        complete = both and not missing and not adverse and all(
            r["suite_success"] is True for r in receipts)
        rows.append({"module_id": module["module_id"], "required_test_modules": needed,
                     "missing": missing, "non_success": adverse,
                     "observation": "ALL_REQUIRED_OBSERVED" if complete else "OPEN",
                     "gate_authority": "NONE"})
    return {"checkout": checkout, "authority": "DIAGNOSTIC_ONLY_NO_PASS",
            "modules": rows}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run")
    run.add_argument("--suite", choices=SUITES, required=True)
    run.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    checkout = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    folder, pattern = SUITES[args.suite]
    suite = unittest.defaultTestLoader.discover(str(ROOT/folder), pattern=pattern)
    result = unittest.TextTestRunner(verbosity=2, resultclass=ReceiptResult).run(suite)
    payload = {"checkout": checkout, "suite": args.suite, "tests": result.rows,
               "tests_run": result.testsRun,
               "suite_success": result.wasSuccessful() and result.testsRun > 0,
               "authority": "RAW_TEST_OBSERVATIONS_NO_PASS"}
    args.output.write_text(json.dumps(payload, indent=2, sort_keys=True)+"\n", encoding="utf8")
    return 0 if payload["suite_success"] else 1

if __name__ == "__main__":
    sys.exit(main())
