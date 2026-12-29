import base64
import hashlib
from unittest.mock import patch
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"stem"))
from implementation_audit import REPOS,MASTER,PACE,PAIR,policy_check,derive_cell,summarize_cells,tree_at,read_text,contract_review,license_scope,REVIEWED_CANONICAL,REVIEWED_ENTRIES,LOCAL_AUTHORITY,PROMPT,SCI_PROMPT,verify_supplementary_pin,DIRECTIVE,HISTORICAL_WITNESSES,CONTRACT_PATHS,REVIEWED_PIN_BASES,reviewed_entry,PAIR_SOURCES

A="a"*40
B="b"*40
UNI_PROFILE_TEXT={
 "sistema-maestro/stem/v2.2/PROMPT_UNI.md":"perfil UNI v2.2 revisado\n",
 "sistema-maestro/stem/v2.2/PROMPT_MAESTRO.md":"perfil STEM v2.2 revisado\n",
}


def uni_links():
    import contextlib
    import implementation_audit as m
    pins={path:(m.UNI_V6_URL_PINS[path][0], blob(UNI_PROFILE_TEXT[path])["sha"])
          for path in m.UNI_V6_URL_PINS}
    return patch.dict(m.UNI_V6_URL_PINS, pins)
def blob(s):
    raw=s.encode()
    return {"sha":hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest(),
            "encoding":"base64","content":base64.b64encode(raw).decode()}

