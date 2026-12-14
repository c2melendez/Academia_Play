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

