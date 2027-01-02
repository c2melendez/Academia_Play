import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stem"))
from closure_vigence import (
    AUTHORITY, CURRENT, IMPLEMENTED, PENDING, REGRESSION, REQUIREMENTS,
    PLAY, SIM, AP, SEEDS, VerifiedGraph, VerifiedRegression, annotate,
    classify, common_scope_review, complete_contract, digest, impact, native_record, seed_records,
)

A, B, C = "a"*40, "b"*40, "c"*40
D, E = "d"*64, "e"*64


def cell(repo=PLAY, stem="STEM-04", scope="M0", head=B):
    return {"repository": repo, "stem": stem, "scope": scope, "head": head,
            "state": "PARCIAL", "closure_authorized": False, "missing_paths": [],
            "evidence": None}


def record(c, head=A, coordinator=A):
    return {"repository": c["repository"], "stem": c["stem"], "scope": c["scope"],
            "head": head, "coordinator_head": coordinator, "evidence_sha256": D,
            "origin": "NATIVE_SCOPE_REVIEW"}


def graph(dep=A, complete=True, extra=False):
    nodes = {"root": (A, ("runner",)), "runner": (A, ("tool", "oracle")),
             "tool": (dep, ()), "oracle": (A, ())}
    if extra:
        nodes["unrelated"] = (B, ())
    return VerifiedGraph(("root",), nodes, complete)