class ImplementationAuditTests(unittest.TestCase):
    def test_complete_matrix_and_no_closure_by_filename(self):
        rows=[derive_cell(m,i,(),{m:{}},None,None,{},A) for m in REPOS for i in range(1,9)]
        self.assertEqual(sum(summarize_cells(rows).values()),40)
        self.assertEqual(summarize_cells(rows)["IMPLEMENTADO"],0)
        with self.assertRaises(ValueError):summarize_cells(rows[:-1])
        with self.assertRaises(ValueError):summarize_cells(rows[:-1]+[rows[0]])

    def test_extended_75_matrix_preserves_legacy_40_and_fails_closed(self):
        from implementation_audit import summarize_matrix
        rows=[derive_cell(m,i,(),{m:{}},None,None,{},A) for m in REPOS for i in range(1,16)]
        matrix=summarize_matrix(rows)
        self.assertEqual((matrix["base_total"],matrix["extended_total"],matrix["total"]),(40,35,75))
        self.assertEqual(sum(matrix["counts"].values()),75)
        self.assertEqual(sum(matrix["counts_extended"].values()),35)
        self.assertEqual(matrix["counts_extended"]["IMPLEMENTADO"],0)
        self.assertEqual(matrix["counts_base"]["IMPLEMENTADO"],0)
        with self.assertRaises(ValueError):summarize_matrix(rows[:-1])
        with self.assertRaises(ValueError):summarize_matrix(rows[:-1]+[rows[0]])
        bad=rows[:-1]+[dict(rows[0],stem="STEM-09")]
        with self.assertRaises(ValueError):summarize_matrix(bad)
        bad=[dict(x,state="PASS") for x in rows]
        with self.assertRaises(ValueError):summarize_matrix(bad)
        bad=[dict(x,repository="other/repo") for x in rows]
        with self.assertRaises(ValueError):summarize_matrix(bad)
        self.assertEqual(derive_cell("AP",9,(),{"AP":{}},None,None,{},A)["state"],"NO_VERIFICADO")
        cell=derive_cell("AP",9,(),{"UNI":{p:A for p in ("sistema-maestro/stem/uni_receipts.py","sistema-maestro/scripts/mm110_acceptance_receipts.py","sistema-maestro/tests/test_stem_uni_receipts.py","sistema-maestro/tests/test_mm110_acceptance_receipts.py")}},None,None,{},A)
        self.assertEqual(cell["state"],"PARCIAL")
        self.assertFalse(cell["closure_authorized"])

    def test_uni_matrix_row_uses_curriculum_head_not_coordinator_main(self):
        from implementation_audit import matrix_cell_head, summarize_matrix
        heads={"AP":A,"UNI":B,"PLAY":A,"SIM":A,"LITE":A,"PLUS":A}
        branches={"AP":"main","UNI":"curriculum/mm110","PLAY":"main","SIM":"main",
                  "LITE":"qa/syntax-audit-in625-a1","PLUS":"qa/syntax-audit-in625-a1"}
        rows=[]
        for member in REPOS:
            for number in range(1,16):
                cell_head=matrix_cell_head(member,heads,branches)
                cell=derive_cell(member,number,(),{member:{}},None,None,{},cell_head)
                cell["branch"]="curriculum/mm110" if member=="AP" else branches[member]
                rows.append(cell)
        matrix=summarize_matrix(rows,heads,branches)
        self.assertEqual(matrix["uni_consumer"],
                         {"repository":REPOS["AP"],"branch":"curriculum/mm110",
                          "expected_branch":"curriculum/mm110","coordinator_branch":"main",
                          "identity":"MATCHED","head":B,"cells":15})
        self.assertTrue(all(x["head"]==B and x["branch"]=="curriculum/mm110"
                            for x in rows if x["repository"]==REPOS["AP"]))

    def test_uni_matrix_rejects_coordinator_head_or_wrong_consumer_branch(self):
        from implementation_audit import matrix_cell_head, summarize_matrix
        heads={"AP":A,"UNI":B,"PLAY":A,"SIM":A,"LITE":A,"PLUS":A}
        branches={"AP":"main","UNI":"curriculum/mm110","PLAY":"main","SIM":"main",
                  "LITE":"qa/syntax-audit-in625-a1","PLUS":"qa/syntax-audit-in625-a1"}
        rows=[]
        for member in REPOS:
            for number in range(1,16):
                cell_head=A if member=="AP" else heads[member]
                cell=derive_cell(member,number,(),{member:{}},None,None,{},cell_head)
                cell["branch"]="curriculum/mm110" if member=="AP" else branches[member]
                rows.append(cell)
        with self.assertRaises(ValueError):
            summarize_matrix(rows,heads,branches)
        self.assertEqual(matrix_cell_head("AP",heads,{**branches,"UNI":"main"}),B)
        wrong_branch_rows=[]
        for member in REPOS:
            for number in range(1,16):
                cell=derive_cell(member,number,(),{member:{}},None,None,{},matrix_cell_head(member,heads,branches))
                cell["branch"]="main" if member=="AP" else branches[member]
                wrong_branch_rows.append(cell)
        self.assertEqual(summarize_matrix(wrong_branch_rows,heads,{**branches,"UNI":"main"})["uni_consumer"]["identity"],
                         "REVIEW_REQUIRED")
        self.assertIsNone(matrix_cell_head("AP",{"AP":A},branches))

    def test_uni_sac_drives_advisory_work_only_for_the_observed_head(self):
        from implementation_audit import observation

        capture = {"branches": [{"branch": "main", "head": A}],
                   "uni_work_selection": {"checkout": B, "course": "unah-mm110",
                                          "dispatch_authorized": False}}
        for action, expected in (("MEASURE_AND_CONTINUE", "Recuperar ventanas"),
                                 ("REVIEW_SAC", "Revisar las acciones SAC")):
            capture["uni_work_selection"]["action"] = action
            current = observation("AP", A, {}, {}, capture, {}, B)
            cell = derive_cell("AP", 8, (), {"AP": {}}, None, current, {}, A)
            self.assertTrue(cell["next_action"].startswith(expected))
            self.assertFalse(cell["closure_authorized"])
        stale = observation("AP", A, {}, {}, capture, {}, A)
        self.assertNotIn("uni_work_selection", stale)
        self.assertEqual("Automatizar ventanas auténticas y medir suficiencia macro",
                         derive_cell("AP", 8, (), {"AP": {}}, None, stale, {}, A)["next_action"])

    def test_uni_v6_accepts_exact_pins_only_for_the_curricular_profile(self):
        from implementation_audit import UNI_V6_DEPS, UNI_V6_LOCAL, UNI_V6_SAC

        root = Path(__file__).resolve().parents[2]
        canonical = {path: expected for path, (_, expected) in UNI_V6_DEPS.items()}
        tree = {**UNI_V6_LOCAL, **canonical, "continuity.json": A}
        # The positive witness is the reviewed v6.1 entry, now the real consumer
        # file. Negative controls must still reject a later candidate.
        from implementation_audit import UNI_V6_ENTRY
        entry = blob((root / PROMPT).read_text(encoding="utf-8"))
        self.assertEqual(UNI_V6_ENTRY, entry["sha"])
        stale = False

        def get(repo, path):
            if path.startswith("compare/"):
                return {"merge_base_commit": {"sha": A if stale else path[8:].split("...")[0]}}
            name = path.removeprefix("contents/").split("?", 1)[0]
            if name == PROMPT:
                return entry
            if name in UNI_PROFILE_TEXT:
                return blob(UNI_PROFILE_TEXT[name])
            return blob((root / name).read_text(encoding="utf-8"))

        policy = policy_check(get, "UNI", REPOS["AP"], B, UNI_V6_SAC, canonical)
        self.assertEqual("UNI_V6", policy["profile"])
        self.assertNotIn("profile", policy_check(get, "AP", REPOS["AP"], B, UNI_V6_SAC, canonical))

        def review(local=tree, upstream=canonical, current_policy=policy):
            return contract_review(get, "UNI", B, UNI_V6_SAC, local, upstream, current_policy, {})

        with uni_links():
            success = review()
            self.assertEqual("INTEROPERABILITY_VERIFIED", success["status"])
            self.assertEqual("UNI_V6_EXACT_SCOPE", success["review_profile"])
            self.assertEqual(set(success["uni_v2_2_links"]), set(UNI_PROFILE_TEXT))
            self.assertEqual("REVIEW_REQUIRED", review({**tree, MASTER: A, PACE: A})["status"])
            self.assertEqual("REVIEW_REQUIRED", review(upstream={**canonical, PACE: A})["status"])
            self.assertEqual("REVIEW_REQUIRED", review({**tree, "sistema-maestro/RUNBOOK.md": A})["status"])
            self.assertEqual("REVIEW_REQUIRED", review(current_policy={**policy, "entry_blob": A})["status"])
            stale = True
            self.assertEqual("REVIEW_REQUIRED", review()["status"])

    def test_uni_local_authority_pins_match_the_curricular_tree(self):
        # A pin copied from coordinator main (RUNBOOK c576ec23) can never match
        # the consumer tree. Tie every local pin to the real checkout so a
        # mixed-scope pin is a test failure, not a silent REVIEW_REQUIRED.
        import implementation_audit as m
        root = Path(__file__).resolve().parents[2]
        for path, pinned in m.UNI_V6_LOCAL.items():
            raw = (root / path).read_bytes()
            actual = hashlib.sha1(("blob %d" % len(raw)).encode() + bytes(1) + raw).hexdigest()
            self.assertEqual(pinned, actual, path)
        for path in m.UNI_V6_TRANSITIVE_BLOBS:
            self.assertIn(path, m.UNI_V6_LOCAL | {p: v for p, (_, v) in m.UNI_V6_DEPS.items()})
        raw = (root / m.PROMPT).read_bytes()
        entry = hashlib.sha1(("blob %d" % len(raw)).encode() + bytes(1) + raw).hexdigest()
        self.assertEqual(m.UNI_V6_ENTRY, entry)

    def test_uni_profile_reconciliation_uses_current_entry_and_master_pin(self):
        import implementation_audit as m
        heads = {"AP": A, "UNI": B}
        branches = {"AP": "main", "UNI": "curriculum/mm110"}
        trees = {
            "AP": {
                "sistema-maestro/stem/v2.2/PROMPT_MAESTRO.md": m.PROFILE_BLOBS["MAESTRO"],
                "sistema-maestro/stem/v2.2/PROMPT_UNI.md": m.PROFILE_BLOBS["UNI"],
            },
            "UNI": {PROMPT: m.UNI_V6_ENTRY},
        }
        cells = []
        for repo in m.REPOS:
            for i in range(1, 16):
                cell_head=m.matrix_cell_head(repo,heads,branches)
                cell=m.derive_cell(repo,i,(),{repo:{}},None,None,{},cell_head)
                cell["branch"]="curriculum/mm110" if repo=="AP" else branches.get(repo)
                cells.append(cell)
        self.assertEqual(len(cells), 75)
        result = m.reconcile_profiles(lambda *args: {}, heads, branches, trees, cells)
        uni = result["members"]["UNI"]
        self.assertEqual(uni["identity"], "MATCHED")
        self.assertEqual(uni["expected_entry"], m.UNI_V6_ENTRY)
        self.assertEqual(uni["consumer_basis"], m.UNI_V6_URL_PINS["sistema-maestro/stem/v2.2/PROMPT_UNI.md"][0])
        self.assertEqual(uni["master_basis"], m.UNI_V6_URL_PINS["sistema-maestro/stem/v2.2/PROMPT_MAESTRO.md"][0])
        self.assertFalse(uni["equivalence_authorized"])

        trees["UNI"][PROMPT] = "0103869a6bfd5b0091a0ace0cc65ea27c1ee24f7"
        stale = m.reconcile_profiles(lambda *args: {}, heads, branches, trees, cells)
        self.assertEqual(stale["members"]["UNI"]["identity"], "REVIEW_REQUIRED")

    def test_uni_v2_2_links_require_identity_and_integration(self):
        import implementation_audit as m
        root = Path(__file__).resolve().parents[2]
        entry = blob((root / PROMPT).read_text(encoding="utf-8"))
        canonical = {p: v for p, (_, v) in m.UNI_V6_DEPS.items()}
        master_path = "sistema-maestro/stem/v2.2/PROMPT_MAESTRO.md"
        linked = m.UNI_V6_URL_PINS[master_path][0]
        self.assertEqual(linked, "8aff410afff5af46d06b8ad1d13fecd74741c6f0")
        self.assertNotIn(master_path, m.UNI_V6_URL_WITNESSES)
        def make(not_integrated=False, altered=None):
            def get(repo, path):
                if path.startswith("contents/"):
                    name = path.removeprefix("contents/").split("?", 1)[0]
                    if name == PROMPT:
                        return entry
                    if name in UNI_PROFILE_TEXT:
                        ref = path.rsplit("ref=", 1)[-1]
                        if altered and ref == altered:
                            return blob("alterado\\n")
                        return blob(UNI_PROFILE_TEXT[name])
                    return blob((root / name).read_text(encoding="utf-8"))
                if path.startswith("compare/"):
                    ref = path[8:].split("...")[0]
                    if not_integrated and ref == linked:
                        return {"merge_base_commit": {"sha": "f" * 40}}
                    return {"merge_base_commit": {"sha": ref}}
                raise AssertionError(path)
            return get
        policy = policy_check(make(), "UNI", REPOS["AP"], B, m.UNI_V6_SAC, canonical)
        self.assertEqual(set(policy["uni_url_pins"]), set(UNI_PROFILE_TEXT))
        tree = {**m.UNI_V6_LOCAL, **canonical, "continuity.json": A}
        with uni_links():
            ok = contract_review(make(), "UNI", B, m.UNI_V6_SAC, tree, canonical, policy, {})
            self.assertEqual("INTEROPERABILITY_VERIFIED", ok["status"])
            self.assertEqual(ok["uni_v2_2_links"][master_path]["integrated_witness"], linked)
            self.assertEqual("REVIEW_REQUIRED", contract_review(
                make(not_integrated=True), "UNI", B, m.UNI_V6_SAC, tree, canonical, policy, {})["status"])
            self.assertEqual("REVIEW_REQUIRED", contract_review(
                make(altered=linked), "UNI", B, m.UNI_V6_SAC, tree, canonical, policy, {})["status"])
            moved = {**policy, "uni_url_pins": {**policy["uni_url_pins"], master_path: "d" * 40}}
            self.assertEqual("REVIEW_REQUIRED", contract_review(
                make(), "UNI", B, m.UNI_V6_SAC, tree, canonical, moved, {})["status"])

    def test_uni_unrelated_change_conserves_verified_scope(self):
        # A pertinent dependency change must invalidate; a change outside the
        # reconstructed closure must leave the verified scope intact.
        root = Path(__file__).resolve().parents[2]
        from implementation_audit import UNI_V6_DEPS, UNI_V6_LOCAL, UNI_V6_SAC, UNI_V6_ENTRY
        raw = (root / PROMPT).read_bytes()
        entry = {"sha": hashlib.sha1(("blob %d" % len(raw)).encode() + bytes(1) + raw).hexdigest(),
                 "encoding": "base64", "content": base64.b64encode(raw).decode()}
        self.assertEqual(UNI_V6_ENTRY, entry["sha"])
        canonical = {path: expected for path, (_, expected) in UNI_V6_DEPS.items()}

        def get(repo, path):
            if path.startswith("compare/"):
                return {"merge_base_commit": {"sha": path[8:].split("...")[0]}}
            name = path.removeprefix("contents/").split("?", 1)[0]
            if name == PROMPT:
                return entry
            if name in UNI_PROFILE_TEXT:
                return blob(UNI_PROFILE_TEXT[name])
            return blob((root / name).read_text(encoding="utf-8"))

        policy = policy_check(get, "UNI", REPOS["AP"], B, UNI_V6_SAC, canonical)
        tree = {**UNI_V6_LOCAL, **canonical, "continuity.json": A,
                "sistema-maestro/stem/STEM-03.md": A, "web/index.html": A}
        with uni_links():
            verified = contract_review(get, "UNI", B, UNI_V6_SAC, tree, canonical, policy, {})
            self.assertEqual("INTEROPERABILITY_VERIFIED", verified["status"])
            self.assertTrue(verified["transitive_dependencies"]["complete"])
            changed = contract_review(get, "UNI", B, UNI_V6_SAC, {**tree, "sistema-maestro/GATES.md": A},
                                      canonical, policy, {})
            self.assertEqual("REVIEW_REQUIRED", changed["status"])

    def test_uni_v61_effective_authority_has_exact_pins_without_legacy_closure(self):
        # Version authority does not certify historical module closure.
        root = Path(__file__).resolve().parents[2]
        from implementation_audit import UNI_V6_DEPS, UNI_V6_LOCAL
        entry = blob((root / PROMPT).read_text(encoding="utf-8"))
        master = blob((root / "sistema-maestro/PROMPT_MAESTRO.md").read_text(encoding="utf-8"))
        self.assertEqual("0e3f6fa65c290a9e2452acc4fc1642d6ee89f691", entry["sha"])
        self.assertEqual("dd9293a1ed7c81acb113382a3e1a9894f3007b9d", master["sha"])
        for path, revision in (("PROMPT_UNI.md", "3f0c0183a28bd8d76448b53004fa262cc0bd661f"),
                               ("PROMPT_MAESTRO.md", "8aff410afff5af46d06b8ad1d13fecd74741c6f0")):
            url = f"https://github.com/c2melendez/Academia_Play/blob/{revision}/sistema-maestro/stem/v2.2/{path}"
            for doc in (PROMPT, "sistema-maestro/PROMPT_MAESTRO.md", "sistema-maestro/RUNBOOK.md", "README.md"):
                if path == "PROMPT_MAESTRO.md" and doc == "README.md":
                    continue  # README links directly to UNI only.
                text = (root / doc).read_text(encoding="utf-8")
                with self.subTest(document=doc, mandate=path):
                    self.assertIn(url, text)
                    self.assertEqual(text.count(url), text.count("/sistema-maestro/stem/v2.2/" + path))
        for doc in (PROMPT, "sistema-maestro/PROMPT_MAESTRO.md", "sistema-maestro/RUNBOOK.md",
                    "README.md", "sistema-maestro/AGENTS.md"):
            text = (root / doc).read_text(encoding="utf-8")
            with self.subTest(authority=doc):
                self.assertIn("definitivos y vigentes", text)
                self.assertIn("UNI §14", text)
                self.assertNotIn("candidato de migración", text.lower())
        def get(repo, path):
            name = path.removeprefix("contents/").split("?", 1)[0]
            if name == PROMPT:
                return entry
            if path.startswith("compare/"):
                return {"merge_base_commit": {"sha": path[8:].split("...")[0]}}
            if name in UNI_PROFILE_TEXT:
                return blob(UNI_PROFILE_TEXT[name])
            return blob((root / name).read_text(encoding="utf-8"))
        canonical = {path: expected for path, (_, expected) in UNI_V6_DEPS.items()}
        policy = policy_check(get, "UNI", REPOS["AP"], A, B, canonical)
        self.assertTrue(policy.get("content_compatible"))
        self.assertEqual("UNI_V6", policy["profile"])
        local = {**UNI_V6_LOCAL, **canonical, PROMPT: entry["sha"],
                 "sistema-maestro/PROMPT_MAESTRO.md": master["sha"], "continuity.json": A}
        with uni_links():
            reviewed = contract_review(get, "UNI", A, B, local, canonical, policy, {})
            # Interoperability identity does not certify historical module closure.
            self.assertEqual("INTEROPERABILITY_VERIFIED", reviewed["status"])
            self.assertEqual("STEM_01_INTEROPERABILITY_ONLY_NO_PRODUCT_PASS", reviewed["authority"])
            self.assertNotIn("closure_authorized", reviewed)
            changed = contract_review(get, "UNI", A, B, {**local, "sistema-maestro/GATES.md": A},
                                      canonical, policy, {})
            self.assertEqual("REVIEW_REQUIRED", changed["status"])

    def test_missing_pilot_vs_unverified_consolidation_and_active_campaign(self):
        p=derive_cell("PLUS",2,(),{"PLUS":{}},None,None,{},A)
        self.assertEqual(p["state"],"PENDIENTE")
        q=derive_cell("AP",4,(),{"AP":{}},None,None,{},A)
        self.assertEqual(q["state"],"NO_VERIFICADO")
        r=derive_cell("PLUS",2,(),{"PLUS":{}},None,None,{"status":"CURRENT_CAMPAIGN_PENDING","current_base":A},A)
        self.assertEqual(r["state"],"EN_VALIDACION")
        self.assertFalse(r["closure_authorized"])

    def test_policy_content_drift_not_silently_accepted(self):
        url="https://github.com/c2melendez/Academia_Play/blob/"+B+"/"
        entry="Enmienda STEM-08 v1.2\n"+url+MASTER+"\n"+url+PACE
        canonical={MASTER:blob("v1.2")["sha"],PACE:blob("pace")["sha"]}
        def get(repo,path):
            if path.startswith("contents/qa/certification/CONTINUATION_PROMPT.md"):return blob(entry)
            if path.startswith("contents/"+MASTER):return blob("v1.1")
            if path.startswith("contents/"+PACE):return blob("pace")
            if path.startswith("compare/"):return {"merge_base_commit":{"sha":B}}
            raise AssertionError(path)
        result=policy_check(get,"LITE",REPOS["LITE"],A,A,canonical)
        self.assertFalse(result["content_compatible"])
        self.assertEqual(result["links"][MASTER]["status"],"STALE_OR_DIFFERENT_CONTENT")
        self.assertEqual(result["links"][PACE]["status"],"COMPATIBLE_CONTENT")

    def test_tampered_blob_and_truncated_tree_rejected(self):
        with self.assertRaises(ValueError):read_text(lambda *args:dict(blob("x"),sha=A),REPOS["AP"],A,MASTER)
        def get(repo,path):
            if path.startswith("git/commits/"):return {"sha":A,"tree":{"sha":B}}
            return {"sha":B,"truncated":True,"tree":[]}
        with self.assertRaises(ValueError):tree_at(get,REPOS["AP"],A)

    def test_license_absence_is_restriction_not_permission(self):
        r=license_scope({"vendor/lib/LICENSE":A},{})
        self.assertEqual(r["status"],"UNDECLARED_RESTRICTED")
        self.assertFalse(r["redistribution_authorized"])
        self.assertEqual(r["license_paths"],["vendor/lib/LICENSE"])
        self.assertEqual(license_scope({"LICENSE":A},{"license":{"spdx_id":"MIT"}})["status"],"REVIEW_DECLARATION")

    def test_contract_changed_entry_or_canonical_fails_closed(self):
        policy={"entry_blob":REVIEWED_ENTRIES["LITE"],"entry":SCI_PROMPT,"content_compatible":True,"links":{}}
        for canon,entry in ((dict(REVIEWED_CANONICAL,**{MASTER:A}),policy),
                            (REVIEWED_CANONICAL,dict(policy,entry_blob=A)),
                            (REVIEWED_CANONICAL,dict(policy,content_compatible=False))):
            result=contract_review(lambda *args:self.fail("must reject before fetching"),"LITE",A,B,{},canon,entry,{})
            self.assertEqual(result["status"],"REVIEW_REQUIRED")
            self.assertFalse(result["license"]["redistribution_authorized"])

    def test_ap_contract_requires_real_curriculum_authority_and_exact_blob(self):
        policy={"entry_blob":REVIEWED_ENTRIES["UNI"],"entry":PROMPT,"content_compatible":True,"links":{}}
        result=contract_review(lambda *args:blob("changed"),"UNI",A,B,{},REVIEWED_CANONICAL,policy,{})
        self.assertEqual(result["status"],"REVIEW_REQUIRED")
        self.assertEqual(result["reason"],"local policy identity drift")

    def test_unreviewed_license_does_not_grant_contract_closure(self):
        policy={"entry_blob":REVIEWED_ENTRIES["PLAY"],"entry":PROMPT,"content_compatible":True,"links":{}}
        result=contract_review(lambda *args:self.fail("must reject before fetching"),"PLAY",A,B,{"LICENSE":A},REVIEWED_CANONICAL,policy,{"license":{"spdx_id":"MIT"}})
        self.assertEqual(result["status"],"REVIEW_REQUIRED")
        self.assertFalse(result["license"]["redistribution_authorized"])

    def test_exact_historical_witness_is_required_for_divergent_pin(self):
        member,dest,ref=next(iter(HISTORICAL_WITNESSES))
        witness=HISTORICAL_WITNESSES[(member,dest,ref)]
        expected=blob("reviewed historical directive")["sha"]
        def get(repo,path):
            if path.startswith("contents/"):return blob("reviewed historical directive")
            if path.startswith("compare/"+ref+"..."):return {"merge_base_commit":{"sha":A}}
            if path.startswith("compare/"+witness+"..."):return {"merge_base_commit":{"sha":witness}}
            raise AssertionError(path)
        row=verify_supplementary_pin(get,member,dest,ref,expected,B)
        self.assertEqual(row["integrated_witness"],witness)
        with self.assertRaises(ValueError):verify_supplementary_pin(get,"SIM",dest,ref,expected,B)
        def changed(repo,path):
            if path.startswith("contents/") and ("ref="+witness) in path:return blob("changed")
            return get(repo,path)
        with self.assertRaises(ValueError):verify_supplementary_pin(changed,member,dest,ref,expected,B)

    def test_scoped_contract_drift(self):
        canonical=dict(REVIEWED_CANONICAL,**{PAIR:A})
        for member in CONTRACT_PATHS:
            result=contract_review(lambda *args:self.fail("must reject incompatible pins before fetch"),member,A,B,{},canonical,{"content_compatible":False},{})
            self.assertEqual(result["changed_dependencies"],[PAIR] if member in ("AP","PLAY","SIM") else [])
            self.assertEqual(result["status"],"REVIEW_REQUIRED")

    def test_shared_pace_change_invalidates_every_member(self):
        canonical=dict(REVIEWED_CANONICAL,**{PACE:A})
        for member in CONTRACT_PATHS:
            result=contract_review(lambda *args:self.fail("must stop at changed contract"),member,A,B,{},canonical,{}, {})
            self.assertEqual(result["changed_dependencies"],[PACE])
            self.assertEqual(result["status"],"REVIEW_REQUIRED")

    def test_pin_refresh_only_preserves_exact_reviewed_prose_and_integrated_content(self):
        member="LITE"
        bases=REVIEWED_PIN_BASES[member]
        prefix="https://github.com/c2melendez/Academia_Play/blob/"
        old="Preserve all local gates\n"+"\n".join(prefix+r+"/"+d for d,r in bases.items())
        new="Preserve all local gates\n"+"\n".join(prefix+B+"/"+d for d in bases)
        policy={"links":{d:{"revision":B,"blob":REVIEWED_CANONICAL[d],"same_content_as_main":True,"revision_ancestor_of_main":True} for d in bases}}
        with patch.dict(REVIEWED_ENTRIES,{member:blob(old)["sha"]}):
            self.assertEqual(reviewed_entry(member,new,blob(new)["sha"],policy,REVIEWED_CANONICAL),"VERIFIED_PIN_REFRESH")
            changed=new.replace("Preserve","Skip")
            self.assertIsNone(reviewed_entry(member,changed,blob(changed)["sha"],policy,REVIEWED_CANONICAL))
            policy["links"][PACE]["revision_ancestor_of_main"]=False
            self.assertIsNone(reviewed_entry(member,new,blob(new)["sha"],policy,REVIEWED_CANONICAL))
            policy["links"][PACE]["revision_ancestor_of_main"]=True
            policy["links"][PACE]["blob"]=A
            self.assertIsNone(reviewed_entry(member,new,blob(new)["sha"],policy,REVIEWED_CANONICAL))

    def test_refreshed_candidate_receipt_never_bypasses_stale_policy(self):
        for member in ("LITE", "PLUS", "PLAY", "SIM"):
            with self.subTest(member=member):
                policy={"entry_blob":REVIEWED_ENTRIES[member],
                        "content_compatible":False,"links":{}}
                result=contract_review(lambda *args:self.fail("must reject stale pin before fetching"),
                                       member,A,B,{},REVIEWED_CANONICAL,policy,{})
                self.assertEqual(result["status"],"REVIEW_REQUIRED")
                self.assertEqual(result["reason"],"mandatory policy pin incompatible")

    def test_mixed_pin_receipts_preserve_full_entry_and_reject_stale_contract(self):
        prefix="https://github.com/c2melendez/Academia_Play/blob/"
        for member in ("LITE","PLUS","PLAY","SIM"):
            with self.subTest(member=member):
                bases=dict(REVIEWED_PIN_BASES[member], **{PACE:A})
                self.assertNotEqual(bases[MASTER],bases[PACE])
                old="Local authority preserved\n"+"\n".join(prefix+r+"/"+d for d,r in bases.items())
                new="Local authority preserved\n"+"\n".join(prefix+B+"/"+d for d in bases)
                policy={"links":{d:{"revision":B,"blob":REVIEWED_CANONICAL[d],
                                    "same_content_as_main":True,"revision_ancestor_of_main":True} for d in bases}}
                with patch.dict(REVIEWED_ENTRIES,{member:blob(old)["sha"]}), patch.dict(REVIEWED_PIN_BASES,{member:bases}):
                    self.assertEqual(reviewed_entry(member,new,blob(new)["sha"],policy,REVIEWED_CANONICAL),
                                     "VERIFIED_PIN_REFRESH")
                    policy["links"][MASTER]["same_content_as_main"]=False
                    self.assertIsNone(reviewed_entry(member,new,blob(new)["sha"],policy,REVIEWED_CANONICAL))

    def test_integrated_pace_receipt_rejects_old_pace_even_with_exact_entry(self):
        for member in ("LITE","PLUS","PLAY","SIM"):
            with self.subTest(member=member):
                canonical=dict(REVIEWED_CANONICAL, **{PACE:"db64066301cec60c86ee3c2f7491994e821357d7"})
                policy={"entry_blob":REVIEWED_ENTRIES[member],"content_compatible":True,"links":{}}
                result=contract_review(lambda *args:self.fail("must reject changed pace before fetching"),
                                       member,A,B,{},canonical,policy,{})
                self.assertEqual(result["status"],"REVIEW_REQUIRED")

    def test_audit_rechecks_coordinator_last_and_invalidates_dependent_reviews(self):
        import implementation_audit as audit_module
        for changed in ("AP","LITE",None):
            with self.subTest(changed=changed):
                calls={}; order=[]
                def key(repo,branch):
                    if branch=="curriculum/mm110":return "UNI"
                    return next(m for m,r in REPOS.items() if r==repo)
                def fake_head(get,repo,branch):
                    m=key(repo,branch);calls[m]=calls.get(m,0)+1;order.append(m)
                    return B if m==changed and calls[m]>1 else A
                def fake_get(repo,path):
                    if not path:return {"full_name":repo,"default_branch":"main"}
                    if path.startswith("actions/runs?"):return {"total_count":0,"workflow_runs":[]}
                    raise AssertionError(path)
                tree={**REVIEWED_CANONICAL,SCI_PROMPT:A,PROMPT:A}
                def fake_read(get,repo,sha,path):
                    if path in REVIEWED_CANONICAL:return "",REVIEWED_CANONICAL[path]
                    raise ValueError("no pilot in synthetic fixture")
                with patch.object(audit_module,"head",side_effect=fake_head), \
                     patch.object(audit_module,"resolve_science",return_value="science"), \
                     patch.object(audit_module,"tree_at",return_value=tree), \
                     patch.object(audit_module,"read_text",side_effect=fake_read), \
                     patch.object(audit_module,"policy_check",return_value={"content_compatible":True}), \
                     patch.object(audit_module,"contract_review",return_value={"status":"INTEROPERABILITY_VERIFIED"}), \
                     patch.object(audit_module,"observe_play",return_value={"status":"UNKNOWN"}):
                    result=audit_module.audit(get=fake_get)
                self.assertEqual(order[-1],"AP")
                cells={x["repository"]:x for x in result["cells"] if x["stem"]=="STEM-01"}
                if changed=="AP":
                    self.assertNotIn("AP",result["heads"])
                    self.assertEqual(result["contract_reviews"],{})
                    self.assertEqual(result["policy_checks"],{})
                    self.assertTrue(all(not x["closure_authorized"] for x in cells.values()))
                    self.assertIn("PLAY_CANONICAL_SNAPSHOT",result["errors"])
                elif changed=="LITE":
                    self.assertNotIn("LITE",result["contract_reviews"])
                    self.assertFalse(cells[REPOS["LITE"]]["closure_authorized"])
                    self.assertTrue(cells[REPOS["PLAY"]]["closure_authorized"])
                else:
                    self.assertTrue(cells[REPOS["LITE"]]["closure_authorized"])
                    self.assertTrue(cells[REPOS["PLAY"]]["closure_authorized"])


