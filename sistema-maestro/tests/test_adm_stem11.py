import hashlib
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stem"))
import implementation_audit as audit


class BatchTests(unittest.TestCase):
    def test_successor_pins_and_control_identity(self):
        for member, pins in audit.ADM11_INPUTS.items():
            tree = {}
            for source in (audit.ADM01_INPUTS, audit.ADM02_SHARED, audit.ADM02_INPUTS,
                           audit.ADM03_INPUTS, audit.ADM04_INPUTS, audit.ADM05_INPUTS,
                           audit.ADM06_INPUTS, audit.ADM07_INPUTS, audit.adm_stem08.INPUTS,
                           audit.adm_stem09.INPUTS, audit.ADM10_INPUTS, audit.ADM11_INPUTS):
                tree.update(source[member])
            for n in range(1, 12):
                self.assertEqual(audit.adm_instrument_delta(member, n, tree), [])
            for path in pins:
                changed = tree | {path: "0"*40}
                if path == audit.ADM_MATRIX:
                    self.assertFalse(audit.adm11_revision(member, changed[path]))
                else:
                    self.assertEqual([path], audit.adm_instrument_delta(member, 11, changed))
            title = audit.ADM11_CONTROLS[member]
            self.assertIn(title, audit.adm_controls("ok 1 - " + title))
            self.assertNotIn(title, audit.adm_controls("ok 1 - " + title + " # SKIP"))

    def test_union_and_decisions(self):
        for play in (True, False):
            key = "content_sha256" if play else "content_hash"
            h = "a"*64
            mode = "quiz" if play else "simulacro"
            level = "basico"
            scope = "A" if play else '["x","y","z","basico"]'
            item = dict(id="a", content_sha256=h)
            batch = dict(scope=scope, family=None, stage="REPAIR", criteria=["B"], items=[item])
            lane = dict(writer_scope='["x","y","z"]', serial_batch_indices=[0])
            part = dict(mode=mode, level=level, ids=["a"], size=1, criteria=["B"])
            decisions = [["a", h, scope, "REPAIR", None, ["B"], mode, level, "REPAIR"]]
            sha = hashlib.sha256(json.dumps(decisions, separators=(",", ":")).encode()).hexdigest()
            e = dict(id="a", area="x", topic="y", subtopic="z", level=level, queue="REVIEW")
            e[key] = h
            record = dict(e, decision="REPAIR")
            plan = dict(authority="WORK_BATCHES_ONLY_NO_PASS_NO_REUSE", new_pass=0, batch_limit=450,
                        unique_ids=1, batches=[batch], preserved=0, adm_operational=dict(writer_lanes=[lane]))
            receipt = dict(authority="PREPARATION_ONLY_NO_PASS_NO_REUSE", new_pass=0,
                           shared_decisions=False, unique_ids=1, recovered=0, decisions_sha256=sha,
                           partitions=[part])
            front = dict(entries=[e], block_id="A", production_batches=plan, stem11=receipt,
                         adjudication=dict(new_pass=0, criteria_revision="7.11", records=[record]))
            self.assertEqual(1, audit.adm11_front(front, play)["active"])
            cases = [(receipt, "shared_decisions", True), (receipt, "partitions", []),
                     (part, "ids", ["b"]), (record, "decision", "HOLD"), (item, "content_sha256", "b"*64),
                     (plan, "batches", [batch, batch]), (plan, "batches", []), (plan, "batch_limit", 451),
                     (receipt, "recovered", 1), (receipt, "new_pass", 1), (part, "level", "otro")]
            if not play:
                cases.append((lane, "serial_batch_indices", []))
            for target, field, value in cases:
                old = target[field]
                target[field] = value
                with self.subTest(play=play, field=field), self.assertRaises(ValueError):
                    audit.adm11_front(front, play)
                target[field] = old

    def test_compatibility_requires_reviewed_baseline_and_exact_index(self):
        q = dict(criterion_evidence_index=[])
        with self.assertRaisesRegex(ValueError, "different STEM-05 reference"):
            audit.adm05_observation("SIM", q, "a"*40, dict(dependency_sha256="b"*64), successor11=True)
        ref = dict(dependency_sha256="533920f47f02e69c7e95a73ceba2bfdc23bfe77512a6569b190e9799fb0e0bad")
        with self.assertRaisesRegex(ValueError, "unreviewed A-H evidence"):
            audit.adm05_observation("SIM", q, "a"*40, ref, successor11=True)
        for member in ("SIM", "PLAY"):
            tree = audit.ADM11_INPUTS[member]
            self.assertTrue(audit.adm10_revision(member, tree[audit.ADM_MATRIX]))
            self.assertFalse(audit.adm11_revision(member, audit.ADM10_INPUTS[member][audit.ADM_MATRIX]))