class ClosureVigenceTests(unittest.TestCase):
    def test_uni_authority_receipt_is_scoped_and_rejects_mismatches(self):
        pins={p:B for p in ("sistema-maestro/CONSTITUCION.md","sistema-maestro/RUNBOOK.md",
              "sistema-maestro/GATES.md","sistema-maestro/stem/policy_sentinel.py",
              "sistema-maestro/tests/test_stem_policy_sentinel.py")}
        files={p:{"checkout_blob":C,"coordinator_blob":C} for p in (
            "sistema-maestro/stem/implementation_audit.py",
            "sistema-maestro/tests/test_stem_implementation_audit.py")}
        c=cell(AP,"STEM-01","Registro maestro",B)
        c.update(state=IMPLEMENTED,closure_authorized=True,branch="curriculum/mm110",
                 observed_blobs={"UNI:"+p:v for p,v in pins.items()})
        c["evidence"]={"status":"IMPLEMENTATION_SCOPE_VERIFIED","authority":"REVIEWED_STEM_BASE_IMPLEMENTATION_ONLY",
            "stem":"STEM-01","scope":"UNI_AUTORIDAD_PRECEDENCIA_LOCAL_SIN_ADM_NI_SCI","closure_authorized":True,"reuse_authorized":False,
            "certification_transfer":False,"publication_authorized":False,"checkout":B,"reviewed_checkout":A,
            "record_equivalence":{"verified":True,"baseline":A,"head":B,
                                  "authority":"STEM01_RECORD_EQUIVALENCE_ONLY_NO_PASS_NO_REUSE"},
            "reviewed_blobs":pins,"reviewed_tests":["test_stem_policy_sentinel.Test."+str(i) for i in range(5)],
            "reviewed_provenance":{"run_id":1,"attempt":1,"job_id":2,"artifact_id":3,"tests_run":5,"digest":"sha256:"+D},
            "coordinator":{"head":A,"integrated":True,"files":files}}
        heads={"AP":A,"UNI":B}
        proof=native_record(c,A,heads)
        self.assertIsNotNone(proof)
        result=classify(c,native=proof)
        self.assertTrue(result["current_scope_verified"])
        self.assertFalse(result["reuse_authorized"])
        self.assertFalse(result["product_pass"])
        self.assertFalse(result["dispatch_authorized"])
        from copy import deepcopy
        for field,value in (("reviewed_provenance",[]),("reviewed_tests",[{}]*5),
                            ("record_equivalence",None),("reviewed_blobs",{}),
                            ("reuse_authorized",True),("coordinator",{"head":A,"integrated":False})):
            bad=deepcopy(c);bad["evidence"][field]=value
            self.assertIsNone(native_record(bad,A,heads),field)
        self.assertIsNone(native_record(c,A,{"AP":A,"UNI":C}))
        bad=deepcopy(c);bad["observed_blobs"]["UNI:sistema-maestro/GATES.md"]=C
        self.assertIsNone(native_record(bad,A,heads))
        common=common_scope_review(c,proof,heads,{"UNI":pins,"AP":{}},"AP",{})
        self.assertEqual(common["checks"]["authentic_receipt"]["status"],"VERIFIED")
        self.assertEqual(common["checks"]["integration"]["status"],"VERIFIED")
        self.assertFalse(common["uniform_contract_verified"])
        wrong=common_scope_review(c,proof,{"AP":A,"UNI":C},{"UNI":pins,"AP":{}},"AP",{})
        self.assertEqual(wrong["checks"]["integration"]["status"],"REVIEW_REQUIRED")
        wrong=common_scope_review(c,proof,heads,{"UNI":{},"AP":pins},"AP",{})
        self.assertEqual(wrong["checks"]["integration"]["status"],"REVIEW_REQUIRED")

    def test_uni_authority_exact_checkout_receipt_without_equivalence(self):
        import implementation_audit as audit
        spec=audit.UNI_BASE_REVIEW["cells"]["STEM-01"]
        head=spec["current_scope"]["checkout"]
        self.assertEqual(head,"3cfbe3ff85795bfda1677f3506905eeaa901b604")
        tree={**spec["blobs"],**audit.UNI_V6_LOCAL,**audit.UNI_V6_TRANSITIVE_BLOBS}
        contract={"status":"INTEROPERABILITY_VERIFIED",
                  "reviewed_entry_blob":audit.UNI_V6_ENTRY,
                  "local_authority_blobs":dict(audit.UNI_V6_LOCAL),
                  "transitive_dependencies":{"complete":True,"closure":list(audit.UNI_V6_TRANSITIVE_BLOBS)},
                  "uni_v2_2_links":{p:{"revision":r,"blob":b}
                      for p,(r,b) in audit.UNI_V6_URL_PINS.items()},
                  "dependency_boundary":{"consumer_head":head,
                      "authority_dependency_review":{"requires_review":False}}}
        c=cell(AP,"STEM-01","Registro maestro",head)
        c["branch"]="curriculum/mm110"
        files={p:{"checkout_blob":B,"coordinator_blob":B} for p in (
            "sistema-maestro/stem/implementation_audit.py",
            "sistema-maestro/tests/test_stem_implementation_audit.py")}
        scoped=audit.apply_uni_base_closure(
            c,1,{"UNI":tree},contract,{"integrated":True,"head":A,"files":files})
        self.assertEqual(scoped["checkout"],head)
        self.assertEqual(scoped["reviewed_checkout"],head)
        self.assertIsNone(scoped["record_equivalence"])
        self.assertEqual(scoped["reviewed_provenance"],{
            "run_id":53077001035,"attempt":1,"job_id":164357614201,
            "artifact_id":18376618450,
            "digest":"sha256:d36fa92cadfe989be8583ccbc14bc5382327cf5e8f08809dcfc376a231265b3c",
            "tests_run":1516})
        self.assertEqual(c["state"],"IMPLEMENTADO")
        heads={"AP":A,"UNI":head}
        proof=native_record(c,A,heads)
        self.assertIsNotNone(proof)
        result=classify(c,native=proof)
        self.assertTrue(result["current_scope_verified"])
        self.assertFalse(result["reuse_authorized"])
        bad=copy.deepcopy(c);bad["evidence"]["checkout"]="aa1b00487251dde3c430080271fa2f355b252e0f"
        self.assertIsNone(native_record(bad,A,heads))
        bad=copy.deepcopy(c);bad["evidence"]["reviewed_checkout"]="aa1b00487251dde3c430080271fa2f355b252e0f"
        self.assertIsNone(native_record(bad,A,heads))
        self.assertIsNone(native_record(c,A,{"AP":A,"UNI":"aa1b00487251dde3c430080271fa2f355b252e0f"}))

    def test_no_automatic_first_closure(self):
        c = cell()
        r = classify(c)
        self.assertEqual(r["status"], "PARCIAL")
        self.assertFalse(r["current_scope_verified"])
        c["state"] = IMPLEMENTED
        c["closure_authorized"] = True
        self.assertEqual(classify(c)["status"], PENDING)

    def test_first_native_then_successor_same_transition_all_five(self):
        for repo in (PLAY, SIM, AP, "c2melendez/precision-lab-plus", "c2melendez/precision-lab-lite"):
            with self.subTest(repo=repo):
                c = cell(repo)
                first = classify(c, native=record(c, B))
                self.assertEqual(first["status"], IMPLEMENTED)
                self.assertTrue(first["current_scope_verified"])
                c["head"] = C
                r = classify(c, first["initial"], first["last_accepted"], record(c, C))
                self.assertEqual(r["status"], CURRENT)
                self.assertEqual(r["initial"]["head"], B)
                self.assertEqual(r["last_accepted"]["head"], C)
                self.assertFalse(r["reuse_authorized"])
                self.assertFalse(r["product_pass"])
                self.assertFalse(r["dispatch_authorized"])

    def test_unrelated_change_preserves_only_complete_authenticated_graph(self):
        c = cell()
        old = record(c)
        r = classify(c, old, before_graph=graph(), after_graph=graph(extra=True),
                     historical_evidence_live=True)
        self.assertEqual(r["status"], CURRENT)
        self.assertEqual(r["impact"]["changed"], [])
        for live, after in ((False, graph()), (True, graph(complete=False)), (True, graph(dep=B))):
            r = classify(c, old, before_graph=graph(), after_graph=after, historical_evidence_live=live)
            self.assertEqual(r["status"], PENDING)
            self.assertTrue(r["historical_implementation"])
            self.assertFalse(r["current_scope_verified"])
        self.assertEqual(impact(graph(), graph(dep=B)), {"status": "CHANGED", "changed": ["tool"]})

    def test_unknown_dependency_and_cycle_fail_closed(self):
        bad = VerifiedGraph(("root",), {"root": (A, ("missing",))}, True)
        cyclic = VerifiedGraph(("root",), {"root": (A, ("root",))}, True)
        self.assertEqual(impact(graph(), bad)["status"], "UNKNOWN")
        self.assertEqual(impact(graph(), cyclic)["status"], "UNKNOWN")
        self.assertEqual(impact(graph(), VerifiedGraph(("other",), {"other": (A, ())}, True))["status"], "UNKNOWN")

    def test_regression_requires_exact_native_witness_and_preserves_history(self):
        c = cell()
        old = record(c)
        bad = VerifiedRegression(PLAY, "STEM-04", "M0", B, E, "stage lost", E)
        self.assertEqual(classify(c, old, regression=bad)["status"], PENDING)
        witness = VerifiedRegression(PLAY, "STEM-04", "M0", B, D, "stage lost", E)
        r = classify(c, old, regression=witness)
        self.assertEqual(r["status"], REGRESSION)
        self.assertEqual(r["initial"], old)
        self.assertFalse(r["current_scope_verified"])
        r2 = classify(c, old, previous_regression=r["last_regression"])
        self.assertEqual(r2["status"], REGRESSION)
        c["head"] = C
        repaired = classify(c, old, native=record(c, C), previous_regression=r["last_regression"])
        self.assertEqual(repaired["status"], CURRENT)
        self.assertEqual(repaired["last_regression"], r["last_regression"])
        self.assertIsNone(repaired["regression"])
        # A later unavailable observation is uncertainty, not recurrence.
        c["head"] = "f"*40
        unknown = classify(c, repaired["initial"], repaired["last_accepted"],
                           previous_regression=repaired["regression"],
                           last_regression=repaired["last_regression"])
        self.assertEqual(unknown["status"], PENDING)
        self.assertEqual(unknown["last_regression"], r["last_regression"])
        self.assertIsNone(unknown["regression"])

    def test_red_ci_or_unknown_not_regression_and_no_head_no_validity(self):
        c = cell()
        old = record(c)
        c["state"] = "BLOQUEADO"
        c["evidence"] = {"status": "UNKNOWN", "reason": "failed CI"}
        self.assertEqual(classify(c, old)["status"], PENDING)
        c["head"] = None
        r = classify(c, old, before_graph=graph(), after_graph=graph(), historical_evidence_live=True)
        self.assertEqual(r["status"], PENDING)

    def test_uniform_contract_rejects_missing_positive_negative_and_fake_na(self):
        checks = {k: {"status": "VERIFIED", "evidence_sha256": D} for k in REQUIREMENTS}
        self.assertTrue(complete_contract(checks))
        checks["publication"] = {"status": "NOT_APPLICABLE", "reason": "not required by scope",
                                 "evidence_sha256": D}
        self.assertTrue(complete_contract(checks))
        for name in ("native_execution", "positive_negative", "transitive_impact", "integration"):
            bad = copy.deepcopy(checks)
            bad[name] = {"status": "NOT_APPLICABLE", "reason": "skipped", "evidence_sha256": D}
            self.assertFalse(complete_contract(bad))
        bad = dict(checks)
        del bad["authentic_receipt"]
        self.assertFalse(complete_contract(bad))
        self.assertFalse(complete_contract({k: True for k in REQUIREMENTS}))

    def test_native_runner_adapter_requires_real_exact_identity(self):
        c = cell()
        c.update(state=IMPLEMENTED, closure_authorized=True,
            evidence={"status": "PRIMARY_EXECUTION_VERIFIED", "authority": "STEM_04_SCOPE_ONLY_NO_PRODUCT_PASS",
                      "head": B, "obligations": 31, "reuse_authorized": False,
                      "after": {"checkout": B, "run_id": 10, "job_id": 11, "artifact_id": 12,
                                "digest": "sha256:" + D}})
        self.assertIsNotNone(native_record(c, A, {}))
        for name, value in (("checkout", C), ("run_id", True), ("digest", "fake"), ("artifact_id", 0)):
            bad = copy.deepcopy(c)
            bad["evidence"]["after"][name] = value
            self.assertIsNone(native_record(bad, A, {}))
        c["closure_authorized"] = False
        self.assertIsNone(native_record(c, A, {}))

    def test_live_common_contract_is_checked_and_fail_closed_even_for_legacy_runner(self):
        c = cell()
        c.update(state=IMPLEMENTED, closure_authorized=True, observed_blobs={"runner": A},
            evidence={"status": "PRIMARY_EXECUTION_VERIFIED",
                      "authority": "STEM_04_SCOPE_ONLY_NO_PRODUCT_PASS",
                      "scope": "M0_INTERNAL_VITEST_AND_MUTATION", "head": B,
                      "obligations": 31, "reuse_authorized": False,
                      "after": {"checkout": B, "run_id": 10, "job_id": 11, "artifact_id": 12,
                                "digest": "sha256:" + D}})
        proof = native_record(c, A, {"PLAY": B})
        self.assertIsNotNone(proof)
        r = common_scope_review(c, proof, {"PLAY": B}, {"PLAY": {"runner": A}}, "PLAY", {})
        self.assertEqual(r["checks"]["integration"]["status"], "VERIFIED")
        self.assertEqual(r["checks"]["native_execution"]["status"], "VERIFIED")
        self.assertEqual(r["checks"]["publication"]["status"], "NOT_APPLICABLE")
        self.assertEqual(r["checks"]["transitive_impact"]["status"], "REVIEW_REQUIRED")
        self.assertIn("continuity", r["missing_requirements"])
        self.assertFalse(r["uniform_contract_verified"])
        self.assertTrue(c["closure_authorized"])  # legacy adjudication untouched
        bad = common_scope_review(c, proof, {"PLAY": B}, {"PLAY": {"runner": C}}, "PLAY", {})
        self.assertEqual(bad["checks"]["integration"]["status"], "REVIEW_REQUIRED")

    def test_sim_common_contract_requires_explicit_native_controls(self):
        c = cell()
        c.update(repository=SIM, state=IMPLEMENTED, closure_authorized=True, observed_blobs={"runner": A},
            evidence={"status": "PRIMARY_EXECUTION_VERIFIED",
                      "authority": "STEM_04_SCOPE_ONLY_NO_PRODUCT_PASS",
                      "scope": "SIM_M0_INTERNAL_SYNTAX_ONLY", "head": B,
                      "obligations": 7, "reuse_authorized": False,
                      "after": {"checkout": B, "run_id": 10, "job_id": 11, "artifact_id": 12,
                                "digest": "sha256:" + D}})
        heads, trees = {"SIM": B}, {"SIM": {"runner": A}}
        proof = native_record(c, A, heads)
        self.assertIsNotNone(proof)
        r = common_scope_review(c, proof, heads, trees, "SIM", {})
        self.assertEqual(r["checks"]["positive_negative"]["status"], "REVIEW_REQUIRED")
        c["evidence"]["after_primary"] = {"native_controls": {
            "status": "NATIVE_CONTROLS_VERIFIED", "job_log_sha256": D}}
        proof = native_record(c, A, heads)
        r = common_scope_review(c, proof, heads, trees, "SIM", {})
        self.assertEqual(r["checks"]["positive_negative"]["status"], "VERIFIED")
        self.assertFalse(r["uniform_contract_verified"])

    def test_matrix_keeps_legacy_and_seed_history_without_promotion(self):
        repos = {"PLAY": PLAY, "SIM": SIM, "AP": AP, "LITE": "c2melendez/precision-lab-lite",
                 "PLUS": "c2melendez/precision-lab-plus"}
        rows = [cell(repo, f"STEM-{i:02d}") for repo in repos.values() for i in range(1, 9)]
        for c in rows:
            if (c["repository"], c["stem"]) in SEEDS:
                c["scope"] = SEEDS[(c["repository"], c["stem"])][0]
        report = {"cells": rows, "heads": {"AP": A}, "counts": {"PARCIAL": 40},
                  "priority_selection": {}}
        annotate(report, {}, repos)
        self.assertEqual(report["counts"], {"PARCIAL": 40})
        self.assertEqual(report["vigence"]["historical_implementations"], 3)
        self.assertEqual(report["vigence"]["current_scope_verified"], 0)
        self.assertEqual(report["vigence"]["uniform_contract_verified"], 0)
        self.assertTrue(all(set(c["vigence"]["common_contract"]["checks"]) == set(REQUIREMENTS) for c in rows))
        self.assertEqual(report["vigence"]["counts"][PENDING], 3)
        self.assertEqual(sum(report["vigence"]["counts"].values()), 40)
        self.assertEqual(report["vigence"]["authority"], AUTHORITY)
        self.assertEqual(len(report["priority_selection"]["vigence_review"]), 3)
        self.assertTrue(all(not c["closure_authorized"] for c in rows))
        with self.assertRaises(ValueError):
            annotate({**report, "cells": rows[:-1]}, {}, repos)

    def test_current_adm_review_promotes_all_15_cells_and_keeps_35_extended_separate(self):
        repos = {"PLAY": PLAY, "SIM": SIM, "AP": AP, "LITE": "c2melendez/precision-lab-lite",
                 "PLUS": "c2melendez/precision-lab-plus"}
        heads = {"AP": A, "PLAY": B, "SIM": C}
        trees = {"PLAY": {"runner": D}, "SIM": {"runner": D}, "AP": {}, "LITE": {}, "PLUS": {}}

        def build():
            base, extended = [], []
            for member, repo in repos.items():
                head = heads.get(member, A)
                for i in range(1, 16):
                    c = cell(repo, f"STEM-{i:02d}", "scope", head)
                    if (repo, c["stem"]) in SEEDS:
                        c["scope"] = SEEDS[(repo, c["stem"])][0]
                    if member in ("PLAY", "SIM"):
                        c["observed_blobs"] = {"runner": D}
                    (extended if i > 8 else base).append(c)
            return base, extended, heads, trees

        def review(c):
            return {"receipt": {"checkout": c["head"], "run_id": 10, "job_id": 11,
                                "artifact_id": 12, "digest": "sha256:" + D},
                    "matrix_blob": D, "decision_sha256": D, "result": {"scope": c["stem"]},
                    "controls": ["positive", "negative"], "residual": "residual",
                    "next_action": "next"}

        base, extended, _, _ = build()
        selected = {(PLAY, "STEM-01"), (PLAY, "STEM-04"), (SIM, "STEM-01"),
                    (SIM, "STEM-04"), (PLAY, "STEM-09"), (SIM, "STEM-15")}
        for c in base + extended:
            if (c["repository"], c["stem"]) in selected:
                c["adm_review"] = review(c)
        report = {"cells": base, "extended_cells": extended, "heads": heads,
                  "counts": {"PARCIAL": 40}, "priority_selection": {}}
        annotate(report, trees, repos, reviewed_adm=True)
        self.assertEqual(len({(c["repository"], c["stem"]) for c in base + extended}), 75)
        self.assertEqual(sum(report["vigence"]["counts"].values()), 40)
        self.assertEqual(report["vigence"]["historical_implementations"], 4)
        self.assertEqual(report["vigence"]["current_scope_verified"], 4)
        ext = report["vigence"]["extended"]
        self.assertEqual((ext["total"], ext["separate_series"], ext["current_scope_verified"]), (35, True, 2))
        self.assertEqual(ext["adm"], {"total": 14, "verified": 2})
        self.assertEqual(ext["counts"], {IMPLEMENTED: 2, "PARCIAL": 33})
        by = {(c["repository"], c["stem"]): c for c in base + extended}
        for key, status in (((PLAY, "STEM-01"), CURRENT), ((PLAY, "STEM-04"), CURRENT),
                            ((SIM, "STEM-01"), CURRENT), ((SIM, "STEM-04"), IMPLEMENTED),
                            ((PLAY, "STEM-09"), IMPLEMENTED), ((SIM, "STEM-15"), IMPLEMENTED)):
            v = by[key]["vigence"]
            self.assertEqual(v["status"], status)
            self.assertTrue(v["current_scope_verified"])
            self.assertFalse(v["product_pass"])
            self.assertFalse(v["legacy_state_changed"] if "legacy_state_changed" in v else False)
        self.assertEqual(by[(PLAY, "STEM-01")]["vigence"]["common_contract"]["status"], "VERIFIED")
        self.assertEqual(by[(PLAY, "STEM-10")]["vigence"]["historical_implementation"], False)
        self.assertIsNone(by[(PLAY, "STEM-10")]["vigence"]["initial"])
        for key in ((PLAY, "STEM-02"), (PLAY, "STEM-10"), (SIM, "STEM-14"),
                    ("c2melendez/precision-lab-lite", "STEM-09"), (AP, "STEM-09")):
            self.assertFalse(by[key]["vigence"]["current_scope_verified"])
            self.assertFalse(by[key]["vigence"]["product_pass"])
        self.assertTrue(all(not c["vigence"]["product_pass"] for c in base + extended))
        self.assertTrue(all(by[key]["closure_authorized"] is False for key in selected))

        # Archived adm_review fields alone have no authority.
        base, extended, heads, trees = build()
        for c in base + extended:
            if (c["repository"], c["stem"]) in selected:
                c["adm_review"] = review(c)
        plain = {"cells": base, "extended_cells": extended, "heads": heads,
                 "counts": {"PARCIAL": 40}, "priority_selection": {}}
        annotate(plain, trees, repos, reviewed_adm=False)
        self.assertEqual(plain["vigence"]["current_scope_verified"], 0)
        self.assertEqual(plain["vigence"]["extended"]["current_scope_verified"], 0)

        # A receipt bound to another checkout cannot promote an extended cell.
        base, extended, heads, trees = build()
        for c in base + extended:
            if (c["repository"], c["stem"]) in selected:
                c["adm_review"] = review(c)
        target = next(c for c in extended if c["repository"] == PLAY and c["stem"] == "STEM-09")
        target["adm_review"]["receipt"]["checkout"] = A
        wrong = {"cells": base, "extended_cells": extended, "heads": heads,
                 "counts": {"PARCIAL": 40}, "priority_selection": {}}
        annotate(wrong, trees, repos, reviewed_adm=True)
        by_wrong = {(c["repository"], c["stem"]): c for c in base + extended}
        self.assertFalse(by_wrong[(PLAY, "STEM-09")]["vigence"]["current_scope_verified"])
        self.assertEqual(wrong["vigence"]["extended"]["current_scope_verified"], 1)

        # 35 additional cells are mandatory once the extended matrix is present.
        base, extended, heads, trees = build()
        for rows in (extended[:-1], extended[:-1] + [extended[0]]):
            with self.assertRaisesRegex(ValueError, "extended vigence matrix"):
                annotate({"cells": base, "extended_cells": rows, "heads": heads,
                          "counts": {"PARCIAL": 40}, "priority_selection": {}}, trees, repos)

    def test_seed_records_immutable(self):
        a = seed_records()
        a[(PLAY, "STEM-01")]["source"]["run_id"] = 0
        self.assertEqual(seed_records()[(PLAY, "STEM-01")]["source"]["run_id"], 49342449249)