class ScopedObservationTests(unittest.TestCase):
    def test_inventory_without_receipt_is_not_native_diagnostic(self):
        from implementation_audit import observation
        member={"current_head":A,"execution_checkout":None,"matrix_inventory":{"source_case_candidate_rows":3451},
                "native_diagnostic_status":{"status":"UNKNOWN"},"global_accepted":None,"global_denominator":None}
        r=observation("LITE",A,{},{"members":{REPOS["LITE"]:member}},{},{})
        self.assertEqual(r["kind"],"SCI_SOURCE_INVENTORY_ONLY")
        self.assertEqual(r["source_cases"],3451)
        self.assertIsNone(r["run_id"])
        self.assertIsNone(r["global_accepted"])

    def test_only_valid_receipt_preserves_diagnostic_kind(self):
        from implementation_audit import observation
        member={"current_head":A,"execution_checkout":B,"run_id":10,"artifact_id":20,
                "native_diagnostic":{"certification_pass_count":0}}
        def observe(row):
            return observation("LITE",A,{},{"members":{REPOS["LITE"]:row}},{},{})
        self.assertEqual(observe(member)["kind"],"SCI_NATIVE_DIAGNOSTIC")
        for changed in ({"artifact_id":None},{"execution_checkout":None},{"native_diagnostic":{}},
                        {"native_diagnostic_status":{"status":"UNKNOWN"}}):
            self.assertEqual(observe(dict(member,**changed))["kind"],"SCI_SOURCE_INVENTORY_ONLY")

    def test_runs_unavailable_preserves_verified_tree_not_execution(self):
        import implementation_audit as module
        from urllib.error import HTTPError
        def get(repo,path):
            if not path:return {"full_name":repo,"default_branch":"main"}
            if path.startswith("actions/runs?"):raise HTTPError("https://api.github.com",403,"forbidden",{"X-RateLimit-Remaining":"0"},None)
            raise AssertionError(path)
        with patch.object(module,"head",return_value=A), \
             patch.object(module,"resolve_science",return_value="science"), \
             patch.object(module,"tree_at",return_value={SCI_PROMPT:B}), \
             patch.object(module,"read_text",side_effect=ValueError("no canonical policy")), \
             patch.object(module,"observe_play",return_value={"status":"UNKNOWN"}):
            r=module.audit(get=get)
        self.assertEqual(len(r["heads"]),6)
        self.assertEqual(r["current_runs_reported"],{})
        self.assertEqual(r["errors"]["LITE_RUNS"],"HTTP 403: RATE_LIMIT_EXHAUSTED")
        self.assertEqual(r["counts"]["IMPLEMENTADO"],0)


class DependencyIsolationTests(unittest.TestCase):
    def test_changed_master_preserves_unchanged_pace_without_closure(self):
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:A})
        for member in CONTRACT_PATHS:
            r=contract_review(lambda *args:self.fail("review required before full verification"),
                              member,A,B,{},canonical,{}, {})
            self.assertEqual(r["status"],"REVIEW_REQUIRED")
            self.assertEqual(r["changed_dependencies"],[MASTER])
            self.assertIn(PACE,r["unchanged_dependencies"])
            self.assertEqual(r["dependency_checks"][PACE]["status"],"UNCHANGED_REVIEWED_BLOB")
            self.assertEqual(r["dependency_authority"],"IDENTITY_ONLY_NO_PASS_NO_REUSE")

    def test_missing_pair_is_unknown_only_for_consumers(self):
        canonical={k:v for k,v in REVIEWED_CANONICAL.items() if k!=PAIR}
        for member in CONTRACT_PATHS:
            r=contract_review(lambda *args:self.fail("must stop before fetch"),member,A,B,{},canonical,{}, {})
            relevant=member in ("AP","PLAY","SIM")
            self.assertEqual(r["unverified_dependencies"],[PAIR] if relevant else [])
            self.assertEqual(r["changed_dependencies"],[])
            self.assertIn(PACE,r["unchanged_dependencies"])
            self.assertEqual(r["status"],"REVIEW_REQUIRED")
            if relevant:
                self.assertIsNone(r["dependency_checks"][PAIR]["observed_blob"])
                self.assertEqual(r["reason"],"canonical dependency unavailable; review compatibility")

    def test_missing_local_master_does_not_erase_pace_link(self):
        def get(repo,path):
            if path.startswith("contents/"+PROMPT):return blob("Enmienda STEM-08 v1.2\npace.py")
            if path.startswith("contents/"+PACE):return blob("pace")
            raise AssertionError(path)
        r=policy_check(get,"AP",REPOS["AP"],A,A,{PACE:blob("pace")["sha"]})
        self.assertFalse(r["content_compatible"])
        self.assertEqual(r["links"][MASTER]["status"],"MISSING_LOCAL_REFERENCE")
        self.assertEqual(r["links"][PACE]["status"],"COMPATIBLE_CONTENT")

    def test_missing_canonical_identity_preserves_pinned_identity_only(self):
        prefix="https://github.com/c2melendez/Academia_Play/blob/"+B+"/"
        def get(repo,path):
            if path.startswith("contents/"+SCI_PROMPT):return blob("Enmienda STEM-08 v1.2\n"+prefix+MASTER+"\n"+prefix+PACE)
            if path.startswith("contents/"+MASTER):return blob("historical")
            if path.startswith("contents/"+PACE):return blob("pace")
            if path.startswith("compare/"):return {"merge_base_commit":{"sha":B}}
            raise AssertionError(path)
        r=policy_check(get,"LITE",REPOS["LITE"],A,A,{PACE:blob("pace")["sha"]})
        self.assertFalse(r["content_compatible"])
        self.assertEqual(r["links"][MASTER]["status"],"UNVERIFIED_CANONICAL_DEPENDENCY")
        self.assertIsNone(r["links"][MASTER]["same_content_as_main"])
        self.assertEqual(r["links"][MASTER]["blob"],blob("historical")["sha"])
        self.assertEqual(r["links"][PACE]["status"],"COMPATIBLE_CONTENT")

    def test_audit_isolates_missing_canonical_file_and_rejects_tree_mismatch(self):
        import implementation_audit as module
        for mode in ("missing","mismatch"):
            with self.subTest(mode=mode):
                def get(repo,path):
                    if not path:return {"full_name":repo,"default_branch":"main"}
                    if path.startswith("actions/runs?"):return {"total_count":0,"workflow_runs":[]}
                    raise AssertionError(path)
                tree={**REVIEWED_CANONICAL,SCI_PROMPT:A,PROMPT:A}
                def read(get,repo,sha,path):
                    if path==PAIR:
                        if mode=="missing":raise ValueError("not available")
                        return "",A
                    if path in REVIEWED_CANONICAL:return "",REVIEWED_CANONICAL[path]
                    raise ValueError("no pilot in fixture")
                with patch.object(module,"head",return_value=A), \
                     patch.object(module,"resolve_science",return_value="science"), \
                     patch.object(module,"tree_at",return_value=tree), \
                     patch.object(module,"read_text",side_effect=read), \
                     patch.object(module,"policy_check",return_value={"content_compatible":False}), \
                     patch.object(module,"observe_play",return_value={"status":"UNKNOWN"}):
                    result=module.audit(get=get)
                self.assertIn("CANONICAL_POLICY:"+PAIR,result["errors"])
                self.assertEqual(len(result["contract_reviews"]),6)
                for member,review in result["contract_reviews"].items():
                    self.assertEqual(review["unverified_dependencies"],[PAIR] if member in ("AP","PLAY","SIM") else [])
                    self.assertIn(PACE,review["unchanged_dependencies"])
                self.assertEqual(result["counts"]["IMPLEMENTADO"],0)


