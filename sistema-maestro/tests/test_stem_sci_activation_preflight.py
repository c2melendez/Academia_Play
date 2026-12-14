"""Regression tests for the existing SCI preflight, not a new authority gate."""
import sys
from pathlib import Path
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "stem"))
import sci_activation_preflight as p


class OwnerCutAuthorityTests(unittest.TestCase):
    def test_git_blob_matches_git_object_identity(self):
        self.assertEqual(p.git_blob(""), "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")

    def test_exact_append_and_unchanged_predecessor(self):
        old = "old contract\n"
        cut = old + "reviewed owner cut\n"
        a, b = p.git_blob(old), p.git_blob(cut)
        self.assertEqual(p.review_exact_append(old, a, old, a, a, b), "EXACT_PREDECESSOR")
        self.assertEqual(p.review_exact_append(old, a, cut, b, a, b), "EXACT_OWNER_CUT_APPEND")

    def test_unknown_suffix_core_mutation_and_forged_bytes_rejected(self):
        old = "old contract\n"
        cut = old + "reviewed owner cut\n"
        a, b = p.git_blob(old), p.git_blob(cut)
        for changed, claimed, predecessor in (
            (cut + "unreviewed", p.git_blob(cut + "unreviewed"), a),
            ("altered contract\n" + cut, p.git_blob("altered contract\n" + cut), a),
            (cut + "forged", b, a),
            (cut, b, "0" * 40),
        ):
            with self.subTest(changed=changed, claimed=claimed, predecessor=predecessor):
                with self.assertRaises(ValueError):
                    p.review_exact_append(old, a, changed, claimed, predecessor, b)

    def test_coordinator_append_requires_verified_ancestry_and_does_not_activate(self):
        old = "ejecución y certificación v1.3\n"
        cut = old + "reviewed publication cut\n"
        old_blob, new_blob = p.git_blob(old), p.git_blob(cut)
        def read(get, repo, revision, path):
            return (old, old_blob) if revision == p.LEGACY_COORDINATOR_REF else (cut, new_blob)
        with patch.object(p, "SCI_MANDATE_BLOB", old_blob), patch.object(
                p, "COORDINATOR_CUT_BLOB", new_blob), patch.object(p, "read_text", side_effect=read):
            result = p.coordinator_authority_review(
                lambda repo, path: {"merge_base_commit": {"sha": p.LEGACY_COORDINATOR_REF}},
                p.REPOS["AP"], "f" * 40)
            self.assertFalse(result["migration_activated"])
            self.assertEqual(result["historical_blob"], old_blob)
            self.assertEqual(result["observed_blob"], new_blob)
            with self.assertRaises(ValueError):
                p.coordinator_authority_review(lambda repo, path: {"merge_base_commit": {"sha": "0" * 40}},
                                               p.REPOS["AP"], "f" * 40)

    def test_integrated_candidate_keeps_historical_and_live_heads_distinct(self):
        member = "LITE"
        repo, branch = p.REPOS[member], "qa/canonical"
        base, head, merged, live = ("a" * 40, "b" * 40, "c" * 40, "d" * 40)
        old, new, mandate = "old candidate\n", "old candidate\nowner cut\n", "mandate\n"
        a, b = p.git_blob(old), p.git_blob(new)
        pr = {"base": {"ref": branch}, "head": {"repo": {"full_name": repo}, "sha": head},
              "state": "closed", "merged": True, "merged_at": "t", "merge_commit_sha": merged}
        def get(r, path):
            if path == "git/commits/" + merged:
                return {"sha": merged, "parents": [{"sha": base}]}
            if path == f"compare/{merged}...{live}":
                return {"merge_base_commit": {"sha": merged}}
            if path == f"compare/{base}...{merged}":
                return {"base_commit": {"sha": base}, "files": []}
            raise AssertionError(path)
        def read(g, r, revision, path):
            content = mandate if path == p.SCI_MANDATE_PATH else new if revision == live else old
            return content, p.git_blob(content)
        with patch.dict(p.REVIEWED_CANDIDATE_ENTRIES, {member: a}), patch.dict(
                p.REVIEWED_CUT_ENTRIES, {member: b}), patch.object(p, "read_text", side_effect=read):
            result = p.migration_snapshot(get, repo, branch, live, pr)
            self.assertEqual(result["content_head"], merged)
            self.assertEqual(result["live_head"], live)
            self.assertEqual(result["live_entry_review"], "EXACT_OWNER_CUT_APPEND")
            with patch.dict(p.REVIEWED_CUT_ENTRIES, {member: "0" * 40}):
                with self.assertRaises(ValueError):
                    p.migration_snapshot(get, repo, branch, live, pr)