class AdmTrackedGraphTests(unittest.TestCase):
    def fixture(self):
        from closure_vigence import COMMON_AUTHORITY, CUT_AUTHORITY, AUTHORITY_LOCAL, CONTINUITY_LOCAL, RUNNER_GROUPS, ROOT
        ap={p:A for p in COMMON_AUTHORITY+CUT_AUTHORITY+(ROOT+"STEM-04.md",ROOT+"v2.2/PROMPT_UNI.md",ROOT+"adm_evidence.py")}
        return {"AP":ap,"PLAY":{p:A for p in AUTHORITY_LOCAL["PLAY"]+CONTINUITY_LOCAL["PLAY"]+tuple(p for paths in RUNNER_GROUPS["PLAY"].values() for p in paths)},
                "SIM":{p:A for p in AUTHORITY_LOCAL["SIM"]+CONTINUITY_LOCAL["SIM"]+tuple(p for paths in RUNNER_GROUPS["SIM"].values() for p in paths)}}

    def test_real_path_graph_routes_contract_runner_and_unclassified_changes(self):
        from closure_vigence import tracked_delta, ROOT
        trees=self.fixture()
        c=cell(PLAY,"STEM-01","Directiva y PHUMA Pair")
        sim=cell(SIM,"STEM-04","Consolidación runner")
        def delta(c,member,new):
            return tracked_delta(c,member,trees,new,record(c),"fixture")
        unrelated=copy.deepcopy(trees)
        unrelated["AP"]["README.md"]=B
        r=delta(c,"PLAY",unrelated)
        self.assertEqual(r["status"],"NO_TRACKED_CHANGE_OBSERVED")
        self.assertFalse(r["complete_acceptance_boundary"])
        self.assertFalse(r["reuse_authorized"])
        changed=copy.deepcopy(trees)
        changed["AP"][ROOT+"PROMPT_MAESTRO_STEM.md"]=B
        self.assertEqual(delta(c,"PLAY",changed)["affected_groups"],["coordinate_authority"])
        self.assertEqual(delta(sim,"SIM",changed)["affected_groups"],[])
        changed=copy.deepcopy(trees)
        changed["SIM"]["scripts/qa-module.mjs"]=B
        self.assertEqual(delta(sim,"SIM",changed)["affected_groups"],["runner"])
        self.assertEqual(delta(c,"PLAY",changed)["affected_groups"],[])
        changed["SIM"]["package.json"]=C
        self.assertEqual(delta(sim,"SIM",changed)["affected_groups"],["runner","toolchain"])
        other=copy.deepcopy(trees)
        other["SIM"]["src/extra.js"]=C
        self.assertEqual(delta(sim,"SIM",other)["status"],"UNCLASSIFIED_TRACKED_CHANGE_REVIEW")
        self.assertEqual(delta(sim,"SIM",other)["affected_groups"],["unclassified_tracked_inputs"])
        removed=copy.deepcopy(trees)
        del removed["SIM"]["scripts/check-syntax.mjs"]
        r=delta(sim,"SIM",removed)
        self.assertIn("SIM:scripts/check-syntax.mjs",r["observed"]["absent_in_blob_tree"])
        self.assertEqual(r["affected_groups"],["runner"])
        self.assertFalse(r["regression_proven"])

    def test_baseline_tree_identity_and_unknown_fail_closed(self):
        from closure_vigence import observed_tracked_delta, read_graph_tree
        trees=self.fixture()
        c=cell(PLAY,"STEM-01","Directiva y PHUMA Pair",B)
        old=record(c,A,A)
        heads={"PLAY":B,"AP":A}
        cache={}
        def get(repo,path):
            if path=="git/commits/"+A:return {"sha":A,"tree":{"sha":C}}
            if path=="git/trees/"+C+"?recursive=1":
                return {"sha":C,"truncated":False,"tree":[{"path":p,"sha":b,"type":"blob"} for p,b in trees["PLAY"].items()]}
            raise AssertionError(path)
        r=observed_tracked_delta(c,"PLAY",trees,heads,old,None,get,cache)
        self.assertEqual(r["status"],"NO_TRACKED_CHANGE_OBSERVED")
        self.assertEqual(r["baseline_record"]["head"],A)
        self.assertEqual(r["observed_heads"]["PLAY"],B)
        self.assertIn((PLAY,A),cache)
        for fake in (
            lambda repo,path: {"sha":B,"tree":{"sha":C}},
            lambda repo,path: {"sha":A,"tree":{"sha":C}} if path.startswith("git/commits/") else {"sha":C,"truncated":True,"tree":[]},
            lambda repo,path: {"sha":A,"tree":{"sha":C}} if path.startswith("git/commits/") else {"sha":C,"truncated":False,"tree":[{"path":"sub","sha":B,"type":"commit"}]},
        ):
            r=observed_tracked_delta(c,"PLAY",trees,heads,old,None,fake,{})
            self.assertEqual(r["status"],"UNKNOWN")
            self.assertFalse(r["reuse_authorized"])
        self.assertEqual(observed_tracked_delta(c,"PLAY",{},heads,old,None,None,{})["status"],"UNKNOWN")
        self.assertEqual(observed_tracked_delta(c,"PLAY",trees,heads,None,record(c,B,A),None,{})["status"],"FIRST_NATIVE_TRACKED_BASELINE")
        self.assertEqual(classify(c,old)["status"],PENDING)  # no tracked-graph promotion