class ImmutableAuditReadTests(unittest.TestCase):
    def test_pinned_reads_deduplicated_and_mutation_isolated(self):
        from implementation_audit import AuditReads
        calls=[]
        def get(repo,path):
            calls.append((repo,path))
            if path.startswith("compare/"):return {"merge_base_commit":{"sha":A}}
            return blob("verified")
        reader=AuditReads(get)
        repo=REPOS["AP"]
        path="contents/"+MASTER+"?ref="+A
        first=reader(repo,path)
        first["content"]="corrupt caller mutation"
        self.assertEqual(reader(repo,path),blob("verified"))
        compare="compare/"+A+"..."+B
        reader(repo,compare)
        reader(repo,compare)
        self.assertEqual(len(calls),2)
        self.assertEqual(reader.metrics()["avoided_provider_requests"],2)
        self.assertEqual(reader.metrics()["hits_by_kind"],{"pinned_contents":1,"pinned_compare":1})
        self.assertIsNone(reader.metrics()["causal_saved_seconds"])

    def test_live_refs_and_run_metadata_are_never_cached(self):
        from implementation_audit import AuditReads
        calls=[]
        def get(repo,path):
            calls.append(path)
            return {"object":{"sha":A if len(calls)==1 else B}}
        reader=AuditReads(get)
        repo=REPOS["AP"]
        self.assertNotEqual(reader(repo,"git/ref/heads/main"),reader(repo,"git/ref/heads/main"))
        for path in ("", "actions/runs?head_sha="+A, "contents/file?ref=main", "compare/main..."+B):
            reader(repo,path)
            reader(repo,path)
        self.assertEqual(reader.metrics()["logical_requests"],10)
        self.assertEqual(reader.metrics()["provider_requests"],10)
        self.assertEqual(reader.metrics()["avoided_provider_requests"],0)

    def test_bad_payload_or_provider_exception_never_cached(self):
        from implementation_audit import AuditReads
        calls=[]
        def get(repo,path):
            calls.append(path)
            if len(calls)==1:raise OSError("temporary")
            if len(calls)==2:return dict(blob("wrong"),sha=A)
            return blob("valid")
        reader=AuditReads(get)
        with self.assertRaises(OSError):read_text(reader,REPOS["AP"],A,MASTER)
        with self.assertRaises(ValueError):read_text(reader,REPOS["AP"],A,MASTER)
        self.assertEqual(read_text(reader,REPOS["AP"],A,MASTER)[0],"valid")
        self.assertEqual(read_text(reader,REPOS["AP"],A,MASTER)[0],"valid")
        self.assertEqual(len(calls),3)
        self.assertEqual(reader.metrics()["avoided_provider_requests"],1)

    def test_cache_bound_to_repo_sha_and_single_audit(self):
        from implementation_audit import AuditReads
        calls=[]
        def get(repo,path):
            calls.append((repo,path))
            return blob(repo+path)
        reader=AuditReads(get)
        for repo,sha in ((REPOS["AP"],A),(REPOS["AP"],B),(REPOS["PLAY"],A)):
            read_text(reader,repo,sha,MASTER)
            read_text(reader,repo,sha,MASTER)
        self.assertEqual(len(calls),3)
        self.assertEqual(reader.metrics()["avoided_provider_requests"],3)
        read_text(AuditReads(get),REPOS["AP"],A,MASTER)
        self.assertEqual(len(calls),4)

    def test_invalid_compare_is_not_cached(self):
        from implementation_audit import AuditReads
        replies=iter([{"merge_base_commit":{"sha":"bad"}},{"merge_base_commit":{"sha":A}}])
        reader=AuditReads(lambda *args:next(replies))
        path="compare/"+A+"..."+B
        self.assertEqual(reader(REPOS["AP"],path)["merge_base_commit"]["sha"],"bad")
        self.assertEqual(reader(REPOS["AP"],path)["merge_base_commit"]["sha"],A)
        self.assertEqual(reader(REPOS["AP"],path)["merge_base_commit"]["sha"],A)
        self.assertEqual(reader.metrics()["provider_requests"],2)


class SciSuccessorCompatibilityTests(unittest.TestCase):
    def test_successor_is_scoped_to_science_not_adm_or_uni(self):
        from implementation_audit import SCI_SUCCESSOR_MASTER
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:SCI_SUCCESSOR_MASTER})
        for member in CONTRACT_PATHS:
            r=contract_review(lambda *args:self.fail("stale consumer must not fetch"),
                              member,A,B,{},canonical,{"content_compatible":False},{})
            self.assertEqual(r["changed_dependencies"],[PAIR] if member in ("AP","PLAY","SIM") else [])
            self.assertEqual(r["status"],"REVIEW_REQUIRED")

    def test_successor_requires_exact_entry_and_native_authority(self):
        from implementation_audit import SCI_SUCCESSOR_MASTER, SCI_SUCCESSOR_REVIEWS
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:SCI_SUCCESSOR_MASTER})
        for member,receipt in SCI_SUCCESSOR_REVIEWS.items():
            for current,authority,reason in (
                (REVIEWED_ENTRIES[member],receipt["authority"],"SCI successor consumer entry not integrated or changed"),
                (receipt["entry"],{},"SCI successor native authority changed; review compatibility")):
                r=contract_review(lambda *args:self.fail("invalid receipt must stop before fetching"),
                                  member,A,B,authority,canonical,{"content_compatible":True,"entry_blob":current},{})
                self.assertEqual(r["status"],"REVIEW_REQUIRED")
                self.assertEqual(r["reason"],reason)

    def test_successor_never_accepts_unreviewed_future_master(self):
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:A})
        r=contract_review(lambda *args:self.fail("unreviewed master"),"LITE",A,B,{},canonical,{}, {})
        self.assertEqual(r["changed_dependencies"],[MASTER])
        self.assertEqual(r["status"],"REVIEW_REQUIRED")

    def test_successor_pin_and_authority_exactness(self):
        import implementation_audit as module
        from copy import deepcopy
        for member,receipt in module.SCI_SUCCESSOR_REVIEWS.items():
            canonical=dict(REVIEWED_CANONICAL,**{MASTER:module.SCI_SUCCESSOR_MASTER})
            refs={d:module.SCI_SUCCESSOR_REF if d==MASTER else REVIEWED_PIN_BASES[member][d] for d in (MASTER,PACE)}
            supplemental="684ad066b1288f117d11742fc958ad4ef7b715cd"
            text="\n".join("https://github.com/c2melendez/Academia_Play/blob/"+r+"/"+p for p,r in
                dict(refs,**{DIRECTIVE:supplemental,module.OVERLAP:supplemental}).items())
            policy={"entry":SCI_PROMPT,"entry_blob":receipt["entry"],"content_compatible":True,
                    "links":{d:{"revision":ref,"blob":canonical[d],"same_content_as_main":True,
                                "revision_ancestor_of_main":True} for d,ref in refs.items()}}
            tree={SCI_PROMPT:receipt["entry"],**receipt["authority"],
                  "qa/certification/continuity.json":A}
            with patch.object(module,"read_text",return_value=(text,receipt["entry"])), \
                 patch.object(module,"verify_supplementary_pin",return_value={"status":"fixture"}):
                r=contract_review(None,member,A,B,tree,canonical,policy,{})
                self.assertEqual(r["status"],"INTEROPERABILITY_VERIFIED")
                self.assertFalse(r["license"]["redistribution_authorized"])
                self.assertEqual(r["authority"],"STEM_01_INTEROPERABILITY_ONLY_NO_PRODUCT_PASS")
                for field,value in (("revision",A),("blob",A),("revision_ancestor_of_main",False)):
                    bad=deepcopy(policy)
                    bad["links"][MASTER][field]=value
                    self.assertEqual(contract_review(None,member,A,B,tree,canonical,bad,{})["status"],"REVIEW_REQUIRED")
                badtree=dict(tree,**{"qa/certification/SYSTEM_V2.md":A})
                self.assertEqual(contract_review(None,member,A,B,badtree,canonical,policy,{})["status"],"REVIEW_REQUIRED")


class AdmUniSuccessorCompatibilityTests(unittest.TestCase):
    def test_exact_pair_required_only_for_consumers(self):
        import implementation_audit as module
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:module.SCI_SUCCESSOR_MASTER,PAIR:A})
        for member in CONTRACT_PATHS:
            r=contract_review(lambda *args:self.fail("missing pins"),member,A,B,{},canonical,{"content_compatible":False},{})
            self.assertEqual(r["changed_dependencies"],[PAIR] if member in ("AP","PLAY","SIM") else [])
            self.assertEqual(r["status"],"REVIEW_REQUIRED")

    def test_exact_adm_entry_and_native_authority_required(self):
        import implementation_audit as module
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:module.SCI_SUCCESSOR_MASTER,PAIR:module.ADM_SUCCESSOR_PAIR})
        for member,receipt in module.ADM_UNI_SUCCESSOR_REVIEWS.items():
            r=contract_review(lambda *args:self.fail("invalid authority"),member,A,B,{},canonical,
                              {"content_compatible":True,"entry_blob":receipt["entry"]},{})
            self.assertEqual(r["status"],"REVIEW_REQUIRED")
            self.assertEqual(r["reason"],"ADM/UNI successor native authority changed; review compatibility")
            r=contract_review(lambda *args:self.fail("invalid entry"),member,A,B,receipt["authority"],canonical,
                              {"content_compatible":True,"entry_blob":A},{})
            self.assertEqual(r["status"],"REVIEW_REQUIRED")

    def test_uni_exact_local_contract_and_independent_authority(self):
        import implementation_audit as module
        from copy import deepcopy
        member="UNI";receipt=module.ADM_UNI_SUCCESSOR_REVIEWS[member]
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:module.SCI_SUCCESSOR_MASTER,PAIR:A})
        tree={PROMPT:receipt["entry"],**receipt["authority"],"continuity.json":A,
              **{k:canonical[k] for k in CONTRACT_PATHS[member]}}
        policy={"entry":PROMPT,"entry_blob":receipt["entry"],"content_compatible":True,
                "links":{d:{"revision":A,"blob":canonical[d],"same_content_as_main":True,
                            "revision_ancestor_of_main":False} for d in (MASTER,PACE)}}
        def read(get,repo,sha,path):return ("reviewed",tree[path])
        with patch.object(module,"read_text",side_effect=read):
            r=contract_review(None,member,A,B,tree,canonical,policy,{})
            self.assertEqual(r["status"],"INTEROPERABILITY_VERIFIED")
            self.assertFalse(r["license"]["redistribution_authorized"])
            bad=deepcopy(tree);bad[MASTER]=A
            self.assertEqual(contract_review(None,member,A,B,bad,canonical,policy,{})["status"],"REVIEW_REQUIRED")

    def test_adm_mandatory_pin_must_be_integrated_exact_review(self):
        import implementation_audit as module
        from copy import deepcopy
        member="PLAY";receipt=module.ADM_UNI_SUCCESSOR_REVIEWS[member]
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:module.SCI_SUCCESSOR_MASTER,PAIR:module.ADM_SUCCESSOR_PAIR})
        tree={PROMPT:receipt["entry"],**receipt["authority"],"qa/certification/rdg/continuity-v80.json":A}
        policy={"entry":PROMPT,"entry_blob":receipt["entry"],"content_compatible":True,
                "links":{d:{"revision":module.ADM_UNI_SUCCESSOR_REF,"blob":canonical[d],"same_content_as_main":True,
                            "revision_ancestor_of_main":True} for d in (MASTER,PACE,PAIR)}}
        text="https://github.com/c2melendez/Academia_Play/blob/"+B+"/"+DIRECTIVE
        with patch.object(module,"read_text",return_value=(text,receipt["entry"])), \
             patch.object(module,"verify_supplementary_pin",return_value={"status":"fixture"}):
            self.assertEqual(contract_review(None,member,A,B,tree,canonical,policy,{})["status"],"INTEROPERABILITY_VERIFIED")
            for field,value in (("revision",A),("blob",A),("revision_ancestor_of_main",False)):
                bad=deepcopy(policy);bad["links"][PAIR][field]=value
                self.assertEqual(contract_review(None,member,A,B,tree,canonical,bad,{})["status"],"REVIEW_REQUIRED")


