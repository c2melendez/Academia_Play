import sys
import unittest
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stem"))
import implementation_audit as audit
from closure_vigence import digest


class BrowserTests(unittest.TestCase):
    def test_exact_successor_and_isolation(self):
        for member, pins in audit.ADM12_INPUTS.items():
            tree = {}
            for source in (audit.ADM01_INPUTS, audit.ADM02_SHARED, audit.ADM02_INPUTS,
                           audit.ADM03_INPUTS, audit.ADM04_INPUTS, audit.ADM05_INPUTS,
                           audit.ADM06_INPUTS, audit.ADM07_INPUTS, audit.adm_stem08.INPUTS,
                           audit.adm_stem09.INPUTS, audit.ADM10_INPUTS, audit.ADM11_INPUTS,
                           audit.ADM12_INPUTS):
                tree.update(source[member])
            for n in range(1, 13):
                self.assertEqual(audit.adm_instrument_delta(member, n, tree), [])
            self.assertFalse(audit.adm12_revision(member, audit.ADM11_INPUTS[member][audit.ADM_MATRIX]))
            for path in pins:
                delta = tree | {path: "0"*40}
                if path == audit.ADM_MATRIX:
                    self.assertFalse(audit.adm12_revision(member, delta[path]))
                else:
                    self.assertEqual([path], audit.adm_instrument_delta(member, 12, delta))

    def test_m4_exact_union(self):
        lines = [f"M4_AUDIT_RESULT {k} exit=0" for k in sorted(audit.ADM12_M4)]
        self.assertEqual(audit.adm12_workers(True, lines[::-1]), {"audits": 9})
        for bad in [lines[:-1], lines + lines[:1], lines + ["Missing isolated M4 receipt: cell-r2"],
                    lines[:-1] + [lines[-1][:-1]+"7"]]:
            with self.assertRaises(ValueError):
                audit.adm12_workers(True, bad)

    def test_matching_counts_do_not_hide_worker_failure(self):
        lanes = [dict(lane=k, ids=n, paths=8*n, seconds=3) for k, n in
                 (("espanol", 20), ("naturales", 12), ("matematicas", 18))]
        summary = dict(results=lanes, errors=[], paths=400, installations=1, seconds=7, semantic_pass=0)
        lines = ["ADM_R98_LANE "+json.dumps(x) for x in lanes] + ["ADM_R98_SUMMARY "+json.dumps(summary)]
        lines += [f"ADM_R{n}_PUBLISHED " + json.dumps(dict(ids=150, paths=1200, new_pass=0))
                  for n in (146, 184)]
        self.assertEqual(audit.adm12_workers(False, lines)["paths"], 2800)
        for bad in [lines[1:], lines[:-1], lines + ["ADM_R98_FAILURE {}"], lines + lines[:1]]:
            with self.assertRaises(ValueError):
                audit.adm12_workers(False, bad)

    def test_archive_rejects_missing_duplicate_substitute_and_failed_rows(self):
        sha = "a"*40
        rows = [dict(id=n, checks=["A"]) for n in range(9)]
        parts = {str(i): [1, len(rows), digest(rows)] for i in range(9)}
        data = {k: dict(sha=sha, results=rows) for k in parts}
        self.assertEqual(audit.adm12_compare(parts, data, sha, 1, True), 81)
        for row in [dict(sha="b"*40), dict(status="FAIL"), dict(issues=["error"]),
                    dict(results=rows[:-1]+rows[:1]), dict(new_pass=1)]:
            with self.assertRaises(ValueError):
                audit.adm12_compare(parts, data | {"1": data["1"] | row}, sha, 1, True)
        del data["1"]
        with self.assertRaises(ValueError):
            audit.adm12_compare(parts, data, sha, 1, True)
