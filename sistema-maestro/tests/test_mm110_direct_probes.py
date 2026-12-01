"""Independent literal fixtures and exhaustive adversarial probe checks."""
import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from mm110_direct_probes import Store,INDEX,GROUPS,grade,exact
import json
FIXTURES={
  "probe-f02-exponent-1": "si",
  "probe-f02-exponent-2": "no",
  "probe-f04-product-1": "7",
  "probe-f04-product-2": "8",
  "probe-f07-divisor-1": "no",
  "probe-f07-divisor-2": "si",
  "probe-f08-zero-1": "no",
  "probe-f08-zero-2": "si",
  "probe-f09-reciprocal-1": "-5/3",
  "probe-f09-reciprocal-2": "2/7",
  "probe-f12-power-1": "-8",
  "probe-f12-power-2": "9",
  "probe-f12-parity-1": "no",
  "probe-f12-parity-2": "si",
  "probe-f12-absolute-1": "8",
  "probe-f12-absolute-2": "7",
  "probe-f12-principal-1": "7",
  "probe-f12-principal-2": "9",
  "probe-f14-reversible-1": "no",
  "probe-f14-reversible-2": "si",
  "probe-f15-zero-product-1": "0",
  "probe-f15-zero-product-2": "no",
  "probe-f20-distance-1": "7",
  "probe-f20-distance-2": "0",
  "probe-f22-endpoint-1": "no",
  "probe-f22-endpoint-2": "si",
  "probe-f25-sign-1": "no",
  "probe-f25-sign-2": "si",
  "probe-f29-coordinates-1": "-4",
  "probe-f29-coordinates-2": "-5",
  "probe-f30-pythagoras-1": "5",
  "probe-f30-pythagoras-2": "13",
  "probe-f31-mean-1": "5/2",
  "probe-f31-mean-2": "3/2",
  "probe-f32-ratio-1": "-3/2",
  "probe-f32-ratio-2": "-5/2",
  "probe-f32-nonzero-1": "no",
  "probe-f32-nonzero-2": "si",
  "probe-f34-proportional-1": "si",
  "probe-f34-proportional-2": "no",
  "probe-f34-dot-1": "0",
  "probe-f34-dot-2": "10",
  "probe-f36-mapping-1": "7",
  "probe-f36-mapping-2": "8",
  "probe-f41-function-parity-1": "par",
  "probe-f41-function-parity-2": "impar",
  "probe-f55-preimage-1": "no",
  "probe-f55-preimage-2": "si",
  "probe-f60-factor-1": "2",
  "probe-f60-factor-2": "1/3",
  "probe-f64-power-law-1": "12",
  "probe-f64-power-law-2": "10",
  "probe-f64-log-domain-1": "no",
  "probe-f64-log-domain-2": "si"
}
class DirectProbes(unittest.TestCase):
    def test_approved_trace_and_separate_inventory(self):
        root=Path(__file__).resolve().parents[1]/"docs/mm110"
        trace=json.loads((root/"MM110_DESIGN_TRACE.json").read_text(encoding="utf8"))
        support=json.loads((root/"MM110_PREREQUISITE_SUPPORT.json").read_text(encoding="utf8"))
        manifest=json.loads((root/"MM110_MANIFEST.json").read_text(encoding="utf8"))
        rows={f["objective_id"]:f for f in trace["families"]}
        refs={e["probe_group"]:t for t in support["targets"] for e in t["supports"] if e.get("probe_group")}
        self.assertEqual(set(GROUPS),set(refs))
        self.assertEqual(27,sum(len(g["components"]) for g in GROUPS.values()))
        for g in GROUPS.values():
            self.assertEqual(g["objective"],refs[g["id"]]["design_objective"])
            self.assertIn(g["design_anchor"],rows[g["objective"]]["design_requirements"])
            for c in g["components"]:self.assertEqual(2,len(c["items"]))
        self.assertFalse(set(INDEX)&{v["item_id"] for a in manifest["activities"] for v in a["variants"]})

    def test_all_independent_answers_and_rationale(self):
        self.assertEqual(set(FIXTURES),set(INDEX))
        self.assertEqual(21,len(GROUPS))
        self.assertEqual(54,len(INDEX))
        self.assertEqual(len(INDEX),len({i["prompt"] for i in INDEX.values()}))
        for key,answer in FIXTURES.items():
            with self.subTest(key=key):
                i=INDEX[key]
                self.assertEqual(answer,str(exact(i)))
                self.assertTrue(grade(i,answer,0)["accepted"])
                self.assertFalse(grade(i,answer,1)["accepted"])
                wrong={"si":"no","no":"si","par":"impar","impar":"par"}.get(answer,"999")
                self.assertFalse(grade(i,wrong,0)["accepted"])
                self.assertFalse(grade(i,answer,0)["eligible_evidence"])
                self.assertEqual("INVALID_INPUT",grade(i,"__import__('os')",0)["status"])
    def test_fresh_recovery_isolation_and_compound_completion(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"probes.sqlite";s=Store(path)
            a=s.start("u","F12")
            self.assertEqual(a,Store(path).start("u","F12"))
            self.assertNotIn("args",a);self.assertNotIn("feedback",a)
            self.assertEqual("INVALID_INPUT",s.submit("u",a["attempt_id"],"bad",0)["status"])
            self.assertEqual(a,s.start("u","F12"))
            key=a["choices"].index(INDEX[a["id"]]["choices"][0])
            self.assertFalse(s.submit("u",a["attempt_id"],"999",key)["accepted"])
            self.assertEqual("REVIEW_AFTER_ATTEMPT",s.report("u")["F12"]["state"])
            b=s.start("u","F12")
            self.assertNotEqual(a["id"],b["id"])
            with self.assertRaises(KeyError):s.submit("other",b["attempt_id"],"9",0)
            for _ in range(4):
                b=s.start("u","F12")
                key=b["choices"].index(INDEX[b["id"]]["choices"][0])
                r=s.submit("u",b["attempt_id"],FIXTURES[b["id"]],key)
                self.assertTrue(r["accepted"]);self.assertFalse(r["eligible_evidence"])
            self.assertEqual("OBSERVED",Store(path).report("u")["F12"]["state"])
            self.assertEqual("NOT_OBSERVED",s.report("other")["F12"]["state"])
            with self.assertRaises(ValueError):s.start("u","F12")
    def test_exhaustion_does_not_promote(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=Store(Path(tmp)/"probes.sqlite")
            for _ in range(2):
                a=s.start("u","F02")
                key=a["choices"].index(INDEX[a["id"]]["choices"][1])
                self.assertFalse(s.submit("u",a["attempt_id"],FIXTURES[a["id"]],key)["accepted"])
            self.assertEqual("EXHAUSTED",s.report("u")["F02"]["state"])
            self.assertTrue(s.report("u")["F02"]["components"][0]["review"])
            self.assertNotIn("review",s.report("other")["F02"]["components"][0])
            with self.assertRaises(ValueError):s.start("u","F02")