class PaceSuccessorCompatibilityTests(unittest.TestCase):
    def test_reviewed_current_pace_is_not_unreviewed_global_drift(self):
        import implementation_audit as module
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:module.SCI_SUCCESSOR_MASTER,
                       PAIR:module.ADM_SUCCESSOR_PAIR,PACE:module.PACE_SUCCESSOR_BLOB})
        for member in CONTRACT_PATHS:
            result=contract_review(lambda *args:self.fail("stale pins must stop"),
                                   member,A,B,{},canonical,{"content_compatible":False},{})
            self.assertNotIn(PACE,result["changed_dependencies"])
            self.assertEqual(result["pace_successor"]["predecessor_blob"],REVIEWED_CANONICAL[PACE])
            self.assertEqual(result["status"],"REVIEW_REQUIRED")
        canonical[PACE]=A
        result=contract_review(None,"LITE",A,B,{},canonical,{}, {})
        self.assertIn(PACE,result["changed_dependencies"])
        self.assertNotIn("pace_successor",result)

    def test_current_uni_pace_and_native_authority_still_required(self):
        import implementation_audit as module
        member="UNI";receipt=module.ADM_UNI_SUCCESSOR_REVIEWS[member]
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:module.SCI_SUCCESSOR_MASTER,
                       PAIR:module.ADM_SUCCESSOR_PAIR,PACE:module.PACE_SUCCESSOR_BLOB})
        tree={PROMPT:receipt["entry"],**receipt["authority"],"continuity.json":A,
              **{k:canonical[k] for k in CONTRACT_PATHS[member]}}
        policy={"entry":PROMPT,"entry_blob":receipt["entry"],"content_compatible":True,
                "links":{d:{"revision":A,"blob":canonical[d],"same_content_as_main":True,
                            "revision_ancestor_of_main":False} for d in (MASTER,PACE)}}
        with patch.object(module,"read_text",side_effect=lambda get,repo,sha,path:("reviewed",tree[path])):
            self.assertEqual(contract_review(None,member,A,B,tree,canonical,policy,{})["status"],
                             "INTEROPERABILITY_VERIFIED")
            tree[PACE]=REVIEWED_CANONICAL[PACE]
            self.assertEqual(contract_review(None,member,A,B,tree,canonical,policy,{})["status"],
                             "REVIEW_REQUIRED")

    def test_only_exact_integrated_pace_pin_refresh_preserves_entry(self):
        import implementation_audit as module
        from copy import deepcopy
        member="LITE"
        prefix="https://github.com/c2melendez/Academia_Play/blob/"
        old=prefix+REVIEWED_PIN_BASES[member][PACE]+"/"+PACE+"\\nPreserve S19 and S25"
        new=old.replace(REVIEWED_PIN_BASES[member][PACE],module.PACE_SUCCESSOR_REF)
        expected=blob(old)["sha"]
        policy={"links":{PACE:{"revision":module.PACE_SUCCESSOR_REF,
                 "blob":module.PACE_SUCCESSOR_BLOB,"same_content_as_main":True,
                 "revision_ancestor_of_main":True}}}
        self.assertTrue(module.pace_refreshed_entry(member,new,expected,policy))
        self.assertFalse(module.pace_refreshed_entry(member,new.replace("Preserve","Skip"),expected,policy))
        self.assertFalse(module.pace_refreshed_entry(member,new+"\\n"+new,expected,policy))
        for key,value in (("revision",A),("blob",A),("same_content_as_main",False),
                          ("revision_ancestor_of_main",False)):
            bad=deepcopy(policy);bad["links"][PACE][key]=value
            self.assertFalse(module.pace_refreshed_entry(member,new,expected,bad))


class AdmV18CompatibilityTests(unittest.TestCase):
    def test_adm_v18_pair_is_scoped_and_unknown_future_pair_remains_review(self):
        import implementation_audit as module
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:module.SCI_SUCCESSOR_MASTER,
                       PAIR:module.ADM_V18_PAIR,PACE:module.PACE_SUCCESSOR_BLOB})
        for member in CONTRACT_PATHS:
            r=contract_review(None,member,A,B,{},canonical,{"content_compatible":False},{})
            self.assertEqual(r["changed_dependencies"],[])
            self.assertEqual(r["status"],"REVIEW_REQUIRED")
            self.assertEqual(r.get("review_profile")=="ADM_V18_EXACT_SUCCESSOR",
                             member in ("AP","PLAY","SIM"))
        canonical[PAIR]=A
        for member in CONTRACT_PATHS:
            r=contract_review(None,member,A,B,{},canonical,{}, {})
            self.assertEqual(r["changed_dependencies"],[PAIR] if member in ("AP","PLAY","SIM") else [])

    def test_adm_v18_requires_exact_candidate_and_current_integrated_pins(self):
        import implementation_audit as module
        from copy import deepcopy
        for member,entry in module.ADM_V18_ENTRIES.items():
            receipt=module.ADM_UNI_SUCCESSOR_REVIEWS[member]
            canonical=dict(REVIEWED_CANONICAL,**{MASTER:module.SCI_SUCCESSOR_MASTER,
                           PAIR:module.ADM_V18_PAIR,PACE:module.PACE_SUCCESSOR_BLOB})
            refs={MASTER:module.ADM_UNI_SUCCESSOR_REF,PAIR:module.ADM_V18_REF,PACE:module.PACE_SUCCESSOR_REF}
            policy={"entry":PROMPT,"entry_blob":entry,"content_compatible":True,
                    "links":{d:{"revision":ref,"blob":canonical[d],"same_content_as_main":True,
                                "revision_ancestor_of_main":True} for d,ref in refs.items()}}
            tree={PROMPT:entry,**receipt["authority"],**{p:A for p in LOCAL_AUTHORITY[member] if p not in receipt["authority"]}}
            text="\\n".join("https://github.com/c2melendez/Academia_Play/blob/"+B+"/"+d for d in module.EXTRA_LINKS[member])
            if member=="SIM":
                text+="\\nhttps://github.com/c2melendez/desafio-gramatical/blob/"+module.PLAY_RUBRIC_REF+"/"+PROMPT
            def read(get,repo,sha,path):
                return ("rubric",module.PLAY_RUBRIC_BLOB) if repo==REPOS["PLAY"] and sha==module.PLAY_RUBRIC_REF else (text,entry)
            with patch.object(module,"read_text",side_effect=read),patch.object(module,"verify_supplementary_pin",return_value={"scope":"fixture"}):
                r=contract_review(None,member,A,B,tree,canonical,policy,{})
                self.assertEqual(r["status"],"INTEROPERABILITY_VERIFIED")
                self.assertEqual(r["authority"],"STEM_01_INTEROPERABILITY_ONLY_NO_PRODUCT_PASS")
                for dest in (MASTER,PAIR,PACE):
                    for key,value in (("revision",A),("blob",A),("revision_ancestor_of_main",False)):
                        bad=deepcopy(policy);bad["links"][dest][key]=value
                        self.assertEqual(contract_review(None,member,A,B,tree,canonical,bad,{})["status"],"REVIEW_REQUIRED")
                bad=deepcopy(policy);bad["entry_blob"]=receipt["entry"]
                self.assertEqual(contract_review(None,member,A,B,tree,canonical,bad,{})["status"],"REVIEW_REQUIRED")
                authority=next(iter(receipt["authority"]))
                self.assertEqual(contract_review(None,member,A,B,dict(tree,**{authority:A}),canonical,policy,{})["status"],"REVIEW_REQUIRED")


class AdmV19CompatibilityTests(unittest.TestCase):
    def test_exact_adm_only_master_preserves_independent_scope(self):
        import implementation_audit as m
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:m.ADM_V19_MASTER,PAIR:m.ADM_V19_PAIR,PACE:m.PACE_SUCCESSOR_BLOB})
        for member in CONTRACT_PATHS:
            r=contract_review(None,member,A,B,{},canonical,{"content_compatible":False},{})
            self.assertEqual(r["changed_dependencies"],[])
            self.assertEqual(r["status"],"REVIEW_REQUIRED")
            self.assertEqual(m.adm_v19_unaffected_master(member,canonical,m.SCI_SUCCESSOR_MASTER),
                             member in ("LITE","PLUS","UNI"))
            self.assertFalse(m.adm_v19_unaffected_master(member,canonical,A))
        canonical[MASTER]=A
        for member in CONTRACT_PATHS:
            self.assertIn(MASTER,contract_review(None,member,A,B,{},canonical,{}, {})["changed_dependencies"])
            self.assertFalse(m.adm_v19_unaffected_master(member,canonical,m.SCI_SUCCESSOR_MASTER))

    def test_exact_adm_entries_require_new_pins_and_native_authority(self):
        import implementation_audit as m
        from copy import deepcopy
        canonical=dict(REVIEWED_CANONICAL,**{MASTER:m.ADM_V19_MASTER,PAIR:m.ADM_V19_PAIR,PACE:m.PACE_SUCCESSOR_BLOB})
        for member,entry in m.ADM_V19_ENTRIES.items():
            authority=dict(m.ADM_UNI_SUCCESSOR_REVIEWS[member]["authority"])
            if member=="PLAY":authority["qa/certification/rdg/README.md"]=m.ADM_V19_PLAY_RDG
            refs={MASTER:m.ADM_V19_REF,PAIR:m.ADM_V19_REF,PACE:m.PACE_SUCCESSOR_REF}
            policy={"entry":PROMPT,"entry_blob":entry,"content_compatible":True,
                    "links":{d:{"revision":ref,"blob":canonical[d],"same_content_as_main":True,
                                "revision_ancestor_of_main":True} for d,ref in refs.items()}}
            tree={PROMPT:entry,**authority,**{p:A for p in LOCAL_AUTHORITY[member] if p not in authority}}
            txt="\\n".join("https://github.com/c2melendez/Academia_Play/blob/"+B+"/"+d for d in m.EXTRA_LINKS[member])
            if member=="SIM":txt+="\\nhttps://github.com/c2melendez/desafio-gramatical/blob/"+m.PLAY_RUBRIC_REF+"/"+PROMPT
            def read(get,repo,sha,path):
                return ("rubric",m.PLAY_RUBRIC_BLOB) if repo==REPOS["PLAY"] and sha==m.PLAY_RUBRIC_REF else (txt,entry)
            with patch.object(m,"read_text",side_effect=read),patch.object(m,"verify_supplementary_pin",return_value={"scope":"fixture"}):
                self.assertEqual(contract_review(None,member,A,B,tree,canonical,policy,{})["status"],"INTEROPERABILITY_VERIFIED")
                for dest in refs:
                    for k,v in (("revision",A),("blob",A),("revision_ancestor_of_main",False)):
                        bad=deepcopy(policy);bad["links"][dest][k]=v
                        self.assertEqual(contract_review(None,member,A,B,tree,canonical,bad,{})["status"],"REVIEW_REQUIRED")
                bad=deepcopy(policy);bad["entry_blob"]=m.ADM_V18_ENTRIES[member]
                self.assertEqual(contract_review(None,member,A,B,tree,canonical,bad,{})["status"],"REVIEW_REQUIRED")
                for p in authority:
                    self.assertEqual(contract_review(None,member,A,B,dict(tree,**{p:A}),canonical,policy,{})["status"],"REVIEW_REQUIRED")

    def test_adm_pages_predecessor_is_scoped_to_the_integrated_pair(self):
        import implementation_audit as m
        previous = "53dc626dad55facd0b2447f6302a3e44139d168f"
        current = "6023acff082de404bb2eedd234bea9c3b0c3f95a"
        pin = "4b81f5c9c0b20b1fa1f68a5def30b14c11750cfe"
        prefix = "https://github.com/c2melendez/Academia_Play/blob/" + pin + "/"
        entry = "Enmienda STEM-08 v1.2\n" + "\n".join(prefix + d for d in (MASTER, PACE, PAIR))

        def observe(member, source=previous, target=current, ancestor=pin):
            def read(get, repo, sha, path):
                if path in (PROMPT, SCI_PROMPT):
                    return entry, A
                return "", source if path == MASTER else B
            with patch.object(m, "read_text", side_effect=read):
                report = policy_check(lambda *_: {"merge_base_commit": {"sha": ancestor}},
                                      member, REPOS.get(member, REPOS["AP"]), A, B,
                                      {MASTER: target, PACE: B, PAIR: B})
            return report["links"][MASTER]

        for member in ("PLAY", "SIM"):
            link = observe(member)
            self.assertEqual(link["status"], "SCOPED_COMPATIBLE_PREDECESSOR")
            self.assertFalse(link["same_content_as_main"])
            for change in (dict(source=A), dict(target=A), dict(ancestor=A)):
                self.assertEqual(observe(member, **change)["status"], "STALE_OR_DIFFERENT_CONTENT")
        for member in ("LITE", "PLUS", "AP", "UNI"):
            self.assertEqual(observe(member)["status"], "STALE_OR_DIFFERENT_CONTENT")

    def test_policy_marks_predecessor_without_claiming_equal_bytes(self):
        import implementation_audit as m
        canonical={MASTER:m.ADM_V19_MASTER,PACE:m.PACE_SUCCESSOR_BLOB}
        for member in ("LITE","PLUS","UNI"):
            url="https://github.com/c2melendez/Academia_Play/blob/"+m.SCI_SUCCESSOR_REF+"/"
            txt="Enmienda STEM-08 v1.2\\n"+url+MASTER+"\\n"+url+PACE
            def read(get,repo,sha,path):
                if path in (PROMPT,m.SCI_PROMPT):return txt,A
                return ("",m.SCI_SUCCESSOR_MASTER if path==MASTER else m.PACE_SUCCESSOR_BLOB)
            with patch.object(m,"read_text",side_effect=read):
                r=policy_check(lambda *args:{"merge_base_commit":{"sha":m.SCI_SUCCESSOR_REF}},member,REPOS["AP"],A,B,canonical)
                self.assertTrue(r["content_compatible"])
                self.assertFalse(r["links"][MASTER]["same_content_as_main"])
                self.assertEqual(r["links"][MASTER]["status"],"SCOPED_COMPATIBLE_PREDECESSOR")