class DurableReceiptTests(unittest.TestCase):
    def fixture(self,candidate=False):
        import io,json,zipfile,hashlib
        from closure_vigence import SCHEMA,AUDIT_MEMBER,AUDIT_REPOS
        heads={"AP":A,"PLAY":B,"SIM":C}
        rows=[cell(r,f"STEM-{i:02d}") for r in sorted(AUDIT_REPOS) for i in range(1,9)]
        selected=[]
        for c in rows:
            if c["repository"] not in (PLAY,SIM) or c["stem"] not in ("STEM-01","STEM-04"):continue
            c["head"]=heads["PLAY" if c["repository"]==PLAY else "SIM"]
            c["next_action"]="review"
            g={"status":"TRACKED_CHANGE","baseline":{"nodes":{}},"observed":{"nodes":{"x":A}},
               "affected_groups":["runner"],"unresolved_boundary":["runtime"],"complete_acceptance_boundary":False}
            v={"observed_head":c["head"],"status":"PARCIAL","initial":None,"last_accepted":None,
               "native_current":None,"tracked_dependency_graph":g}
            c["vigence"]=v
            selected.append({"repository":c["repository"],"stem":c["stem"],"scope":c["scope"],
                **{k:v[k] for k in ("observed_head","status","initial","last_accepted","native_current")},
                "cell_sha256":digest(c),"graph":{"status":g["status"],"baseline_sha256":digest(g["baseline"]),
                "observed_sha256":digest(g["observed"]),"affected_groups":["runner"],
                "unresolved_boundary":["runtime"],"complete_acceptance_boundary":False},
                "native_receipt":None,"next_action":c["next_action"]})
        report={"heads":heads,"observed_at":"2026-12-14T18:00:00Z","cells":rows,
                "vigence":{"schema":SCHEMA,"authority":AUTHORITY}}
        body=json.dumps(report,ensure_ascii=False).encode()
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,"w") as z:z.writestr(AUDIT_MEMBER,body)
        raw=stream.getvalue()
        head=B if candidate else A;checkout=C if candidate else A
        source={"repository":AP,"run_id":21,"job_id":22,"attempt":1,"event":"pull_request" if candidate else "push",
                "pr":297 if candidate else None,"head_sha":head,"checkout":checkout,"base_sha":A,
                "artifact_id":23,"digest":"sha256:"+hashlib.sha256(raw).hexdigest(),
                "report_sha256":hashlib.sha256(body).hexdigest()}
        event={"authority":("CANDIDATE" if candidate else "MAIN")+"_OBSERVATION_ONLY_NO_PASS_NO_REUSE_NO_DISPATCH",
               "source":source,"observed_at":report["observed_at"],"heads":heads,"cells":selected,
               "previous_event_sha256":None,"writer":{"branch":"fixture","expected_head":A,"expected_continuity_blob":B}}
        event["event_sha256"]=digest(event)
        from closure_vigence import AUDIT_STEPS,WORKFLOW
        run={"id":21,"workflow_id":WORKFLOW,"head_sha":head,"head_branch":"fixture" if candidate else "main",
             "event":source["event"],"status":"completed","conclusion":"success","run_attempt":1,
             "repository":{"id":7,"full_name":AP},"head_repository":{"id":7,"full_name":AP},
             "pull_requests":[{"number":297,"head":{"sha":"f"*40,"repo":{"id":7}},
                                "base":{"ref":"main","repo":{"id":7}}}] if candidate else []}
        job={"id":22,"name":"contracts","run_id":21,"run_attempt":1,"head_sha":head,"status":"completed",
             "conclusion":"success","steps":[{"name":n,"status":"completed","conclusion":"success"} for n in AUDIT_STEPS]}
        artifact={"id":23,"name":"stem-implementation-audit","digest":source["digest"],"expired":False,
                  "workflow_run":{"id":21,"head_sha":head,"repository_id":7,"head_repository_id":7}}
        log="\n".join(["git log -1 --format=%H",checkout,"SHA256 digest of uploaded artifact zip is "+source["digest"][7:],
                       "Finalizing artifact upload","Artifact stem-implementation-audit.zip successfully finalized. Artifact ID 23"])
        return event,report,raw,run,job,artifact,log

    def test_main_and_reviewed_candidate_receipts_exact_source_and_projection(self):
        from unittest.mock import patch
        from closure_vigence import authenticate_checkpoint_event
        for candidate in (False,True):
            with self.subTest(candidate=candidate):
                event,report,raw,run,job,artifact,log=self.fixture(candidate)
                def get(repo,path):
                    if path.startswith("git/commits/"):return {"sha":C,"tree":{"sha":B},"parents":[{"sha":A},{"sha":B}]}
                    if "/jobs?" in path:return {"total_count":1,"jobs":[job]}
                    if "/artifacts?" in path:return {"total_count":1,"artifacts":[artifact]}
                    return run
                def fetch(repo,path):return log.encode() if path.endswith("/logs") else raw
                with patch("closure_vigence.REVIEWED_CANDIDATE_SOURCE",copy.deepcopy(event["source"])),\
                     patch("closure_vigence.REVIEWED_CANDIDATE_TREE",B),\
                     patch("runner_evidence.verify_producer_tree") as verified:
                    recovered,p=authenticate_checkpoint_event(event,get,fetch,A)
                    self.assertEqual(recovered,report)
                    self.assertEqual(p["status"],"AUTHENTICATED_CANDIDATE_OBSERVATION" if candidate else "AUTHENTICATED_MAIN_OBSERVATION")
                    self.assertFalse(p["reuse_authorized"])
                    self.assertEqual(verified.call_count,0 if candidate else 1)
                    bad=copy.deepcopy(event);bad["cells"][0]["graph"]["observed_sha256"]="f"*64
                    with self.assertRaisesRegex(ValueError,"graph projection mismatch"):authenticate_checkpoint_event(bad,get,fetch,A)
                    for mutate in (
                        lambda:artifact.update(expired=True),
                        lambda:artifact["workflow_run"].update(head_repository_id=8),
                        lambda:job.update(run_attempt=True),
                        lambda:run.update(run_attempt=2),
                    ):
                        old=(copy.deepcopy(run),copy.deepcopy(job),copy.deepcopy(artifact))
                        mutate()
                        with self.assertRaises(ValueError):authenticate_checkpoint_event(event,get,fetch,A)
                        run,job,artifact=old
                    for badlog in (log.replace("Artifact ID 23","Artifact ID 234"),log.replace("Finalizing artifact upload","other upload"),
                                   log.replace("git log -1 --format=%H\n"+event["source"]["checkout"],"git log -1 --format=%H\n"+"f"*40)):
                        with self.assertRaises(ValueError):
                            authenticate_checkpoint_event(event,get,lambda repo,path:badlog.encode() if path.endswith("/logs") else raw,A)
                    with self.assertRaises(ValueError):authenticate_checkpoint_event(event,get,lambda repo,path:log.encode() if path.endswith("/logs") else raw+b"x",A)
                if candidate:
                    with self.assertRaisesRegex(ValueError,"unreviewed candidate"):authenticate_checkpoint_event(event,get,fetch,A)

    def test_durable_carrier_observation_cannot_adopt_candidate(self):
        import base64,json,hashlib
        from unittest.mock import patch
        from closure_vigence import recover_durable_checkpoint
        for candidate_source,candidate_carrier in ((True,False),(False,True),(True,True),(False,False)):
            event,report,*_=self.fixture(candidate_source)
            cp={"repository_full_name":AP,"active_branch":"main",
                "stem_vigence_checkpoint":{"schema":"STEM_CONTINUITY_1","events":[event]}}
            raw=json.dumps(cp,ensure_ascii=False).encode()
            blob=hashlib.sha1(("blob %d"%len(raw)).encode()+bytes(1)+raw).hexdigest()
            def get(repo,path):
                if path.startswith("contents/"):return {"encoding":"base64","content":base64.b64encode(raw).decode(),"sha":blob}
                if path=="git/ref/heads/main":return {"object":{"sha":A}}
                raise AssertionError(path)
            proof={"status":"AUTHENTICATED_CANDIDATE_OBSERVATION" if candidate_source else "AUTHENTICATED_MAIN_OBSERVATION",
                   "source":event["source"],"archive_live_verified":True}
            with patch("closure_vigence.read_graph_tree",return_value={"continuity.json":blob}),\
                 patch("closure_vigence.authenticate_checkpoint_event",return_value=(report,proof)):
                previous,r=recover_durable_checkpoint(get,None,A,carrier=B if candidate_carrier else A)
                adopt=not candidate_source and not candidate_carrier
                self.assertEqual(r["historical_main_adopted"],adopt,r)
                self.assertEqual(previous,report if adopt else None)
            with patch("closure_vigence.read_graph_tree",return_value={"continuity.json":"f"*40}):
                previous,r=recover_durable_checkpoint(get,None,A,carrier=A)
                self.assertIsNone(previous)
                self.assertEqual(r["status"],"CHECKPOINT_UNAVAILABLE_OR_UNVERIFIED")

    def test_detached_candidate_requires_closed_pr_lineage_and_exact_logged_ref(self):
        from closure_vigence import candidate_pr_binding
        event,_,_,run,*_=self.fixture(True)
        run["pull_requests"]=[]
        source=event["source"]
        pr={"number":297,"state":"closed","merged":True,
            "base":{"ref":"main","sha":A,"repo":{"id":7}},
            "head":{"ref":"fixture","sha":B,"repo":{"id":7}},
            "merge_commit_sha":C}
        ref="[command]/usr/bin/git checkout --progress --force refs/remotes/pull/297/merge"
        def get(repo,path):
            if path=="pulls/297":return pr
            if path.startswith("compare/"):return {"merge_base_commit":{"sha":path[8:].split("...")[0]}}
            raise AssertionError(path)
        self.assertEqual(candidate_pr_binding(source,run,get,[ref],C),"REVIEWED_CLOSED_PR_AND_LOG")
        for bad_lines in ([],[ref.replace("297","298")],[ref,ref]):
            with self.assertRaisesRegex(ValueError,"logged PR ref mismatch"):
                candidate_pr_binding(source,run,get,bad_lines,C)
        for k,v in (("state","open"),("merged",False),("number",298)):
            old=pr[k];pr[k]=v
            with self.assertRaisesRegex(ValueError,"detached checkpoint PR identity mismatch"):
                candidate_pr_binding(source,run,get,[ref],C)
            pr[k]=old
        def unrelated(repo,path):
            return pr if path=="pulls/297" else {"merge_base_commit":{"sha":"f"*40}}
        with self.assertRaisesRegex(ValueError,"not in reviewed PR lineage"):
            candidate_pr_binding(source,run,unrelated,[ref],C)
        run["pull_requests"]=[{"number":298}]
        with self.assertRaisesRegex(ValueError,"candidate PR identity mismatch"):
            candidate_pr_binding(source,run,get,[ref],C)

    def test_reviewed_main_source_is_exact_not_blanket_producer_compatibility(self):
        from unittest.mock import patch
        from closure_vigence import checkpoint_main_producer, REVIEWED_MAIN_SOURCE, REVIEWED_MAIN_TREE
        src=copy.deepcopy(REVIEWED_MAIN_SOURCE)
        def get(repo,path):
            self.assertEqual(path,"git/commits/"+src["checkout"])
            return {"sha":src["checkout"],"tree":{"sha":REVIEWED_MAIN_TREE}}
        with patch("runner_evidence.verify_producer_tree",side_effect=ValueError("different producer")) as verify:
            self.assertEqual(checkpoint_main_producer(src,get),"REVIEWED_MAIN_HISTORY_TREE")
            verify.assert_not_called()
            with self.assertRaisesRegex(ValueError,"history tree mismatch"):
                checkpoint_main_producer(src,lambda *args:{"sha":src["checkout"],"tree":{"sha":B}})
            changed=copy.deepcopy(src);changed["run_id"]+=1
            with self.assertRaisesRegex(ValueError,"different producer"):
                checkpoint_main_producer(changed,get)

