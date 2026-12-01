"""Independent exact fixtures; guided evidence cannot promote curricular mastery."""
import json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_guided_bridges import GROUPS,Store,exact
FIXTURES={
  "F01": {
    "prediction": "21",
    "rows": [
      "6",
      "15",
      "21"
    ],
    "withdrawal": "20"
  },
  "F02": {
    "prediction": "2",
    "rows": [
      "0",
      "4",
      "0",
      "-5"
    ],
    "withdrawal": "1"
  },
  "F03": {
    "prediction": "-8",
    "rows": [
      "2",
      "-8",
      "9"
    ],
    "withdrawal": "5"
  },
  "F04": {
    "prediction": "5",
    "rows": [
      "2",
      "8",
      "-3",
      "-12"
    ],
    "withdrawal": "-13"
  },
  "F05": {
    "prediction": "6",
    "rows": [
      "1",
      "3",
      "3",
      "9"
    ],
    "withdrawal": "-14"
  },
  "F06": {
    "prediction": "2",
    "rows": [
      "2",
      "3",
      "6",
      "9"
    ],
    "withdrawal": "-3"
  },
  "F07": {
    "prediction": "9",
    "rows": [
      "2",
      "4",
      "7",
      "14",
      "9"
    ],
    "withdrawal": "2"
  },
  "F08": {
    "prediction": "2",
    "rows": [
      "3",
      "-2",
      "1"
    ],
    "withdrawal": "7"
  },
  "F09": {
    "prediction": "1",
    "rows": [
      "2",
      "-5",
      "3",
      "5"
    ],
    "withdrawal": "6"
  },
  "F10": {
    "prediction": "2",
    "rows": [
      "2",
      "3",
      "2",
      "1"
    ],
    "withdrawal": "4"
  },
  "F11": {
    "prediction": "10/3",
    "rows": [
      "5/6",
      "1/4",
      "4",
      "10/3"
    ],
    "withdrawal": "4/5"
  },
  "F12": {
    "prediction": "6",
    "rows": [
      "-6",
      "36",
      "6"
    ],
    "withdrawal": "11"
  },
  "F13": {
    "prediction": "6",
    "rows": [
      "7",
      "-1",
      "1",
      "0",
      "-1",
      "6"
    ],
    "withdrawal": "9"
  }
}
class GuidedBridges(unittest.TestCase):
    def test_exact_contracts_and_design_anchors(self):
        trace=json.loads((ROOT/"docs/mm110/MM110_DESIGN_TRACE.json").read_text(encoding="utf8"))
        rows={f["objective_id"]:f for f in trace["families"]}
        self.assertEqual(set(FIXTURES),set(GROUPS))
        self.assertEqual(13,len(GROUPS))
        for f,g in GROUPS.items():
            with self.subTest(f=f):
                k=FIXTURES[f]
                self.assertIn(g["anchor"],rows[g["objective"]]["design_requirements"])
                self.assertEqual(k["prediction"],str(exact(g["prediction"]["expr"])))
                self.assertEqual(k["rows"],[str(exact(r["expr"])) for r in g["rows"]])
                self.assertEqual(k["withdrawal"],str(exact(g["withdrawal"]["expr"])))
    def test_all_phases_and_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"bridge.sqlite"
            for f,g in GROUPS.items():
                with self.subTest(f=f):
                    s=Store(path);k=FIXTURES[f]
                    p=s.start("u",f)
                    self.assertEqual("PREDICT",p["phase"]);self.assertNotIn("rows",p)
                    self.assertNotIn("choices",p);self.assertNotIn("explanation",p)
                    with self.assertRaises(ValueError):s.submit("u",f,"BUILD",{"values":k["rows"]})
                    with self.assertRaises(ValueError):s.submit("u",f,"PREDICT",{"answer":"1/0"})
                    b=s.submit("u",f,"PREDICT",{"answer":"999"})
                    self.assertFalse(b["prediction_accepted"]);self.assertNotIn("values",b)
                    self.assertEqual(b,Store(path).start("u",f))
                    bad=s.submit("u",f,"BUILD",{"values":["999"]*len(k["rows"])})
                    self.assertEqual("BUILD",bad["phase"]);self.assertFalse(any(bad["row_correct"]))
                    self.assertNotIn("values",bad)
                    e=s.submit("u",f,"BUILD",{"values":k["rows"]})
                    self.assertEqual("EXPLAIN",e["phase"]);self.assertNotIn("explanation",e)
                    self.assertEqual("EXPLAIN",s.submit("u",f,"EXPLAIN",{"reason":e["choices"].index(g["choices"][1])})["phase"])
                    reflection=s.submit("u",f,"EXPLAIN",{"reason":e["choices"].index(g["choices"][0])})
                    self.assertEqual("REFLECT",reflection["phase"]);self.assertTrue(reflection["explanation"])
                    w=s.submit("u",f,"REFLECT",{})
                    self.assertEqual("WITHDRAW",w["phase"]);self.assertNotIn("rows",w)
                    self.assertNotIn("choices",w);self.assertNotIn("stimulus",w);self.assertNotIn("explanation",w)
                    d=s.submit("u",f,"WITHDRAW",{"answer":k["withdrawal"]})
                    self.assertEqual("DONE",d["phase"]);self.assertTrue(d["withdrawal_accepted"])
                    self.assertFalse(d["eligible_evidence"]);self.assertTrue(d["training_only"])
                    self.assertEqual(d,Store(path).start("u",f))
                    self.assertEqual("PREDICT",s.start("other",f)["phase"])
                    with self.assertRaises(ValueError):s.submit("u",f,"WITHDRAW",{"answer":k["withdrawal"]})