class AdmPilotPublicationTests(unittest.TestCase):
    def capture(self):
        from implementation_audit import RENDER_SERVICES
        return {"schema":1,"source":"DIRECT_RENDER_CONNECTOR_OBSERVATION","scope":"HISTORICAL_PUBLICATION_ONLY",
                "observations":[{"member":"PLAY","repository":REPOS["PLAY"],"branch":"main","service":RENDER_SERVICES["PLAY"],
                    "deploy":"dep-abc","checkout":A,"status":"live","finished_at":"2026-12-03T09:00:00Z",
                    "provider_updated_at":"2026-12-03T09:01:00Z"}]}
    def test_matching_snapshot_is_not_fresh_provider_or_closure(self):
        from implementation_audit import publication_match,adm_pilot_scope
        native={"status":"NATIVE_PILOT_EXECUTION_VERIFIED","checkout":A,"run_id":1,
                "individual_evidence":{"status":"INDIVIDUAL_RECEIPTS_VERIFIED"}}
        p=publication_match(self.capture(),"PLAY",A,native)
        self.assertEqual(p["status"],"RECORDED_LIVE_AND_NATIVE_CI_SHA_MATCH")
        self.assertFalse(p["current_live_verified"])
        self.assertFalse(p["closure_authorized"])
        s=adm_pilot_scope("PLAY",native,{"status":"INTEROPERABILITY_VERIFIED"},p,[])
        self.assertEqual(s["status"],"QA_SCOPE_EVIDENCE_RECONCILED")
        self.assertFalse(s["closure_authorized"])
        self.assertEqual(adm_pilot_scope("SIM",native,{"status":"INTEROPERABILITY_VERIFIED"},p,[])["status"],"REVIEW_REQUIRED")
    def test_snapshot_rejects_mismatches_and_cannot_replace_ci(self):
        from implementation_audit import publication_match
        native={"status":"NATIVE_PILOT_EXECUTION_VERIFIED","checkout":A,"run_id":1}
        self.assertEqual(publication_match(self.capture(),"PLAY",B,native)["status"],"HISTORICAL_DIFFERENT_CHECKOUT")
        self.assertEqual(publication_match(self.capture(),"PLAY",A,{})["status"],"NATIVE_CI_NOT_VERIFIED")
        for key,value in (("service","srv-other"),("repository",REPOS["SIM"]),("branch","other"),("deploy","bad"),("finished_at","2027-01-01T00:00:00Z")):
            data=self.capture();data["observations"][0][key]=value
            self.assertEqual(publication_match(data,"PLAY",A,native)["status"],"UNKNOWN")
        data=self.capture();data["observations"]*=2
        self.assertEqual(publication_match(data,"PLAY",A,native)["status"],"UNKNOWN")


class ReviewedAdmPilotClosureTests(unittest.TestCase):
    def evidence(self,member):
        from implementation_audit import ADM_PILOT_REVIEW,ADM_PILOT_REVIEW_CONTRACTS,ADM_PILOT_REVIEW_CAPTURE
        from pilot import FROZEN_IDS
        r=ADM_PILOT_REVIEW[member]
        native={"status":"NATIVE_PILOT_EXECUTION_VERIFIED","checkout":r["checkout"],
                "certification_transfer":False,**{k:r[k] for k in ("run_id","job_id","job_log_sha256")},
                "individual_evidence":{"status":"INDIVIDUAL_RECEIPTS_VERIFIED",
                    "records":[{"id":i,"certification_transfer":False} for i in sorted(FROZEN_IDS)]}}
        if member=="SIM":
            native["scoring_evidence"]={"status":"NATIVE_SCORING_ORACLE_VERIFIED","contract_status":"REVIEWED_PAIR_BLOB_MATCHES",
                    "checkout":r["checkout"],"certification_transfer":False,"scenario_summary":{"model_checks":112}}
        scoped={"status":"QA_SCOPE_EVIDENCE_RECONCILED","publication":{"status":"RECORDED_LIVE_AND_NATIVE_CI_SHA_MATCH",
                "checkout":r["checkout"],"run_id":r["run_id"],"deploy":r["deploy"]}}
        return [member,r["checkout"],native,scoped,ADM_PILOT_REVIEW_CAPTURE,dict(ADM_PILOT_REVIEW_CONTRACTS)]

    def test_exact_review_closes_only_transversal_scope(self):
        from implementation_audit import reviewed_adm_pilot_closure
        for member in ("PLAY","SIM"):
            result=reviewed_adm_pilot_closure(*self.evidence(member))
            self.assertTrue(result["closure_authorized"])
            self.assertEqual(result["status"],"IMPLEMENTATION_SCOPE_VERIFIED")
            self.assertFalse(result["certification_transfer"])
            self.assertFalse(result["reuse_authorized"])
            self.assertFalse(result["current_live_verified_by_ci"])

    def test_review_cannot_transfer_to_successor_or_changed_dependencies(self):
        from implementation_audit import reviewed_adm_pilot_closure
        for index,value in [(1,B),(4,B),(5,{})]:
            args=self.evidence("PLAY");args[index]=value
            self.assertFalse(reviewed_adm_pilot_closure(*args)["closure_authorized"])
        for field,value in (("run_id",1),("job_id",1),("job_log_sha256","b"*64),("status","UNKNOWN"),("certification_transfer",True)):
            args=self.evidence("SIM");args[2][field]=value
            self.assertFalse(reviewed_adm_pilot_closure(*args)["closure_authorized"])

    def test_missing_individual_scoring_or_publication_never_closes(self):
        from implementation_audit import reviewed_adm_pilot_closure
        for member in ("PLAY","SIM"):
            args=self.evidence(member);args[2]["individual_evidence"]["records"].pop()
            self.assertFalse(reviewed_adm_pilot_closure(*args)["closure_authorized"])
            args=self.evidence(member);args[3]["publication"]["deploy"]="dep-other"
            self.assertFalse(reviewed_adm_pilot_closure(*args)["closure_authorized"])
            args=self.evidence(member);args[3]["status"]="REVIEW_REQUIRED"
            self.assertFalse(reviewed_adm_pilot_closure(*args)["closure_authorized"])
        args=self.evidence("SIM");args[2].pop("scoring_evidence")
        self.assertFalse(reviewed_adm_pilot_closure(*args)["closure_authorized"])


class ReviewedUniReceiptClosureTests(unittest.TestCase):
    def receipt(self):
        from copy import deepcopy
        from implementation_audit import UNI_RECEIPT_REVIEW
        return deepcopy({
            "checkout":UNI_RECEIPT_REVIEW["checkout"],
            "authority":"DIAGNOSTIC_ONLY_NO_PASS",
            "schema_version":"stem-uni-receipts/v2",
            "status":"OBSERVED",
            "selection":"PINNED_PRIOR_VERIFIED_CHECKPOINT",
            "dependency_fingerprints":{
                "schema":"stem-05-dependency-fingerprint/v1",
                "graph_complete":True,
                "baseline":{"last_verified_checkpoint_sha":UNI_RECEIPT_REVIEW["checkout"]},
                "head":{"checkout_sha":UNI_RECEIPT_REVIEW["checkout"]},
                "candidate":{"checkout_sha":UNI_RECEIPT_REVIEW["checkout"]},
                "families":[{"family":f"F{i:02d}","complete":True,
                             "fingerprint_sha256":"a"*64} for i in range(1,68)],
            },
            "manifest_blob":UNI_RECEIPT_REVIEW["manifest_blob"],
            "suite_observations":{"contracts":"COMPLETE","browser":"COMPLETE"},
            "registered_modules_observed":10,"registered_modules_total":10,
            "provenance":deepcopy(UNI_RECEIPT_REVIEW["provenance"]),
            "lab":{"authority":"DIAGNOSTIC_ONLY_NO_PASS","checkout":UNI_RECEIPT_REVIEW["checkout"],
                   "inventory_blob":UNI_RECEIPT_REVIEW["lab_inventory_blob"],
                   "families_total":67,"families_all_scenarios_observed_ok":67,
                   "scenarios_total":162,"scenarios_observed_ok":162,"browser_receipt_complete":True},
        })

    def test_v1_receipt_without_dependency_fingerprints_never_closes_stem05(self):
        from copy import deepcopy
        from implementation_audit import reviewed_uni_receipt_closure
        receipt=deepcopy(self.receipt())
        receipt.pop("schema_version",None)
        receipt.pop("dependency_fingerprints",None)
        result=reviewed_uni_receipt_closure(receipt)
        self.assertFalse(result["closure_authorized"])
        self.assertEqual(result["status"],"REVIEW_REQUIRED")
        self.assertIn("criterion-level dependency fingerprints",result["reason"])

    def test_incomplete_dependency_graph_never_closes_stem05(self):
        from copy import deepcopy
        from implementation_audit import reviewed_uni_receipt_closure
        receipt=deepcopy(self.receipt())
        receipt["dependency_fingerprints"]["graph_complete"]=False
        result=reviewed_uni_receipt_closure(receipt)
        self.assertFalse(result["closure_authorized"])
        self.assertEqual(result["status"],"REVIEW_REQUIRED")

    def test_exact_receipt_closes_uni_stem05_scope_only(self):
        from implementation_audit import reviewed_uni_receipt_closure,apply_uni_receipt_closure
        result=reviewed_uni_receipt_closure(self.receipt())
        self.assertTrue(result["closure_authorized"])
        self.assertEqual(result["status"],"IMPLEMENTATION_SCOPE_VERIFIED")
        self.assertFalse(result["certification_transfer"])
        self.assertFalse(result["reuse_authorized"])
        self.assertFalse(result["current_live_verified_by_ci"])
        self.assertNotIn("reviewed_producer",result)
        cell=derive_cell("AP",5,(),{"AP":{p:A for p in ("sistema-maestro/stem/frontend_evidence.py","sistema-maestro/stem/adm_evidence.py","sistema-maestro/stem/sci_evidence.py")}},None,None,{},A)
        self.assertEqual(cell["state"],"PARCIAL")
        apply_uni_receipt_closure(cell,self.receipt())
        self.assertEqual(cell["state"],"IMPLEMENTADO")
        self.assertTrue(cell["closure_authorized"])

    def test_receipt_mutation_or_absence_never_closes(self):
        from implementation_audit import reviewed_uni_receipt_closure,apply_uni_receipt_closure
        for missing in (None,{},[]):
            self.assertFalse(reviewed_uni_receipt_closure(missing)["closure_authorized"])
        mutations=(
            lambda r:r.update(status="INCONCLUSIVE"),
            lambda r:r.update(authority="PASS"),
            lambda r:r.update(selection="OTHER"),
            lambda r:r.update(checkout=B),
            lambda r:r.update(manifest_blob=B),
            lambda r:r.update(suite_observations={"contracts":"COMPLETE","browser":"INCOMPLETE"}),
            lambda r:r.update(registered_modules_observed=9),
            lambda r:r.update(registered_modules_total=11),
            lambda r:r["provenance"]["contracts"].update(run_id=1),
            lambda r:r["provenance"]["contracts"].update(attempt=2),
            lambda r:r["provenance"]["contracts"].update(job_id=1),
            lambda r:r["provenance"]["contracts"].update(artifact_id=1),
            lambda r:r["provenance"]["contracts"].update(digest="sha256:"+"b"*64),
            lambda r:r["provenance"]["contracts"].update(tests_run=1),
            lambda r:r["provenance"]["browser"].update(tests_run=1),
            lambda r:r["provenance"].pop("browser"),
            lambda r:r["lab"].update(inventory_blob=B),
            lambda r:r["lab"].update(families_all_scenarios_observed_ok=66),
            lambda r:r["lab"].update(scenarios_observed_ok=161),
            lambda r:r["lab"].update(browser_receipt_complete=False),
            lambda r:r["lab"].update(authority="PASS"),
        )
        for mutate in mutations:
            receipt=self.receipt();mutate(receipt)
            self.assertFalse(reviewed_uni_receipt_closure(receipt)["closure_authorized"])
            cell=derive_cell("AP",5,(),{"AP":{p:A for p in ("sistema-maestro/stem/frontend_evidence.py","sistema-maestro/stem/adm_evidence.py","sistema-maestro/stem/sci_evidence.py")}},None,None,{},A)
            apply_uni_receipt_closure(cell,receipt)
            self.assertEqual(cell["state"],"PARCIAL")
            self.assertFalse(cell["closure_authorized"])