class AdmNativeRuntimeImpactTests(unittest.TestCase):
    def fixture(self,repo=PLAY,head=B,coordinator=A):
        from closure_vigence import RUNTIME_RESIDUAL
        c=cell(repo,"STEM-04","M0",head)
        receipt={"checkout":head,"run_id":10,"job_id":11,"artifact_id":12,"digest":"sha256:"+D}
        observed={"runner_version":"2.338.2","image":"ubuntu-26.04","image_version":"1.0",
                  "image_provisioner_version":"2.0","node":"v24.22.3","npm":"11.19.1",
                  "bun":"1.4.5" if repo==PLAY else None,"python":None,
                  "resolved_actions":{"actions/checkout@v4":A,"actions/setup-node@v4":B}}
        context={"status":"SETUP_CONTEXT_OBSERVED","observed":observed,"observed_sha256":digest(observed),
                 "job_log_sha256":E,"missing":[],"unresolved_boundary":list(RUNTIME_RESIDUAL),
                 "complete_acceptance_boundary":False,"reuse_authorized":False}
        evidence={"status":"PRIMARY_EXECUTION_VERIFIED","authority":"STEM_04_SCOPE_ONLY_NO_PRODUCT_PASS",
                  "head":head,"obligations":31 if repo==PLAY else 7,"reuse_authorized":False,"after":receipt}
        if repo==PLAY:
            evidence["current_primary"]={"status":"VERIFIED_CURRENT_RECEIPT","provenance":copy.deepcopy(receipt),
                                          "authority":evidence["authority"],"reuse_authorized":False,"runtime_context":context}
        else:
            evidence["after_primary"]={"runtime_context":context}
        c.update(state=IMPLEMENTED,closure_authorized=True,evidence=evidence)
        n=native_record(c,coordinator,{})
        c["vigence"]={"native_current":n,"last_accepted":n}
        return c,n,context

    def test_setup_match_and_tool_or_action_drift_are_not_equivalence_or_regression(self):
        from closure_vigence import observed_runtime_delta
        for repo in (PLAY,SIM):
            with self.subTest(repo=repo):
                old,accepted,_=self.fixture(repo,A,A)
                new,n,ctx=self.fixture(repo,B,C)
                def delta():
                    return observed_runtime_delta(new,old,accepted,n,"AUTHENTICATED_DURABLE_MAIN_ARTIFACT")
                r=delta()
                self.assertEqual(r["status"],"OBSERVED_SETUP_MATCH")
                self.assertEqual(r["baseline"]["receipt"]["checkout"],A)
                self.assertEqual(r["observed"]["receipt"]["checkout"],B)
                for flag in ("complete_acceptance_boundary","reuse_authorized","dispatch_authorized","regression_proven"):
                    self.assertFalse(r[flag])
                ctx["observed"]["node"]="v25.0.0"
                ctx["observed"]["resolved_actions"]["actions/setup-node@v4"]=C
                ctx["observed_sha256"]=digest(ctx["observed"])
                n=native_record(new,C,{})
                r=delta()
                self.assertEqual(r["status"],"OBSERVED_SETUP_CHANGED")
                self.assertEqual(r["changed_setup_fields"],["node","action:actions/setup-node@v4"])
                self.assertEqual(r["action"],"PRESERVE_EXACT_NATIVE_REVALIDATION_NO_DUPLICATE")
                self.assertFalse(r["regression_proven"])

    def test_setup_does_not_trust_forged_detached_partial_or_unreviewed_receipts(self):
        from closure_vigence import observed_runtime_delta
        old,accepted,_=self.fixture()
        new,n,ctx=self.fixture(head=C)
        status="AUTHENTICATED_PREVIOUS_MAIN_ARTIFACT"
        def delta(n=n,previous=status):
            return observed_runtime_delta(new,old,accepted,n,previous)
        self.assertEqual(delta(previous="NO_COMPATIBLE_PREVIOUS_ARTIFACT")["status"],"BASELINE_NOT_AUTHENTICATED")
        # Changing the projection without changing its authenticated native record fails.
        ctx["observed"]["node"]="v99.0.0"
        self.assertEqual(delta()["status"],"CURRENT_RUNTIME_UNVERIFIED")
        # Even a fresh native record cannot authenticate forged setup digest.
        self.assertEqual(delta(native_record(new,A,{}))["status"],"CURRENT_RUNTIME_UNVERIFIED")
        ctx["observed_sha256"]=digest(ctx["observed"])
        ctx["missing"]=["bun"]
        self.assertEqual(delta(native_record(new,A,{}))["status"],"CURRENT_RUNTIME_UNVERIFIED")
        ctx["missing"]=[]
        new["evidence"]["current_primary"]["provenance"]["artifact_id"]=999
        self.assertEqual(delta(native_record(new,A,{}))["status"],"CURRENT_RUNTIME_UNVERIFIED")
        new["evidence"]["current_primary"]["provenance"]=copy.deepcopy(new["evidence"]["after"])
        old["vigence"]["native_current"]=None
        self.assertEqual(delta(native_record(new,A,{}))["status"],"BASELINE_RUNTIME_UNAVAILABLE")
        new["evidence"]={"status":"CURRENT_RUN_PENDING"}
        r=delta(None)
        self.assertEqual(r["status"],"CURRENT_NATIVE_PENDING")
        self.assertEqual(r["action"],"RECOVER_EXISTING_NATIVE_RECEIPT_OR_REVIEW")
        self.assertFalse(r["dispatch_authorized"])

    def test_coordinator_reader_change_routes_only_bounded_m0_review(self):
        from closure_vigence import tracked_delta, ROOT
        trees=AdmTrackedGraphTests().fixture()
        trees["AP"][ROOT+"runner_evidence.py"]=A
        changed=copy.deepcopy(trees)
        changed["AP"][ROOT+"runner_evidence.py"]=B
        for repo,member in ((PLAY,"PLAY"),(SIM,"SIM")):
            c=cell(repo,"STEM-04","M0")
            result=tracked_delta(c,member,trees,changed,record(c),"fixture")
            self.assertEqual(result["affected_groups"],["evidence_readers"])
            self.assertFalse(result["complete_acceptance_boundary"])
            self.assertFalse(result["reuse_authorized"])

