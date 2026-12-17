import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"stem"))
from policy_sentinel import (signals, scan, repair_known, OLD, OLD_NEG, BASE_BUILD, WITNESS)

class SentinelTests(unittest.TestCase):
    def fixture(self, root, drift=False):
        (root/"tests").mkdir()
        (root/"scripts").mkdir()
        # Exact-byte comparisons in the sentinel require LF on every platform;
        # Windows text mode would otherwise translate "\n" to CRLF.
        (root/WITNESS).write_text("test witness\n"+OLD+"()=>{}\n  const a=syntaxFingerprint(cwd);assert.match(a,/^[a-f0-9]{64}$/);\n"+OLD_NEG+"\n",newline="\n")
        (root/"scripts/qa-module.mjs").write_text("if(s.build!=='"+BASE_BUILD+"')return null;\n",newline="\n")
        (root/"package.json").write_text(json.dumps({"scripts":{"build":BASE_BUILD+" && node scripts/publish-study-c09.mjs"+(" && unknown" if drift else "")}}),newline="\n")
        (root/"scripts/candidate.mjs").write_text("if (registered_pass===439) throw Error('old');\nif (dependency_hashes!==current) throw Error('review');\n",newline="\n")
        subprocess.run(["git","init","-q",str(root)],check=True)
        subprocess.run(["git","-C",str(root),"add","."],check=True)
        subprocess.run(["git","-C",str(root),"-c","user.name=Test","-c","user.email=test@example.invalid","commit","-qm","fixture"],check=True)
    def test_alerts_without_promotion(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()
            self.fixture(root)
            r=scan(root)
            self.assertTrue(r["scope_complete"])
            self.assertEqual(r["scanned"],3)
            self.assertEqual(r["known_repair"]["state"],"KNOWN_REPAIR_AVAILABLE")
            self.assertIn("DEP-01",{x["rule"] for x in r["findings"]})
            self.assertIn("DEP-04",{x["rule"] for x in r["findings"]})
            self.assertIn(OLD,(root/WITNESS).read_text())
            self.assertTrue(all(x["disposition"]=="REVIEW_NOT_VIOLATION" for x in r["findings"]))
    def test_guarded_repair_idempotent(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()
            self.fixture(root)
            gate=(root/"scripts/qa-module.mjs").read_bytes()
            r=repair_known(root,True)
            self.assertEqual(r["state"],"REPAIRED_REQUIRES_NATIVE_CI")
            self.assertEqual(r["new_pass"],0)
            self.assertFalse(r["gate_removed"])
            self.assertIn("publish-study-c09.mjs",(root/WITNESS).read_text())
            self.assertNotIn(OLD,(root/WITNESS).read_text())
            self.assertEqual(gate,(root/"scripts/qa-module.mjs").read_bytes())
            self.assertEqual(repair_known(root,True)["state"],"NOT_APPLICABLE_OR_ALREADY_REPAIRED")
    def test_unknown_build_not_repaired(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve()
            self.fixture(root,True)
            before=(root/WITNESS).read_bytes()
            self.assertEqual(repair_known(root,True)["state"],"NOT_APPLICABLE_OR_ALREADY_REPAIRED")
            self.assertEqual(before,(root/WITNESS).read_bytes())
    def test_comments_not_findings(self):
        self.assertEqual(signals("x.js","// registered_pass===439\n# count == 150"),[])
