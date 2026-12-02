"""Fail-closed observation projection, independent of provider authenticity."""
import io,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_acceptance_receipts import ReceiptResult,required_modules,project,SUITES

class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.manifest=json.loads((ROOT/"docs/mm110/MM110_MANIFEST.json").read_text(encoding="utf8"))
        self.sha="a"*40
    def test_all_manifest_references_resolve(self):
        actual={p.stem for d in ("tests","pilot") for p in (ROOT/d).glob("test*.py")}
        for m in self.manifest["modules"]:
            self.assertFalse(set(required_modules(m))-actual,m["module_id"])
    def test_missing_and_adverse_never_close(self):
        names={n for m in self.manifest["modules"] for n in required_modules(m)}
        receipts=[{"checkout":self.sha,"suite":"contracts","suite_success":True,
                   "tests":{n+".Fixture.test_case":"OK" for n in names if not n.endswith("_browser")}},
                  {"checkout":self.sha,"suite":"browser","suite_success":True,
                   "tests":{n+".Fixture.test_case":"OK" for n in names if n.endswith("_browser")}}]
        rows=project(self.manifest,receipts,self.sha)["modules"]
        self.assertEqual(10,len(rows))
        self.assertTrue(all(r["observation"]=="ALL_REQUIRED_OBSERVED" and r["gate_authority"]=="NONE" for r in rows))
        self.assertTrue(all(r["observation"]=="OPEN" for r in project(self.manifest,receipts[:1],self.sha)["modules"]))
        receipts[0]["tests"]["test_mm110_guided_bridges.Fixture.test_case"]="SKIPPED"
        self.assertTrue(all(r["observation"]=="OPEN" for r in project(self.manifest,receipts,self.sha)["modules"]))
        with self.assertRaises(ValueError):project(self.manifest,receipts,"b"*40)
        with self.assertRaises(ValueError):project(self.manifest,receipts+receipts[:1],self.sha)
    def test_subtest_failure_is_not_success(self):
        class Fixture(unittest.TestCase):
            def runTest(self):
                with self.subTest(value=1):self.assertEqual(1,2)
                with self.subTest(value=2):self.assertEqual(2,2)
        result=unittest.TextTestRunner(stream=io.StringIO(),resultclass=ReceiptResult).run(Fixture())
        self.assertFalse(result.wasSuccessful())
        self.assertEqual(["FAIL"],list(result.rows.values()))