class ReviewedUniStem07ClosureTests(unittest.TestCase):
    def tree(self):
        from implementation_audit import STEM07_REVIEW
        return dict(STEM07_REVIEW["blobs"])

    def test_exact_inventory_blobs_close_uni_stem07_scope_only(self):
        from implementation_audit import STEM07_REVIEW,reviewed_uni_stem07_closure,apply_uni_stem07_closure
        result=reviewed_uni_stem07_closure(self.tree())
        self.assertTrue(result["closure_authorized"])
        self.assertEqual(result["status"],"IMPLEMENTATION_SCOPE_VERIFIED")
        self.assertEqual(result["reviewed_provenance"],STEM07_REVIEW["provenance"]["contracts"])
        self.assertFalse(result["certification_transfer"])
        self.assertFalse(result["reuse_authorized"])
        self.assertFalse(result["redistribution_authorized"])
        cell=derive_cell("AP",7,(),{"AP":{p:STEM07_REVIEW["blobs"][p] for p in ("sistema-maestro/stem/mm110_inventory.py",)}, "UNI":{p:STEM07_REVIEW["blobs"][p] for p in ("sistema-maestro/pilot/stem_area_grid.js","sistema-maestro/pilot/mm110_m1.html")}},None,None,{},A)
        self.assertEqual(cell["state"],"PARCIAL")
        apply_uni_stem07_closure(cell,self.tree())
        self.assertEqual(cell["state"],"IMPLEMENTADO")
        self.assertTrue(cell["closure_authorized"])

    def test_inventory_or_consumer_change_never_closes(self):
        from implementation_audit import STEM07_REVIEW,reviewed_uni_stem07_closure,apply_uni_stem07_closure
        for path in STEM07_REVIEW["blobs"]:
            tree=self.tree();tree[path]=B
            result=reviewed_uni_stem07_closure(tree)
            self.assertFalse(result["closure_authorized"])
            self.assertEqual(result["status"],"REVIEW_REQUIRED")
            ap={p:tree[p] for p in ("sistema-maestro/stem/mm110_inventory.py",)}
            uni={p:tree[p] for p in ("sistema-maestro/pilot/stem_area_grid.js","sistema-maestro/pilot/mm110_m1.html")}
            cell=derive_cell("AP",7,(),{"AP":ap,"UNI":uni},None,None,{},A)
            apply_uni_stem07_closure(cell,tree)
            self.assertEqual(cell["state"],"PARCIAL")
            self.assertFalse(cell["closure_authorized"])
        missing=self.tree();missing.pop("sistema-maestro/stem/mm110_inventory.py")
        self.assertFalse(reviewed_uni_stem07_closure(missing)["closure_authorized"])
        for empty in (None,{},[]):
            self.assertFalse(reviewed_uni_stem07_closure(empty)["closure_authorized"])

    def test_reviewed_receipt_mutation_never_closes(self):
        from copy import deepcopy
        from unittest.mock import patch
        from implementation_audit import STEM07_REVIEW,reviewed_uni_stem07_closure
        mutations=(
            lambda r:r.update(run_id=1),
            lambda r:r.update(job_id=1),
            lambda r:r.update(artifact_id=1),
            lambda r:r.update(digest="sha256:"+"b"*64),
            lambda r:r.update(module_tests=18),
            lambda r:r.update(tests_run=0),
        )
        for mutate in mutations:
            reviewed=deepcopy(STEM07_REVIEW)
            mutate(reviewed["provenance"]["contracts"])
            with patch("implementation_audit.STEM07_REVIEW",reviewed):
                self.assertFalse(reviewed_uni_stem07_closure(self.tree())["closure_authorized"])


class ReviewedUniExtendedClosureTests(unittest.TestCase):
    def trees(self,key):
        from implementation_audit import UNI_EXTENDED_REVIEW
        return {"UNI":dict(UNI_EXTENDED_REVIEW["cells"][key]["blobs"])}

    def test_exact_reviewed_blobs_close_each_uni_scope_only(self):
        from implementation_audit import UNI_EXTENDED_REVIEW,reviewed_uni_extended_closure,apply_uni_extended_closure
        for index in range(9,16):
            key=f"STEM-{index:02d}"
            with self.subTest(stem=key):
                trees=self.trees(key)
                result=reviewed_uni_extended_closure(index,trees)
                self.assertTrue(result["closure_authorized"])
                self.assertEqual(result["status"],"IMPLEMENTATION_SCOPE_VERIFIED")
                self.assertEqual(result["stem"],key)
                self.assertEqual(result["scope"],UNI_EXTENDED_REVIEW["cells"][key]["scope"])
                self.assertEqual(result["reviewed_provenance"]["artifact_id"],18111516803)
                self.assertEqual(result["reviewed_provenance"]["module_tests"],UNI_EXTENDED_REVIEW["cells"][key]["module_tests"])
                self.assertFalse(result["certification_transfer"])
                self.assertFalse(result["reuse_authorized"])
                self.assertFalse(result["publication_authorized"])
                cell=derive_cell("AP",index,(),trees,None,None,{},A)
                apply_uni_extended_closure(cell,index,trees)
                self.assertEqual(cell["state"],"IMPLEMENTADO")
                self.assertTrue(cell["closure_authorized"])
                self.assertEqual(cell["missing_paths"],[])
                self.assertTrue(all(k.startswith("UNI:") for k in cell["observed_blobs"]))

    def test_changed_blob_missing_tree_wrong_index_or_receipt_never_closes(self):
        from copy import deepcopy
        from unittest.mock import patch
        from implementation_audit import UNI_EXTENDED_REVIEW,reviewed_uni_extended_closure,apply_uni_extended_closure
        for index in range(9,16):
            key=f"STEM-{index:02d}"
            for path in UNI_EXTENDED_REVIEW["cells"][key]["blobs"]:
                trees=self.trees(key);trees["UNI"][path]=B
                result=reviewed_uni_extended_closure(index,trees)
                self.assertFalse(result["closure_authorized"])
                self.assertEqual(result["status"],"REVIEW_REQUIRED")
                cell=derive_cell("AP",index,(),self.trees(key),None,None,{},A)
                apply_uni_extended_closure(cell,index,trees)
                self.assertFalse(cell["closure_authorized"])
        for bad in (8,16,0,-1):
            self.assertFalse(reviewed_uni_extended_closure(bad,self.trees("STEM-09"))["closure_authorized"])
        for tree in (None,{},[],{"UNI":{}},{"AP":UNI_EXTENDED_REVIEW["cells"]["STEM-09"]["blobs"]}):
            self.assertFalse(reviewed_uni_extended_closure(9,tree)["closure_authorized"])
        reviewed=deepcopy(UNI_EXTENDED_REVIEW)
        reviewed["cells"]["STEM-10"]["module_tests"]=999
        # module_tests is part of the reviewed scope; mismatched constant is
        # rejected because the closure compares pinned value with expected.
        with patch("implementation_audit.UNI_EXTENDED_REVIEW",reviewed):
            self.assertFalse(reviewed_uni_extended_closure(10,self.trees("STEM-10"))["closure_authorized"])
        for mutate in (
            lambda r:r.update(run_id=1), lambda r:r.update(job_id=1),
            lambda r:r.update(artifact_id=1), lambda r:r.update(digest="sha256:"+"c"*64),
            lambda r:r.update(tests_run=0), lambda r:r.update(attempt=2),
        ):
            reviewed=deepcopy(UNI_EXTENDED_REVIEW)
            mutate(reviewed["provenance"]["contracts"])
            with patch("implementation_audit.UNI_EXTENDED_REVIEW",reviewed):
                self.assertFalse(reviewed_uni_extended_closure(9,self.trees("STEM-09"))["closure_authorized"])


class ReviewedUniBaseClosureTests(unittest.TestCase):
    def trees(self,key):
        from implementation_audit import UNI_BASE_REVIEW
        return {"UNI":dict(UNI_BASE_REVIEW["cells"][key]["blobs"])}

    def test_exact_reviewed_base_blobs_close_scope_only(self):
        from implementation_audit import UNI_BASE_REVIEW,reviewed_uni_base_closure,apply_uni_base_closure
        for index in (1,2,3,4,6,8):
            key=f"STEM-{index:02d}"
            with self.subTest(stem=key):
                trees=self.trees(key)
                result=reviewed_uni_base_closure(index,trees)
                self.assertTrue(result["closure_authorized"])
                self.assertEqual(result["status"],"IMPLEMENTATION_SCOPE_VERIFIED")
                self.assertEqual(result["stem"],key)
                self.assertEqual(result["scope"],UNI_BASE_REVIEW["cells"][key]["scope"])
                self.assertEqual(result["reviewed_provenance"]["artifact_id"],18111516803)
                self.assertEqual(result["reviewed_provenance"]["module_tests"],UNI_BASE_REVIEW["cells"][key]["module_tests"])
                self.assertFalse(result["certification_transfer"])
                self.assertFalse(result["reuse_authorized"])
                self.assertFalse(result["publication_authorized"])
                cell=derive_cell("AP",index,(),trees,None,None,{},A)
                apply_uni_base_closure(cell,index,trees)
                self.assertEqual(cell["state"],"IMPLEMENTADO")
                self.assertTrue(cell["closure_authorized"])
                self.assertEqual(cell["missing_paths"],[])
                self.assertTrue(all(k.startswith("UNI:") for k in cell["observed_blobs"]))

    def test_changed_blob_wrong_index_or_receipt_never_closes(self):
        from copy import deepcopy
        from unittest.mock import patch
        from implementation_audit import UNI_BASE_REVIEW,reviewed_uni_base_closure,apply_uni_base_closure
        for index in (1,2,3,4,6,8):
            key=f"STEM-{index:02d}"
            for path in UNI_BASE_REVIEW["cells"][key]["blobs"]:
                trees=self.trees(key);trees["UNI"][path]=B
                result=reviewed_uni_base_closure(index,trees)
                self.assertFalse(result["closure_authorized"])
                self.assertEqual(result["status"],"REVIEW_REQUIRED")
                cell=derive_cell("AP",index,(),self.trees(key),None,None,{},A)
                apply_uni_base_closure(cell,index,trees)
                self.assertFalse(cell["closure_authorized"])
        for bad in (0,5,7,9,-1,16):
            self.assertFalse(reviewed_uni_base_closure(bad,self.trees("STEM-01"))["closure_authorized"])
        for tree in (None,{},[],{"UNI":{}},{"AP":UNI_BASE_REVIEW["cells"]["STEM-01"]["blobs"]}):
            self.assertFalse(reviewed_uni_base_closure(1,tree)["closure_authorized"])
        reviewed=deepcopy(UNI_BASE_REVIEW)
        reviewed["cells"]["STEM-04"]["module_tests"]=999
        with patch("implementation_audit.UNI_BASE_REVIEW",reviewed):
            self.assertFalse(reviewed_uni_base_closure(4,self.trees("STEM-04"))["closure_authorized"])
        for mutate in (
            lambda r:r.update(run_id=1), lambda r:r.update(job_id=1),
            lambda r:r.update(artifact_id=1), lambda r:r.update(digest="sha256:"+"c"*64),
            lambda r:r.update(tests_run=0), lambda r:r.update(attempt=2),
        ):
            reviewed=deepcopy(UNI_BASE_REVIEW)
            mutate(reviewed["provenance"]["contracts"])
            with patch("implementation_audit.UNI_BASE_REVIEW",reviewed):
                self.assertFalse(reviewed_uni_base_closure(1,self.trees("STEM-01"))["closure_authorized"])


