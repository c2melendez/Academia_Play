"""Synthetic negative/positive tests only; no product or academic certification."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"stem"))
from pace import summarize

def window(day,before,after,repo="c2melendez/desafio-gramatical",**extra):
    return dict(line="ADM",scope="MAT-ARIT-01",repository=repo,criterion="PASS_SEMANTIC",
                cohort_sha256="a"*64,mapping_sha256="b"*64,denominator=10,
                before_sha=f"{day:040x}",after_sha=f"{day+1:040x}",source_kind="REVIEWED_LOCAL_LEDGER",
                evidence_ref="synthetic:fixture",
                start=f"2026-11-01T{day-1:02d}:00:00Z",end=f"2026-11-01T{day:02d}:00:00Z",
                accepted_before=before,accepted_after=after,**extra)

class PaceTest(unittest.TestCase):
    def test_measure_no_history(self):
        self.assertEqual(summarize({"windows":[]})["decision"],"MEASURE")
        r=summarize({"windows":[window(1,[],["a"])]})
        self.assertEqual(r["members"][0]["decision"],"MEASURE")
        self.assertEqual(r["pairs"][0]["decision"],"MEASURE_MISSING_MEMBER")
    def test_stall_and_slowdown(self):
        a=window(1,[],["a","b"])
        b=window(2,["a","b"],["a","b","c","d"])
        c=window(3,["a","b","c","d"],["a","b","c","d","e","f"])
        d=window(4,["a","b","c","d","e","f"],["a","b","c","d","e","f","g"])
        r=summarize({"windows":[a,b,c,d]})["members"][0]
        self.assertEqual(r["baseline"],2)
        self.assertIn("BELOW_BASELINE",r["signals"])
        r=summarize({"windows":[window(1,[],[]),window(2,[],[])]})["members"][0]
        self.assertEqual(r["signals"],["STALLED"])
    def test_positive_baseline_survives_intervening_zero_window(self):
        rows = [window(1, [], ["a", "b"]),
                window(2, ["a", "b"], ["a", "b", "c", "d"]),
                window(3, ["a", "b", "c", "d"], ["a", "b", "c", "d", "e", "f"]),
                window(4, ["a", "b", "c", "d", "e", "f"], ["a", "b", "c", "d", "e", "f"]),
                window(5, ["a", "b", "c", "d", "e", "f"], ["a", "b", "c", "d", "e", "f", "g"])]
        report = summarize({"windows": rows})["members"][0]
        self.assertEqual(report["baseline"], 2)
        self.assertEqual(report["signals"], ["BELOW_BASELINE"])
        self.assertEqual(report["decision"], "DIAGNOSE")
        # Excluding an observation creates a gap, so old positives cannot
        # establish a current baseline even when their cohort hash matches.
        report = summarize({"windows": rows[:3] + rows[4:]})["members"][0]
        self.assertIsNone(report["baseline"])
        self.assertEqual(report["decision"], "MEASURE")

    def test_revocation_and_no_double_count(self):
        r=summarize({"windows":[window(1,["a","b"],["b","c"])]})["members"][0]
        self.assertEqual((r["added"],r["revoked"],r["net"]),(1,1,0))
        self.assertIn("REVOCATION",r["signals"])
    def test_pair_lag_requires_shared_mapping_and_time(self):
        a=window(1,[],["a","b","c","d","e"])
        b=window(1,[],["x"],"c2melendez/academia-paa-phuma")
        r=summarize({"windows":[a,b]})["pairs"][0]
        self.assertEqual(r["decision"],"PRIORITIZE_LAGGING")
        self.assertEqual(r["lagging"],b["repository"])
        self.assertEqual(r["coverage_floor"],.1)
        b["mapping_sha256"]="c"*64
        self.assertEqual(summarize({"windows":[a,b]})["pairs"][0]["decision"],"REVIEW_MAPPING_OR_TIME")
    def test_invalid_projections(self):
        for patch in ({"accepted_after":["a","a"]},{"source_kind":"CI_SUCCESS"},{"denominator":0},
                      {"before_sha":"abc"},{"active_hours":2},{"accepted_after":[str(i) for i in range(11)]}):
            a=window(1,[],["a"]);a.update(patch)
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                summarize({"windows":[a]})
        a=window(1,[],["a"])
        with self.assertRaises(ValueError): summarize({"windows":[a,a]})
        with self.assertRaises(ValueError): summarize({"windows":[a,window(2,[],["b"])]})
    def test_changed_cohort_resets_baseline(self):
        a=window(1,[],["a"]);b=window(2,[],[])
        b["cohort_sha256"]="c"*64
        self.assertEqual(summarize({"windows":[a,b]})["members"][0]["decision"],"MEASURE")
    def test_unobserved_interval_resets_stall_and_accepts_independent_snapshot(self):
        a=window(1,[],[])
        b=window(3,[],[])
        r=summarize({"windows":[a,b]})["members"][0]
        self.assertEqual(r["decision"],"MEASURE")
        self.assertEqual(r["history_boundary"],"UNOBSERVED_INTERVAL")
        self.assertEqual(r["comparable_windows"],1)
        # IDs may legitimately change across a missing observation.
        b["accepted_before"]=["x"]
        b["accepted_after"]=["x"]
        r=summarize({"windows":[a,b]})["members"][0]
        self.assertEqual((r["accepted_count"],r["remaining_in_cohort"]),(1,9))
        self.assertEqual(r["net"],0)

    def test_gap_prevents_stale_baseline_but_retains_fresh_revocation(self):
        rows=[window(1,[],["a","b"]),window(2,["a","b"],["a","b","c","d"]),
              window(3,["a","b","c","d"],["a","b","c","d","e","f"])]
        rows.append(window(5,["a","b","c","d","e","f"],["a","b","c","d","e"]))
        r=summarize({"windows":rows})["members"][0]
        self.assertIsNone(r["baseline"])
        self.assertEqual(r["signals"],["REVOCATION"])
        self.assertEqual(r["decision"],"DIAGNOSE")

    def test_same_boundary_requires_same_checkout(self):
        a=window(1,[],["a"])
        b=window(2,["a"],["a","b"])
        b["before_sha"]="f"*40
        with self.assertRaisesRegex(ValueError,"contradictory boundary checkout"):
            summarize({"windows":[a,b]})

    def test_completed_cohort_not_stalled(self):
        a=window(1,[],["a"]);a["denominator"]=1
        b=window(2,["a"],["a"]);b["denominator"]=1
        self.assertEqual(summarize({"windows":[a,b]})["members"][0]["decision"],"COMPLETE_COHORT")
    def test_fixed_cohort_rejects_inconsistent_denominator(self):
        a=window(1,[],["a"])
        b=window(3,[],["b"]); b["denominator"]=11
        with self.assertRaisesRegex(ValueError,"contradictory fixed cohort denominator"):
            summarize({"windows":[a,b]})

    def test_fixed_cohort_rejects_excess_distinct_ids_across_windows(self):
        a=window(1,[],["a","b"]); a["denominator"]=2
        b=window(3,[],["c","d"]); b["denominator"]=2
        with self.assertRaisesRegex(ValueError,"observed IDs exceed fixed cohort across windows"):
            summarize({"windows":[a,b]})
        b["cohort_sha256"]="c"*64
        self.assertEqual(summarize({"windows":[a,b]})["members"][0]["decision"],"COMPLETE_COHORT")

    def test_fixed_cohort_allows_revoked_and_restored_ids_across_gap(self):
        a=window(1,[],["a","b"]); a["denominator"]=2
        b=window(3,["a"],["a","b"]); b["denominator"]=2
        r=summarize({"windows":[a,b]})["members"][0]
        self.assertEqual(r["decision"],"COMPLETE_COHORT")
        self.assertEqual(r["history_boundary"],"UNOBSERVED_INTERVAL")

    def test_uni_scope_uses_academia_play_and_keeps_measure_separate(self):
        w=window(1,[],["comp-1"])
        w.update(line="UNI",repository="c2melendez/Academia_Play",scope="unah-mm110",
                 criterion="ACCEPTED_COMPETENCY",evidence_ref="synthetic:uni")
        report=summarize({"windows":[w]})
        self.assertEqual(report["decision"],"REVIEW_SIGNALS")
        member=report["members"][0]
        self.assertEqual((member["line"],member["repository"]),( "UNI","c2melendez/Academia_Play"))
        self.assertEqual(member["decision"],"MEASURE")
        self.assertEqual((member["added"],member["net"]),(1,1))
        self.assertEqual(member["history_boundary"],"START_OF_HISTORY")
        other=window(2,[],["comp-2"])
        other.update(line="UNI",repository="c2melendez/Academia_Play",scope="another-course",
                     criterion="ACCEPTED_COMPETENCY",evidence_ref="synthetic:uni-other")
        separate=summarize({"windows":[w,other]})
        self.assertEqual(len(separate["members"]),2)
        self.assertTrue(all(m["decision"]=="MEASURE" for m in separate["members"]))
        self.assertEqual(separate["authority"],"DIAGNOSTIC_ONLY_NO_PASS_NO_REUSE")

if __name__=="__main__":
    unittest.main()