class AdmNativeOracleFixtureImpactTests(unittest.TestCase):
    def fixture(self):
        from closure_vigence import M0_NATIVE_EDGES
        trees=AdmTrackedGraphTests().fixture()
        for member,groups in M0_NATIVE_EDGES.items():
            for edges in groups.values():
                for parent,children in edges.items():
                    trees[member][parent]=A
                    for path in children:
                        trees[member][path]=A
        return trees

    def delta(self,repo,member,before,after):
        from closure_vigence import tracked_delta
        c=cell(repo,"STEM-04","M0")
        return tracked_delta(c,member,before,after,record(c),"fixture")

    def test_real_bilateral_pilot_edges_propagate_bank_import_and_fixture_changes(self):
        old=self.fixture()
        for repo,member,root,bank,transitive in (
            (PLAY,"PLAY","src/test/stem-rational-pilot.test.ts","src/lib/math-m3.ts","src/lib/math-operations-r173-candidate.ts"),
            (SIM,"SIM","tests/stem-rational-pilot.test.js","data/questionBank.js","data/mathEngine.js")):
            with self.subTest(member=member):
                for changed_path in ("qa/stem/arithmetic-pilot.json",transitive,bank,root):
                    after=copy.deepcopy(old)
                    after[member][changed_path]=B
                    r=self.delta(repo,member,old,after)
                    self.assertEqual(r["affected_groups"],["native_arithmetic_pilot"])
                    self.assertIn(member+":"+changed_path,r["changed_nodes"])
                    self.assertFalse(r["complete_acceptance_boundary"])
                    self.assertFalse(r["reuse_authorized"])
                    self.assertFalse(r["dispatch_authorized"])
                prefix="consumer:"+member+":native_arithmetic_pilot:"
                nodes=r["observed"]["nodes"]
                self.assertIn(prefix+bank,nodes[prefix+root]["dependencies"])
                self.assertIn(prefix+transitive,nodes[prefix+bank]["dependencies"])
                self.assertIn(member+":"+transitive,nodes[prefix+transitive]["dependencies"])
                other_repo,other_member=(SIM,"SIM") if member=="PLAY" else (PLAY,"PLAY")
                self.assertEqual(self.delta(other_repo,other_member,old,after)["affected_groups"],[])

    def test_selection_scoring_and_setup_are_separate_review_groups(self):
        old=self.fixture()
        for repo,member,path,expected in (
            (PLAY,"PLAY","docs/evidencia/oraculos-seleccion-72-20261117.json",["native_selection_oracles"]),
            (PLAY,"PLAY","scripts/content-contracts.mjs",["native_selection_oracles"]),
            (PLAY,"PLAY","src/test/setup.ts",["native_test_setup"]),
            (PLAY,"PLAY","vitest.config.ts",["native_test_setup","toolchain"]),
            (SIM,"SIM","src/scoring/models.js",["native_scoring_oracle"])):
            after=copy.deepcopy(old);after[member][path]=C
            r=self.delta(repo,member,old,after)
            self.assertEqual(r["affected_groups"],expected)
            self.assertFalse(r["regression_proven"])

    def test_missing_reviewed_dependency_and_unknown_new_input_fail_closed(self):
        old=self.fixture()
        after=copy.deepcopy(old)
        del after["SIM"]["qa/stem/arithmetic-pilot.json"]
        r=self.delta(SIM,"SIM",old,after)
        self.assertEqual(r["affected_groups"],["native_arithmetic_pilot"])
        self.assertIn("SIM:qa/stem/arithmetic-pilot.json",r["observed"]["absent_in_blob_tree"])
        after=copy.deepcopy(old)
        after["SIM"]["data/new-dynamic-input.js"]=B
        r=self.delta(SIM,"SIM",old,after)
        self.assertEqual(r["affected_groups"],["unclassified_tracked_inputs"])
        self.assertIn("unreviewed_transitive_oracle_fixture_and_dynamic_inputs",r["unresolved_boundary"])
        self.assertFalse(r["complete_acceptance_boundary"])
        self.assertFalse(r["reuse_authorized"])
        self.assertFalse(r["regression_proven"])

    def test_latest_reviewed_runtime_main_checkpoint_survives_reader_change_only_by_exact_identity(self):
        from unittest.mock import patch
        from closure_vigence import (checkpoint_main_producer,REVIEWED_RUNTIME_MAIN_SOURCE,
                                     REVIEWED_RUNTIME_MAIN_TREE)
        src=copy.deepcopy(REVIEWED_RUNTIME_MAIN_SOURCE)
        def get(repo,path):
            self.assertEqual(repo,AP)
            self.assertEqual(path,"git/commits/"+src["checkout"])
            return {"sha":src["checkout"],"tree":{"sha":REVIEWED_RUNTIME_MAIN_TREE}}
        with patch("runner_evidence.verify_producer_tree",side_effect=ValueError("different producer")) as verify:
            self.assertEqual(checkpoint_main_producer(src,get),"REVIEWED_MAIN_HISTORY_TREE")
            verify.assert_not_called()
            with self.assertRaisesRegex(ValueError,"history tree mismatch"):
                checkpoint_main_producer(src,lambda *args:{"sha":src["checkout"],"tree":{"sha":C}})
            changed=copy.deepcopy(src);changed["report_sha256"]=E
            with self.assertRaisesRegex(ValueError,"different producer"):
                checkpoint_main_producer(changed,get)



class AdmReconciliationTests(unittest.TestCase):
    def expanded(self):
        event,report,*_=DurableReceiptTests().fixture()
        for c in report["cells"]:
            if c["repository"] not in (PLAY,SIM) or c["stem"] in ("STEM-01","STEM-04"):
                continue
            row=copy.deepcopy(next(r for r in event["cells"] if r["repository"]==c["repository"]))
            row["stem"]=c["stem"]
            event["cells"].append(row)
        return event

    def test_expansion_keeps_history_and_rejects_partial_duplicate_and_downgrade(self):
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
        from stem_continuity import validate_event
        e=self.expanded()
        e.pop("event_sha256")
        e["event_sha256"]=digest(e)
        validate_event(e,None)
        for rows in (e["cells"][:-1],e["cells"][:-1]+[e["cells"][0]]):
            bad=dict(e,cells=rows)
            bad.pop("event_sha256")
            bad["event_sha256"]=digest(bad)
            with self.assertRaises(ValueError):validate_event(bad,None)
        old=dict(e,cells=e["cells"][:4],previous_event_sha256=e["event_sha256"])
        old.pop("event_sha256")
        old["event_sha256"]=digest(old)
        with self.assertRaisesRegex(ValueError,"downgrade"):validate_event(old,e)

    def test_shared_capability_needs_both_authentic_receipts(self):
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
        from stem_continuity import validate_event
        e=self.expanded()
        def check():
            e.pop("event_sha256",None)
            e["event_sha256"]=digest(e)
            validate_event(e,None)
        pair=[r for r in e["cells"] if r["stem"]=="STEM-07"]
        for i,r in enumerate(pair):
            native=dict(repository=r["repository"],stem=r["stem"],scope=r["scope"],
                        head=r["observed_head"],coordinator_head=A,origin="NATIVE_SCOPE_REVIEW",evidence_sha256=D)
            r.update(status=IMPLEMENTED,initial=native,last_accepted=native,native_current=native,
                     native_receipt=dict(checkout=r["observed_head"],run_id=i+1,job_id=8,artifact_id=9,digest="sha256:"+E))
            if not i:
                with self.assertRaisesRegex(ValueError,"unilateral"):check()
        check()
        pair[1]["native_receipt"]=pair[0]["native_receipt"]
        with self.assertRaisesRegex(ValueError,"receipt"):check()

    def test_native_controls_and_recovery_reject_skips_and_restart(self):
        from implementation_audit import adm_controls,adm_check
        self.assertEqual(adm_controls("ok 1 - valid\nnot ok 2 - fail\nok 3 - omitted # SKIP\n✔ pass (2ms)"),{"valid","pass"})
        a=dict(repository=SIM,scope="bank",attempt=1,version=1,moments=[],writers={},history=[])
        q=dict(checkout=C,continuity_attempt=dict(a,history=[dict(event="OBSERVED",checkout=C,branch="main",attempt=1,restarted=False)]))
        self.assertEqual(adm_check("SIM",6,{"continuity_attempt":a},q)["attempt"],1)
        q["continuity_attempt"]["history"][0]["restarted"]=True
        with self.assertRaises(ValueError):adm_check("SIM",6,{"continuity_attempt":a},q)

    def test_criterion_preimage_rejects_well_formed_substitution(self):
        from implementation_audit import adm_check
        fields=dict(content_sha256=D,source_sha256=E,dependencies=E)
        r=dict(id="item",check_hash=D,content_hash=E,criterion_evidence={k:dict(fields,hash=digest(fields)) for k in "ABCDEFGH"})
        q={"criterion_evidence_index":[r]}
        self.assertEqual(adm_check("SIM",5,{},q)["indexed"],1)
        r["criterion_evidence"]["B"]["source_sha256"]=D
        with self.assertRaises(ValueError):adm_check("SIM",5,{},q)


