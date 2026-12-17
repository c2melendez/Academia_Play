"""Additional v4.1 negative tests for gate semantics and checkpoint validation."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_academia_play import validate_continuity, validate_event, validate_gate


def fixture(name):
    return json.loads((ROOT / "examples" / name).read_text(encoding="utf-8"))


class TestV41Operational(unittest.TestCase):
    def test_valid_continuity(self):
        root = ROOT.parents[0] / "continuity.json"
        self.assertEqual(validate_continuity(json.loads(root.read_text())), [])

    def test_design_approval_requires_revision(self):
        root = ROOT.parents[0] / "continuity.json"
        x = json.loads(root.read_text())
        x["course_design_status"] = "DESIGN_APPROVED"
        x["approved_design_revision"] = None
        self.assertTrue(validate_continuity(x))

    def test_valid_event(self):
        self.assertEqual(validate_event(fixture("execution_event.json")), [])

    def test_invalid_event_level(self):
        x = fixture("execution_event.json")
        x["evidence_level"] = "E99"
        self.assertTrue(validate_event(x))

    def test_lab_not_applicable_needs_reason(self):
        x = fixture("gate.json")
        x["gate_id"] = "G-LAB"
        x["result"] = "NOT_APPLICABLE"
        x["limitations"] = []
        self.assertTrue(validate_gate(x))
        x["limitations"] = ["No se requiere laboratorio en objetivo textual sin simulacion."]
        self.assertEqual(validate_gate(x), [])

    def test_oracle_not_applicable_disallowed(self):
        x = fixture("gate.json")
        x["gate_id"] = "G-ORACLE"
        x["result"] = "NOT_APPLICABLE"
        self.assertTrue(validate_gate(x))

    def test_manual_a11y_pass_needs_reviewer(self):
        x = fixture("gate.json")
        x.update({"gate_id": "G-A11Y-MANUAL",
                  "result": "PASS", "evidence_level": "E1",
                  "commands": ["manual acceptance"],
                  "logs": ["evidence/a11y-test.json"],
                  "reviewer": "unassigned"})
        self.assertTrue(validate_gate(x))

    def test_human_certification_not_automatic(self):
        x = fixture("gate.json")
        x.update({"gate_id": "G-ACADEMIC", "result": "PASS",
                  "evidence_level": "E1", "commands": ["self-attest"],
                  "logs": ["synthetic"], "reviewer": "agent"})
        self.assertTrue(validate_gate(x))

    def test_checkpoint_rejects_missing_render_id(self):
        root = ROOT.parents[0] / "continuity.json"
        x = json.loads(root.read_text())
        x["render_service_id"] = None
        self.assertTrue(validate_continuity(x))

class StemCheckpointTests(unittest.TestCase):
    def setUp(self):
        from stem_continuity import FIELD
        self.cp=json.loads((ROOT.parents[0]/"continuity.json").read_text())
        self.event=copy.deepcopy(self.cp[FIELD]["events"][0])

    def resign(self,event):
        from stem_continuity import digest
        event["event_sha256"]=digest({k:v for k,v in event.items() if k!="event_sha256"})
        return event

    def test_persisted_review_only_checkpoint_and_corruption(self):
        from stem_continuity import FIELD,checkpoint_summary
        self.assertEqual(validate_continuity(self.cp),[])
        r=checkpoint_summary(self.cp)
        self.assertEqual(r["status"],"DURABLE_OBSERVATION_ONLY")
        members={"c2melendez/desafio-gramatical","c2melendez/academia-paa-phuma"}
        def identities(rows):
            return [(x["repository"],x["stem"]) for x in rows]
        self.assertCountEqual(identities(self.event["cells"]),
                              [(repo,n) for repo in members for n in ("STEM-01","STEM-04")])
        self.assertCountEqual(identities(r["scopes"]),
                              [(repo,f"STEM-{n:02d}") for repo in members for n in range(1,9)])
        bad=copy.deepcopy(self.cp)
        latest=bad[FIELD]["events"][-1]
        latest["cells"]=[x for x in latest["cells"] if x["stem"]!="STEM-07" or x["repository"].endswith("phuma")]
        self.resign(latest)
        self.assertTrue(validate_continuity(bad))
        self.assertFalse(r["live_validity_verified"])
        self.assertFalse(r["reuse_authorized"])
        for change in (
            lambda e:e["source"].update(digest="fake"),
            lambda e:e["cells"][0]["graph"].update(complete_acceptance_boundary=True),
            lambda e:e["cells"].append(e["cells"][0]),
            lambda e:e.update(authority="MAIN_OBSERVATION_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH"),
            lambda e:e["cells"][-1]["native_receipt"].update(checkout="b"*40),
            lambda e:e["cells"][0].update(observed_head="b"*40),
        ):
            bad=copy.deepcopy(self.cp);e=bad[FIELD]["events"][0];change(e)
            self.resign(e)
            self.assertTrue(validate_continuity(bad))
        bad=copy.deepcopy(self.cp);bad[FIELD]["events"][0]["cells"][0]["next_action"]="tampered"
        self.assertTrue(validate_continuity(bad))

    def test_append_is_cas_bound_and_preserves_legacy_fields(self):
        from stem_continuity import FIELD,append_checkpoint,git_blob
        old=copy.deepcopy(self.cp);old.pop(FIELD)
        raw=json.dumps(old,ensure_ascii=False).encode()
        e=copy.deepcopy(self.event)
        e["writer"].update(expected_head="a"*40,expected_continuity_blob=git_blob(raw),branch="stem/test")
        self.resign(e)
        result=append_checkpoint(raw,e,observed_head="a"*40,observed_branch="stem/test")
        self.assertEqual({k:v for k,v in result.items() if k!=FIELD},old)
        self.assertEqual(validate_continuity(result),[])
        for head,branch,changed in (("b"*40,"stem/test",raw),("a"*40,"other",raw),("a"*40,"stem/test",raw+b" ")):
            with self.assertRaises(ValueError):append_checkpoint(changed,e,observed_head=head,observed_branch=branch)
        next_raw=json.dumps(result,ensure_ascii=False).encode()
        second=copy.deepcopy(e);second["previous_event_sha256"]=e["event_sha256"]
        second["writer"].update(expected_head="b"*40,expected_continuity_blob=git_blob(next_raw))
        self.resign(second)
        with self.assertRaises(ValueError):append_checkpoint(next_raw,second,observed_head="b"*40,observed_branch="stem/test")
        second["source"]["run_id"]+=1;second["source"]["artifact_id"]+=1;self.resign(second)
        final=append_checkpoint(next_raw,second,observed_head="b"*40,observed_branch="stem/test")
        self.assertEqual(final[FIELD]["events"][0],e)
        self.assertEqual(len(final[FIELD]["events"]),2)
        bad=copy.deepcopy(final);bad[FIELD]["events"][1]["previous_event_sha256"]="f"*64;self.resign(bad[FIELD]["events"][1])
        self.assertTrue(validate_continuity(bad))

if __name__ == "__main__":
    unittest.main()
