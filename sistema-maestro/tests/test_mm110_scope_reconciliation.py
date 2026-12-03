"""Check bibliographic candidate coverage without granting curricular authority."""
import json,re,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/"docs/mm110"

class ScopeReconciliationTests(unittest.TestCase):
    def test_candidate_is_complete_but_not_adopted(self):
        d=json.loads((ROOT/"MM110_P11_SCOPE_RECONCILIATION.json").read_text(encoding="utf-8"))
        m=json.loads((ROOT/"MM110_MANIFEST.json").read_text(encoding="utf-8"))
        self.assertEqual("ADVISORY_ONLY_NO_SCOPE_CHANGE",d["authority"])
        self.assertEqual("UNKNOWN",d["official_denominator"])
        self.assertEqual("PENDING_HUMAN_APPROVAL",d["adoption_status"])
        books={b["id"]:b for b in d["books"]}
        self.assertEqual(11,len(books))
        self.assertEqual(11,len({b["sha256"] for b in books.values()}))
        for b in books.values():
            self.assertRegex(b["sha256"],r"^[0-9a-f]{64}$")
            self.assertTrue(b["index_locator"])
            self.assertEqual("INDEX_INSPECTED_NOT_LICENSE_OR_DEPTH_APPROVAL",b["scope"])
        expected={o:mod["module_id"] for mod in m["modules"] for o in mod["objective_ids"]}
        self.assertEqual(67,len(expected))
        self.assertEqual(len(expected),len(d["families"]))
        self.assertEqual(expected,{r["objective_id"]:r["module_id"] for r in d["families"]})
        for r in d["families"]:
            self.assertEqual("CANDIDATE_SECTION_ALIGNMENT",r["authority"])
            self.assertEqual("REVIEW_REQUIRED",r["depth_status"])
            self.assertEqual(2,len({a["book_id"] for a in r["book_anchors"]}))
            for a in r["book_anchors"]:
                self.assertIn(a["book_id"],books)
                self.assertTrue(a["locator"])
        self.assertEqual({"C5-COMPLEX","C5-SYSTEMS","C5-CURRENT"},{q["id"] for q in d["scope_questions"]})
        for q in d["scope_questions"]:
            self.assertEqual("REVIEW_REQUIRED",q["status"])
            self.assertEqual("UNKNOWN",q["official_scope"])
            self.assertTrue(set(q["related_objectives"])<=set(expected))
        self.assertEqual("REVIEW_REQUIRED",m["courses"][0]["review_status"])

    def test_depth_policy_preserves_reference_roles_and_scope(self):
        d=json.loads((ROOT/"MM110_P11_SCOPE_RECONCILIATION.json").read_text(encoding="utf-8"))
        p=d["depth_policy"]
        books={b["id"]:b for b in d["books"]}
        source_ids={x["id"] for x in d["source_observations"]}
        self.assertEqual("OWNER_PEDAGOGICAL_POLICY_NO_GATE_PROMOTION",p["authority"])
        self.assertEqual("UNVERIFIED_THIRD_PARTY_COURSE_COPIES",p["official_authority"])
        self.assertEqual(9,p["primary_text"]["assigned_edition"])
        self.assertEqual(11,p["primary_text"]["available_edition"])
        self.assertEqual("SULAT11",p["primary_text"]["available_book_id"])
        self.assertIn(p["primary_text"]["available_book_id"],books)
        self.assertEqual("COMPARATIVE_PROXY_NOT_VERIFIED_EQUIVALENT",p["primary_text"]["edition_relationship"])
        self.assertEqual("SW13",p["support_text"]["book_id"])
        self.assertIn(p["support_text"]["book_id"],books)
        self.assertEqual(13,p["support_text"]["edition"])
        for role in ("primary_text","support_text"):
            self.assertTrue(set(p[role]["evidence_ids"])<=source_ids)
        self.assertEqual(["NUCLEO","ENRIQUECIMIENTO","NUEVO_ALCANCE"],p["classification"])
        self.assertIs(p["section_body_review_required"],True)
        self.assertIs(p["scope_change_requires_existing_approval"],True)
        self.assertIs(p["depth_ambiguity_alone_requires_approval"],False)
        self.assertEqual("UNKNOWN",d["official_denominator"])

    def test_p14_scope_sources_do_not_promote_authority(self):
        d=json.loads((ROOT/"MM110_P11_SCOPE_RECONCILIATION.json").read_text(encoding="utf-8"))
        by_id={o["id"]:o for o in d["source_observations"]}
        self.assertEqual(len(by_id),len(d["source_observations"]))
        self.assertEqual("THIRD_PARTY_COURSE_COPY",by_id["P14-S2026-VS"]["provenance"])
        self.assertEqual("INSTITUTIONAL_CATALOG_IDENTITY_ONLY",by_id["P14-UNAH-IDENTITY"]["provenance"])
        for q in d["scope_questions"]:
            self.assertIn("P14-S2026-VS",q["evidence"])
            self.assertTrue(set(q["evidence"])<=set(by_id)|{b["id"] for b in d["books"]})
            self.assertEqual("UNKNOWN",q["official_scope"])
            self.assertEqual("REVIEW_REQUIRED",q["status"])
        self.assertEqual("UNKNOWN",d["official_denominator"])
        self.assertEqual("PENDING_HUMAN_APPROVAL",d["adoption_status"])