class ReconciliationTests(unittest.TestCase):
    def test_paa_native_runner_scope_without_automatic_closure(self):
        paths = {"scripts/qa-module.mjs", "scripts/check-syntax.mjs",
                 "tests/qa-module.test.js", "tests/check-syntax.test.js"}
        tree = dict.fromkeys(paths, A)
        cell = derive_cell("SIM", 4, (), {"SIM": tree}, None, None, {}, A)
        self.assertEqual(set(cell["observed_blobs"]), paths)
        self.assertEqual(cell["state"], "PARCIAL")
        self.assertFalse(cell["closure_authorized"])
        self.assertEqual(derive_cell("SIM", 4, (), {"PLAY": tree}, None, None, {}, A)["state"],
                         "NO_VERIFICADO")
        del tree["scripts/check-syntax.mjs"]
        self.assertEqual(derive_cell("SIM", 4, (), {"SIM": tree}, None, None, {}, A)["missing_paths"],
                         ["scripts/check-syntax.mjs"])
        self.assertIn("GitHub Pages", derive_cell("SIM", 2, (), {}, None, None, {}, A)["next_action"])


    def test_complete_inventory_without_cross_branch_credit(self):
        import implementation_audit as audit
        rows = [derive_cell(m, n, (), {}, None, None, {}, A)
                for m in REPOS for n in range(1, 16)]
        self.assertEqual(audit.summarize_matrix(rows)["total"], 75)
        with self.assertRaises(ValueError):
            audit.summarize_matrix(rows[:-1]+[rows[0]])
        witness = {p: A for p in audit.EXTENDED_SCOPE["AP"][0][1]}
        for key, expected in (("AP", "NO_VERIFICADO"), ("UNI", "PARCIAL")):
            cell = derive_cell("AP", 9, (), {key: witness}, None, None, {}, A)
            self.assertEqual(cell["state"], expected)
            self.assertFalse(cell["closure_authorized"])

    def test_identity_is_scoped_and_does_not_promote(self):
        import implementation_audit as audit
        import json
        trees = {"AP": {audit.ROOT+"v2.2/PROMPT_"+k+".md": v
                        for k, v in audit.PROFILE_BLOBS.items()}}
        for m, entry in audit.PROFILE_ENTRIES.items():
            trees[m] = {SCI_PROMPT if m in ("LITE", "PLUS") else PROMPT: entry}
        heads = dict.fromkeys(trees, A)
        heads["UNI"] = B
        branches = dict.fromkeys(trees, "main")
        branches["UNI"] = "curriculum/mm110"
        branches["LITE"] = branches["PLUS"] = "qa/syntax-audit-in625-a1"
        def build_rows():
            result=[]
            for member in REPOS:
                for number in range(1,16):
                    cell_head=audit.matrix_cell_head(member,heads,branches)
                    cell=derive_cell(member,number,(),{},None,None,{},cell_head)
                    cell["branch"]=branches.get("UNI") if member=="AP" else branches.get(member)
                    result.append(cell)
            return result
        rows=build_rows()
        native = {"repository": REPOS["PLAY"], "schema": 1,
                  "authority": "STEM_V22_COORDINATION_OBSERVATION_ONLY_NO_PASS",
                  "cells": [{"mechanism": f"STEM-{i:02d}", "estado_legacy": "IMPLEMENTADO",
                             "estado_vigencia": "VIGENTE"} for i in range(1, 16)]}
        source = blob(json.dumps(native))
        trees["PLAY"][audit.NATIVE_ADM] = source["sha"]
        reads = []
        def get(repo, path):
            reads.append((repo, path))
            return source
        def check():
            rows[:] = build_rows()
            return audit.reconcile_profiles(get, heads, branches, trees, rows)["members"]
        result = check()
        self.assertEqual(reads, [(REPOS["PLAY"], "contents/"+audit.NATIVE_ADM+"?ref="+A)])
        self.assertEqual(result["PLAY"]["count"], 15)
        self.assertEqual(sum("native_observation" in c for c in rows), 15)
        self.assertFalse(any(c["closure_authorized"] for c in rows))
        self.assertTrue(all(v["identity"] == "MATCHED" for v in result.values()))
        for wrong, affected in [(["UNI"], {"UNI"}), (["PLAY"], {"PLAY"}),
                                (["LITE", "PLUS"], {"LITE", "PLUS"}), (["AP"], set(result))]:
            saved = branches.copy()
            branches.update(dict.fromkeys(wrong, "other"))
            observed = check()
            self.assertEqual({m for m, item in observed.items() if item["identity"] != "MATCHED"}, affected)
            if "PLAY" in affected:
                self.assertFalse(any("native_observation" in c for c in rows))
            branches.update(saved)
        adm = audit.ROOT+"v2.2/PROMPT_ADM.md"
        trees["AP"][adm] = B
        self.assertEqual({m for m, item in check().items() if item["identity"] != "MATCHED"}, {"PLAY", "SIM"})
        trees["AP"][adm] = audit.PROFILE_BLOBS["ADM"]
        trees["AP"][audit.ROOT+"v2.2/PROMPT_UNI.md"] = B
        trees["PLAY"][audit.NATIVE_ADM] = B
        result = check()
        self.assertEqual(result["PLAY"]["native"], "REVIEW_REQUIRED")
        self.assertFalse(any("native_observation" in c for c in rows))
        self.assertEqual([m for m,v in result.items() if v["identity"] != "MATCHED"], ["UNI"])
        native["cells"][-1] = native["cells"][0]
        with self.assertRaises(ValueError):
            audit.native_observations("PLAY", "main", native)

    def test_science_member_and_branch_are_not_interchangeable(self):
        import implementation_audit as audit
        cells = {f"SL-{n:02d}": {"mechanism": f"STEM-{n:02d}", "state": "NO_VERIFICADO"}
                 for n in range(1, 16)}
        series = {"product": REPOS["LITE"], "cells": cells,
                  "authority": "STEM_EXECUTOR_OBSERVATION_ONLY_NO_PASS_NO_REUSE"}
        doc = {"repository": REPOS["LITE"], "canonical_branch": "qa/branch",
               "schema_version": 1, "v2_reconciliation": {"stem_sci_cells_20261218": series}}
        self.assertEqual(len(audit.native_observations("LITE", "qa/branch", doc)), 15)
        for member, branch in (("PLUS", "qa/branch"), ("LITE", "main")):
            with self.assertRaises(ValueError):
                audit.native_observations(member, branch, doc)
        cells["SL-01"] = cells["SL-02"]
        with self.assertRaises(ValueError):
            audit.native_observations("LITE", "qa/branch", doc)
        with self.assertRaises(ValueError):
            audit.unique_fields([("SL-01", 1), ("SL-01", 2)])


class CurrentContractTests(unittest.TestCase):
    def setUp(self):
        import implementation_audit as m
        self.m = m
        self.branches = dict(AP="main", UNI="curriculum/mm110", PLAY="main", SIM="main",
                             LITE="qa/syntax-audit-in625-a1", PLUS="qa/syntax-audit-in625-a1")
        self.coord = dict(m.CURRENT_DEPENDENCIES)
        self.coord[m.CURRENT_CUT] = m.CURRENT_CUT_BLOB
        for name, digest in m.PROFILE_BLOBS.items():
            self.coord[m.ROOT + "v2.2/PROMPT_" + name + ".md"] = digest

    def inputs(self, member):
        m = self.m
        entry = SCI_PROMPT if member in ("LITE", "PLUS") else PROMPT
        tree = dict.fromkeys(m.LOCAL_AUTHORITY[member], A)
        tree.update(m.CURRENT_LOCAL[member])
        tree[entry] = m.CURRENT_ENTRIES[member]
        return tree, {"entry": entry, "entry_blob": tree[entry]}

    def check(self, member, tree=None, coord=None):
        original, policy = self.inputs(member)
        return self.m.current_authorities(member, original if tree is None else tree,
                                          self.coord if coord is None else coord,
                                          self.m.CURRENT_DEPENDENCIES, policy, self.branches)

    def test_native_authority_and_continuity_are_mandatory_per_role(self):
        for member in self.branches:
            with self.subTest(member=member):
                tree, policy = self.inputs(member)
                self.assertIn(MASTER, self.check(member))
                for path in self.m.CURRENT_LOCAL[member]:
                    with self.assertRaises(ValueError):
                        self.check(member, {**tree, path: B})
                for path in self.m.LOCAL_AUTHORITY[member]:
                    with self.assertRaises(ValueError):
                        self.check(member, {p: v for p, v in tree.items() if p != path})
                with self.assertRaises(ValueError):
                    self.check(member, {**tree, policy["entry"]: A})

    def test_profile_impact_is_local_and_diagnostics_are_shared(self):
        for path, affected in (
            (MASTER, self.branches), (PACE, self.branches), (PAIR, ("AP", "PLAY", "SIM")),
            (self.m.ROOT+"v2.2/PROMPT_SCI.md", ("AP", "LITE", "PLUS")),
            (self.m.ROOT+"v2.2/PROMPT_ADM.md", ("AP", "PLAY", "SIM")),
            (self.m.ROOT+"v2.2/PROMPT_UNI.md", ("AP", "PLAY", "SIM", "UNI")),
        ):
            for member in self.branches:
                with self.subTest(member=member, path=path):
                    changed = dict(self.coord, **{path: A})
                    if member in affected:
                        with self.assertRaises(ValueError):
                            self.check(member, coord=changed)
                    else:
                        self.assertEqual(self.check(member), self.check(member, coord=changed))

    def test_no_branch_or_product_substitution(self):
        self.branches["LITE"] = "main"
        self.branches["UNI"] = "main"
        for member in ("LITE", "PLUS", "UNI"):
            with self.assertRaises(ValueError):
                self.check(member)
        with self.assertRaises(ValueError):
            self.check("PLAY", self.inputs("SIM")[0])
        self.check("AP")

    def test_coordinator_review_preserves_prior_and_cannot_close_a_cell(self):
        m = self.m
        tree, policy = self.inputs("AP")
        tree.update(self.coord)
        policy["content_compatible"] = True
        policy["links"] = {p: dict(revision=B, blob=tree[p], same_content_as_main=True,
                                  revision_ancestor_of_main=True, status="COMPATIBLE_CONTENT")
                           for p in (MASTER, PACE)}
        prior = {"status": "REVIEW_REQUIRED", "role": m.ROLES["AP"],
                 "license": m.license_scope(tree, {}),
                 "reason": "canonical contract changed; review compatibility"}
        def reconcile(ancestor):
            out = {"AP": dict(prior)}
            m.reconcile_contracts(lambda *_: {"merge_base_commit": {"sha": ancestor}},
                                  {"AP": B}, self.branches, {"AP": tree}, m.CURRENT_DEPENDENCIES,
                                  {"AP": policy}, out)
            return out["AP"]
        with patch.object(m, "read_text", return_value=("", tree[PROMPT])):
            result = reconcile(m.CURRENT_COORDINATOR)
            self.assertEqual("INTEROPERABILITY_VERIFIED", result["status"])
            self.assertEqual(prior, result["historical_review"])
            for key in ("closure_authorized", "product_pass", "reuse_authorized",
                        "dispatch_authorized", "publication_authorized"):
                self.assertIs(False, result[key])
            self.assertEqual("REVIEW_REQUIRED", reconcile(A)["status"])
            prior["license"]["redistribution_authorized"] = True
            self.assertEqual("REVIEW_REQUIRED", reconcile(m.CURRENT_COORDINATOR)["status"])


class UniTransitiveDepsTests(unittest.TestCase):
    def test_reconstruct_complete_when_all_blobs_match(self):
        from implementation_audit import (reconstruct_uni_transitive_deps,
                                          UNI_V6_TRANSITIVE_BLOBS)
        tree = dict(UNI_V6_TRANSITIVE_BLOBS)
        result = reconstruct_uni_transitive_deps(tree)
        self.assertTrue(result["complete"])
        self.assertEqual(result["missing"], [])
        self.assertEqual(result["mismatched"], [])
        self.assertIn(PROMPT, result["closure"])
        self.assertIn("sistema-maestro/stem/v2/PROMPT_UNI.md", result["closure"])
        self.assertIn("sistema-maestro/stem/pace.py", result["closure"])

    def test_reconstruct_incomplete_when_blob_missing(self):
        from implementation_audit import (reconstruct_uni_transitive_deps,
                                          UNI_V6_TRANSITIVE_BLOBS)
        tree = dict(UNI_V6_TRANSITIVE_BLOBS)
        del tree["sistema-maestro/RUNBOOK.md"]
        result = reconstruct_uni_transitive_deps(tree)
        self.assertFalse(result["complete"])
        self.assertIn("sistema-maestro/RUNBOOK.md", result["missing"])

    def test_reconstruct_incomplete_when_blob_mismatched(self):
        from implementation_audit import (reconstruct_uni_transitive_deps,
                                          UNI_V6_TRANSITIVE_BLOBS)
        tree = dict(UNI_V6_TRANSITIVE_BLOBS)
        tree["sistema-maestro/GATES.md"] = "0" * 40
        result = reconstruct_uni_transitive_deps(tree)
        self.assertFalse(result["complete"])
        self.assertIn("sistema-maestro/GATES.md", result["mismatched"])

    def test_reconstruct_graph_contains_entry_and_prompt_maestro(self):
        from implementation_audit import (reconstruct_uni_transitive_deps,
                                          UNI_V6_TRANSITIVE_BLOBS)
        tree = dict(UNI_V6_TRANSITIVE_BLOBS)
        result = reconstruct_uni_transitive_deps(tree)
        self.assertIn(PROMPT, result["graph"])
        self.assertIn("sistema-maestro/PROMPT_MAESTRO.md", result["graph"][PROMPT])
        self.assertIn("sistema-maestro/stem/v2/PROMPT_UNI.md",
                      result["graph"]["sistema-maestro/PROMPT_MAESTRO.md"])
