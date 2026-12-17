import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"stem"))
from policy_sentinel import (signals, scan, repair_known, OLD, OLD_NEG, BASE_BUILD, WITNESS, authority_precedence, AUTHORITY_PATHS, AUTHORITY_ORDER)

class SentinelTests(unittest.TestCase):
    def fixture(self, root, drift=False):
        (root/"tests").mkdir()
        (root/"scripts").mkdir()
        (root/WITNESS).write_bytes(("test witness\n"+OLD+"()=>{}\n  const a=syntaxFingerprint(cwd);assert.match(a,/^[a-f0-9]{64}$/);\n"+OLD_NEG+"\n").encode("utf-8"))
        (root/"scripts/qa-module.mjs").write_text("if(s.build!=='"+BASE_BUILD+"')return null;\n")
        (root/"package.json").write_text(json.dumps({"scripts":{"build":BASE_BUILD+" && node scripts/publish-study-c09.mjs"+(" && unknown" if drift else "")}}))
        (root/"scripts/candidate.mjs").write_text("if (registered_pass===439) throw Error('old');\nif (dependency_hashes!==current) throw Error('review');\n")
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

    def test_authority_precedence_local_only_and_foreign_change_inert(self):
        tree={path:"a"*40 for path in AUTHORITY_PATHS.values()}
        result=authority_precedence(tree)
        self.assertEqual(result["precedence"],list(AUTHORITY_ORDER))
        self.assertEqual(result["profile"],"UNI")
        self.assertFalse(result["foreign_norms_activated"])
        self.assertEqual(result["authority"],"AUTHORITY_PRECEDENCE_OBSERVED_NO_PASS")
        unrelated=dict(tree,**{"qa/certification/CONTINUATION_PROMPT.md":"b"*40})
        self.assertEqual(result,authority_precedence(unrelated))
        for kwargs in ({"declared_order":["RUNBOOK","CONSTITUCION","GATES"]},
                       {"profile":"ADM"},{"profile":"SCI"}):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):
                authority_precedence(tree,**kwargs)
        for mutate in (lambda t:t.pop(AUTHORITY_PATHS["GATES"]),
                       lambda t:t.update({AUTHORITY_PATHS["CONSTITUCION"]:"stale"}),
                       lambda t:t.update({AUTHORITY_PATHS["RUNBOOK"]:None})):
            broken=dict(tree);mutate(broken)
            with self.subTest(mutate=mutate),self.assertRaises(ValueError):
                authority_precedence(broken)