class UniInventoryScopeTests(unittest.TestCase):
    def test_current_inventory_receipt_and_reject_changed_identity(self):
        from unittest.mock import patch
        import implementation_audit as audit
        head=audit.UNI_STEM07_CURRENT["checkout"]
        tree=dict(audit.STEM07_REVIEW["blobs"])
        c=cell(AP,"STEM-07","Recursos MM110",head)
        c["branch"]="curriculum/mm110"
        scoped=audit.apply_uni_stem07_closure(c,tree)
        self.assertEqual(scoped["checkout"],head)
        self.assertEqual(head,"3cfbe3ff85795bfda1677f3506905eeaa901b604")
        expected={"run_id":53077001035,"attempt":1,"job_id":164357614201,
                  "artifact_id":18376618450,
                  "digest":"sha256:d36fa92cadfe989be8583ccbc14bc5382327cf5e8f08809dcfc376a231265b3c",
                  "tests_run":1516,"module_tests":19}
        self.assertEqual(scoped["reviewed_provenance"],expected)
        self.assertEqual(audit.UNI_STEM07_CURRENT["contracts"],expected)
        self.assertEqual(len(scoped["reviewed_tests"]),19)
        self.assertEqual(c["state"],"IMPLEMENTADO")
        heads={"AP":A,"UNI":head}
        proof=native_record(c,A,heads)
        self.assertIsNotNone(proof)
        review=common_scope_review(c,proof,heads,{"UNI":tree},"AP",{})
        self.assertEqual("VERIFIED",review["checks"]["positive_negative"]["status"])
        self.assertFalse(review["uniform_contract_verified"])
        for field,value in (("checkout",C),("reviewed_tests",[]),("reuse_authorized",True),
                            ("reviewed_provenance",{})):
            bad=copy.deepcopy(c);bad["evidence"][field]=value
            self.assertIsNone(native_record(bad,A,heads),field)
        for field,value in (("run_id",1),("attempt",2),("job_id",1),("artifact_id",1),
                            ("digest","sha256:"+"0"*64),("tests_run",1345),("module_tests",18)):
            bad=copy.deepcopy(c)
            bad["evidence"]["reviewed_provenance"][field]=value
            self.assertIsNone(native_record(bad,A,heads),field)
        self.assertIsNone(native_record(c,A,{"AP":A,"UNI":C}))
        bad=copy.deepcopy(c);bad["observed_blobs"]={}
        self.assertIsNone(native_record(bad,A,heads))
        changed=dict(tree);changed[next(iter(changed))]=C
        self.assertFalse(audit.reviewed_uni_stem07_current(changed,head)["closure_authorized"])
        self.assertFalse(audit.reviewed_uni_stem07_current(tree,C)["closure_authorized"])
        self.assertFalse(audit.reviewed_uni_stem07_current(
            tree,"6a1d3861d4c29d97856fe640386e55a0f9d99f4f")["closure_authorized"])
        for field,value in expected.items():
            spec=copy.deepcopy(audit.UNI_STEM07_CURRENT)
            spec["contracts"][field]=value+1 if isinstance(value,int) else "sha256:"+"0"*64
            with self.subTest(receipt=field),patch.object(audit,"UNI_STEM07_CURRENT",spec):
                self.assertFalse(audit.reviewed_uni_stem07_current(tree,head)["closure_authorized"])
        spec=copy.deepcopy(audit.UNI_STEM07_CURRENT)
        spec["tests"][0]="test_stem_mm110_inventory.MM110ReuseInventoryTests.test_unknown"
        with patch.object(audit,"UNI_STEM07_CURRENT",spec):
            self.assertFalse(audit.reviewed_uni_stem07_current(tree,head)["closure_authorized"])

    def test_record_only_successor_restores_scope_without_reuse(self):
        from unittest.mock import patch
        import implementation_audit as audit
        baseline=audit.UNI_STEM07_CURRENT["checkout"]; head=B
        tree=dict(audit.STEM07_REVIEW["blobs"])
        contract={"stem07_record_equivalence":{"verified":True,"baseline":baseline,"head":head,
            "authority":"STEM01_RECORD_EQUIVALENCE_ONLY_NO_PASS_NO_REUSE"}}
        c=cell(AP,"STEM-07","Recursos MM110",head)
        c["branch"]="curriculum/mm110"
        scoped=audit.apply_uni_stem07_closure(c,tree,contract)
        self.assertTrue(scoped["closure_authorized"])
        self.assertFalse(scoped["reuse_authorized"])
        self.assertEqual(scoped["reviewed_checkout"],baseline)
        self.assertEqual(c["state"],"IMPLEMENTADO")
        heads={"AP":A,"UNI":head}
        self.assertIsNotNone(native_record(c,A,heads))
        result=classify(c,native=native_record(c,A,heads))
        self.assertEqual(result["status"],IMPLEMENTED)
        self.assertTrue(result["current_scope_verified"])
        self.assertFalse(result["reuse_authorized"])
        for field,value in (("verified",False),("baseline",C),("head",C),("authority","OTHER")):
            proof=copy.deepcopy(contract)
            proof["stem07_record_equivalence"][field]=value
            with self.subTest(field=field):
                self.assertFalse(audit.reviewed_uni_stem07_current(
                    tree,head,proof)["closure_authorized"])
        self.assertFalse(audit.reviewed_uni_stem07_current(tree,head)["closure_authorized"])
        bad=copy.deepcopy(c)
        bad["evidence"]["record_equivalence"]["baseline"]=C
        self.assertIsNone(native_record(bad,A,heads))
        bad=copy.deepcopy(c); bad["evidence"].pop("record_equivalence")
        self.assertIsNone(native_record(bad,A,heads))
        changed=dict(tree); changed[next(iter(changed))]=C
        self.assertFalse(audit.reviewed_uni_stem07_current(
            changed,head,contract)["closure_authorized"])

class UniContinuityScopeTests(unittest.TestCase):
    def fixture(self):
        import implementation_audit as audit
        head=audit.UNI_STEM06_CURRENT["checkout"]
        tree=dict(audit.UNI_STEM06_CURRENT["blobs"])
        c=cell(AP,"STEM-06","Reconciliación de ramas",head)
        c["branch"]="curriculum/mm110"
        scoped=audit.apply_uni_base_closure(c,6,{"UNI":tree})
        return audit, head, tree, c, scoped

    def test_current_continuity_receipt_and_uniform_contract(self):
        audit, head, tree, c, scoped = self.fixture()
        expected={"run_id":53077001035,"attempt":1,"job_id":164357614201,
                  "artifact_id":18376618450,
                  "digest":"sha256:d36fa92cadfe989be8583ccbc14bc5382327cf5e8f08809dcfc376a231265b3c",
                  "tests_run":1516,"module_tests":26}
        self.assertEqual(scoped["checkout"],head)
        self.assertEqual(scoped["reviewed_checkout"],head)
        self.assertEqual(scoped["reviewed_provenance"],expected)
        self.assertEqual(audit.UNI_STEM06_CURRENT["contracts"],expected)
        self.assertEqual(len(scoped["reviewed_tests"]),26)
        self.assertEqual(c["state"],"IMPLEMENTADO")
        self.assertTrue(c["closure_authorized"])
        heads={"AP":A,"UNI":head}
        proof=native_record(c,A,heads)
        self.assertIsNotNone(proof)
        review=common_scope_review(c,proof,heads,{"UNI":tree},"AP",{})
        for name in ("native_execution","authentic_receipt","positive_negative"):
            self.assertEqual(review["checks"][name]["status"],"VERIFIED",name)
        self.assertEqual(review["checks"]["integration"]["status"],"VERIFIED")
        self.assertEqual(review["checks"]["publication"]["status"],"NOT_APPLICABLE")
        for name in ("coverage_equivalence","transitive_impact","continuity"):
            self.assertEqual(review["checks"][name]["status"],"REVIEW_REQUIRED",name)
        self.assertFalse(review["uniform_contract_verified"])
        result=classify(c,native=proof)
        self.assertTrue(result["current_scope_verified"])
        self.assertEqual(result["status"],IMPLEMENTED)
        self.assertFalse(result["reuse_authorized"])
        self.assertFalse(result["product_pass"])
        self.assertFalse(result["dispatch_authorized"])
        self.assertFalse(review["reuse_authorized"])
        self.assertFalse(review["dispatch_authorized"])
        wrong=common_scope_review(c,proof,heads,{"UNI":{}},"AP",{})
        self.assertEqual(wrong["checks"]["integration"]["status"],"REVIEW_REQUIRED")
        wrong=common_scope_review(c,proof,{"AP":A,"UNI":C},{"UNI":tree},"AP",{})
        self.assertEqual(wrong["checks"]["integration"]["status"],"REVIEW_REQUIRED")
        empty=common_scope_review(c,None,heads,{"UNI":tree},"AP",{})
        self.assertFalse(empty["uniform_contract_verified"])
        self.assertTrue(all(v["status"]=="REVIEW_REQUIRED" for v in empty["checks"].values()))
        # The historical closure pins remain unreviewed at the newer consumer tree.
        self.assertFalse(audit.reviewed_uni_base_closure(6,{"UNI":tree})["closure_authorized"])
        self.assertEqual(audit.UNI_BASE_REVIEW["cells"]["STEM-06"]["module_tests"],22)

    def test_reject_forged_evidence_receipt_and_blob_identity(self):
        audit, head, tree, c, scoped = self.fixture()
        heads={"AP":A,"UNI":head}
        expected=dict(scoped["reviewed_provenance"])
        for field,value in (("stem","STEM-07"),("status","REVIEW_REQUIRED"),
                            ("authority","OBSERVATION_ONLY_NO_PASS_NO_REUSE"),
                            ("scope","OTRO"),("checkout",C),("reviewed_checkout",C),
                            ("closure_authorized",False),("reuse_authorized",True),
                            ("certification_transfer",True),("publication_authorized",True),
                            ("reviewed_tests",[]),("reviewed_blobs",{}),
                            ("reviewed_provenance",{})):
            bad=copy.deepcopy(c);bad["evidence"][field]=value
            self.assertIsNone(native_record(bad,A,heads),field)
        for field,value in expected.items():
            bad=copy.deepcopy(c)
            bad["evidence"]["reviewed_provenance"][field]=(
                value+1 if isinstance(value,int) else "sha256:"+"0"*64)
            self.assertIsNone(native_record(bad,A,heads),field)
        bad=copy.deepcopy(c)
        bad["evidence"]["reviewed_tests"]=["test_continuity."+str(i) for i in range(26)]
        self.assertIsNone(native_record(bad,A,heads))
        bad=copy.deepcopy(c)
        bad["evidence"]["reviewed_tests"]=copy.deepcopy(c["evidence"]["reviewed_tests"])
        bad["evidence"]["reviewed_tests"][0]+="x"
        self.assertIsNone(native_record(bad,A,heads))
        bad=copy.deepcopy(c)
        bad["evidence"]["reviewed_blobs"][next(iter(bad["evidence"]["reviewed_blobs"]))]=C
        self.assertIsNone(native_record(bad,A,heads))
        bad=copy.deepcopy(c);bad["observed_blobs"]={}
        self.assertIsNone(native_record(bad,A,heads))
        bad=copy.deepcopy(c);bad["observed_blobs"].pop(next(iter(bad["observed_blobs"])))
        self.assertIsNone(native_record(bad,A,heads))
        bad=copy.deepcopy(c);bad["scope"]="Otro"
        self.assertIsNone(native_record(bad,A,heads))
        bad=copy.deepcopy(c);bad["branch"]="main"
        self.assertIsNone(native_record(bad,A,heads))
        bad=copy.deepcopy(c);bad["missing_paths"]=["x"]
        self.assertIsNone(native_record(bad,A,heads))
        bad=copy.deepcopy(c);bad["closure_authorized"]=False
        self.assertIsNone(native_record(bad,A,heads))
        bad=copy.deepcopy(c);bad["state"]=PENDING
        self.assertIsNone(native_record(bad,A,heads))
        self.assertIsNone(native_record(c,A,{"AP":A,"UNI":C}))
        self.assertIsNone(native_record(c,A,{"AP":B,"UNI":head}))
        bad=copy.deepcopy(c);bad["head"]=C
        self.assertIsNone(native_record(bad,A,heads))
        self.assertFalse(audit.reviewed_uni_stem06_current({"UNI":tree},C)["closure_authorized"])
        changed=dict(tree);changed[next(iter(changed))]=C
        self.assertFalse(audit.reviewed_uni_stem06_current(changed,head)["closure_authorized"])

class UniStem07CapabilityClosureTests(unittest.TestCase):
    def fixture(self):
        head=B
        pins={"sistema-maestro/stem/mm110-reuse-inventory.json":"1"*40,
              "sistema-maestro/stem/mm110_inventory.py":"2"*40,
              "continuity.json":"3"*40}
        nodes=[]
        for i in range(30):
            path=f"sistema-maestro/pilot/capability_source_{i:02d}.py"
            blob=f"{i+10:040x}"
            pins[path]=blob
            nodes.append({"id":f"source:local-{i}","kind":"source",
                "repository":AP,"path":path,"commit":head,"blob":blob,"usage":"REUSE_LOCAL"})
        plus="32bf9554f27e2ec2b31275289351a4f8735ac990"
        lite="17aac53d01fd9e30888f825192488defa3fc1544"
        for i,(repo,commit) in enumerate((( "c2melendez/precision-lab-plus",plus),
                                           ("c2melendez/precision-lab-plus",plus),
                                           ("c2melendez/precision-lab-lite",lite),
                                           ("c2melendez/precision-lab-lite",lite))):
            nodes.append({"id":f"source:external-{i}","kind":"source","repository":repo,
                "path":f"reference/{i}.tsx","commit":commit,"blob":f"{i+50:040x}",
                "usage":"ADAPT_REFERENCE_ONLY"})
        for i in range(8):
            nodes.append({"id":f"capability:{i}","kind":"capability"})
        edges=[{"from":f"capability:{i%8}","to":f"source:{i%34}","relation":"uses"} for i in range(80)]
        graph={"complete":True,"status":"CANDIDATE_GRAPH_COMPLETE","nodes":nodes,"edges":edges,
               "node_count":len(nodes),"edge_count":len(edges),"sha256":"a"*64}
        plus_row={"allowed_commits":[plus],"license_status":"UNDECLARED_RESTRICTED"}
        lite_row={"allowed_commits":[lite],"license_status":"UNDECLARED_RESTRICTED"}
        reuse={"schema_version":2,"tested_checkout":head,"consumer_head_sha":head,
            "inventory_blob":pins["sistema-maestro/stem/mm110-reuse-inventory.json"],
            "validator_blob":pins["sistema-maestro/stem/mm110_inventory.py"],
            "capability_count":8,"pass":False,"product_acceptance":False,
            "reuse_authorized":False,"redistribution_authorized":False,"certification_transfer":False,
            "precision_lab_provenance":{"authority":"PROVENANCE_ONLY_NO_PASS_NO_REDISTRIBUTION",
                "certification_transfer":False,"repositories":{
                    "c2melendez/precision-lab-plus":plus_row,
                    "c2melendez/precision-lab-lite":lite_row}},
            "license_statuses":{"c2melendez/precision-lab-plus":"UNDECLARED_RESTRICTED",
                                "c2melendez/precision-lab-lite":"UNDECLARED_RESTRICTED"}}
        tests=["test_stem_mm110_inventory.MM110ReuseInventoryTests.test_"+str(i) for i in range(33)]
        contracts={"run_id":1,"attempt":1,"job_id":2,"artifact_id":3,"tests_run":1520,
                   "digest":"sha256:"+"b"*64}
        browser={"run_id":4,"attempt":1,"job_id":5,"artifact_id":6,"tests_run":324,
                 "digest":"sha256:"+"c"*64}
        evidence={"status":"IMPLEMENTATION_SCOPE_VERIFIED",
            "authority":"REVIEWED_STEM_07_IMPLEMENTATION_ONLY",
            "scope":"UNI_STATIC_REUSE_INVENTORY_LICENSE_INTERFACES_PRECISION_LAB_PROVENANCE",
            "checkout":head,"reviewed_checkout":head,"current_receipt_verified":True,
            "closure_authorized":True,"reuse_authorized":False,"certification_transfer":False,
            "redistribution_authorized":False,"publication_authorized":False,
            "reviewed_blobs":pins,"reviewed_tests":tests,"reviewed_provenance":{
                "contracts":contracts,"browser":browser,
                "receipt_import_verification":{"verified":True,"checkout":head}},
            "reuse_inventory":reuse,"capability_graph":graph,
            "capability_test_provenance":{"status":"CURRENT_CONSUMER_E1_MATCHED",
                "current_consumer_e1_matched":True,"checkout":head,"inventory_test_count":33},
            "coverage_equivalence":{"baseline":{"contracts_tests_run":1516,"browser_tests_run":324},
                "current":{"contracts_tests_run":1520,"browser_tests_run":324},"preserved":True},
            "external_reference_review":[{"repository":"precision"} for _ in range(4)],
            "continuity_reconciliation":{"status":"ALIGNED","repo_head_sha":head,"head":head}}
        c=cell(AP,"STEM-07","Recursos MM110",head)
        c.update(state=IMPLEMENTED,closure_authorized=True,branch="curriculum/mm110",
                 observed_blobs={"UNI:"+path:blob for path,blob in pins.items()},evidence=evidence)
        return c,pins,{"AP":A,"UNI":head}

    def test_exact_head_capability_receipt_satisfies_common_contract(self):
        c,pins,heads=self.fixture()
        proof=native_record(c,A,heads)
        self.assertIsNotNone(proof)
        result=common_scope_review(c,proof,heads,{"UNI":pins},"AP",{})
        self.assertTrue(result["uniform_contract_verified"])
        for name in ("authority","integration","native_execution","positive_negative",
                     "coverage_equivalence","authentic_receipt","publication",
                     "transitive_impact","review","continuity"):
            self.assertIn(result["checks"][name]["status"],("VERIFIED","NOT_APPLICABLE"),name)
        self.assertEqual("VERIFIED",result["checks"]["continuity"]["status"])
        self.assertFalse(result["product_pass"])
        self.assertFalse(result["reuse_authorized"])
        self.assertFalse(result["dispatch_authorized"])

    def test_stale_continuity_blocks_stem07_closure(self):
        c,pins,heads=self.fixture()
        c["evidence"]["continuity_reconciliation"]={"status":"STALE_REPO_HEAD_SHA","repo_head_sha":C,"head":B}
        self.assertIsNone(native_record(c,A,heads))

    def test_local_graph_blob_mismatch_blocks_stem07_closure(self):
        c,pins,heads=self.fixture()
        c["evidence"]["capability_graph"]["nodes"][0]["blob"]="f"*40
        self.assertIsNone(native_record(c,A,heads))

    def test_external_license_change_blocks_stem07_closure(self):
        c,pins,heads=self.fixture()
        c["evidence"]["capability_graph"]["nodes"][30]["usage"]="REUSE_LOCAL"
        self.assertIsNone(native_record(c,A,heads))
