import json
import os
import unittest
from unittest.mock import patch

with patch.dict(os.environ, {"GITHUB_REPOSITORY": "example/test"}):
    import stem_audit as audit


START = "2026-12-11T05:00:00Z"
AT = "2026-12-11T05:30:00Z"
END = "2026-12-11T06:00:00Z"
LATE = "2026-12-11T06:00:01Z"
SHA = "a" * 40
OTHER = "b" * 40


def run(**changes):
    return {
        "id": 1,
        "head_sha": SHA,
        "run_attempt": 1,
        "status": "completed",
        "conclusion": "success",
        "created_at": AT,
        "updated_at": END,
        **changes,
    }


class PaginationTests(unittest.TestCase):
    @staticmethod
    def response(body, next_path=None):
        headers = "HTTP/2.0 200 OK"
        if next_path is not None:
            headers += f'\nLink: <https://api.github.com/{next_path}>; rel="next"'
        return headers + "\n\n" + json.dumps(body)

    def test_plain_array_pages_are_all_read(self):
        next_path = "repositories/123/pulls?cursor=abc"
        pages = [self.response([{"id": 1}], next_path), self.response([{"id": 2}])]
        with patch.object(audit, "gh_output", side_effect=pages) as call:
            self.assertEqual(audit.collection("repos/example/test/pulls?state=closed"),
                             [{"id": 1}, {"id": 2}])
        self.assertEqual(call.call_args_list[0].args,
                         ("--include", "repos/example/test/pulls?state=closed&per_page=100"))
        self.assertEqual(call.call_args_list[1].args, ("--include", next_path))

    def test_object_pages_are_all_read(self):
        pages = [{"total_count": 2, "workflow_runs": [{"id": i}]} for i in (1, 2)]
        with patch.object(audit, "gh_output", side_effect=[
            self.response(pages[0], "repositories/123/actions/runs?page=2"),
            self.response(pages[1]),
        ]):
            self.assertEqual(audit.collection("runs", "workflow_runs", count_key="total_count"),
                             [{"id": 1}, {"id": 2}])

    def test_incomplete_or_duplicate_results_fail_closed(self):
        for data in ('{"total_count":2,"jobs":[{"id":1}]}',
                     '{"total_count":2,"jobs":[{"id":1},{"id":1}]}'):
            with self.subTest(data=data), patch.object(audit, "gh_output",
                                                      return_value=self.response(json.loads(data))):
                with self.assertRaisesRegex(ValueError, "Inventario incompleto o duplicado"):
                    audit.collection("jobs", "jobs", count_key="total_count")

    def test_empty_page_is_valid_and_missing_response_is_not(self):
        with patch.object(audit, "gh_output", return_value=self.response([])):
            self.assertEqual(audit.collection("comments"), [])
        with patch.object(audit, "gh_output", return_value=""):
            with self.assertRaisesRegex(ValueError, "Respuesta sin cabeceras"):
                audit.collection("comments")

    def test_descending_history_stops_only_after_window_boundary(self):
        pages = [
            self.response([{"id": 1, "date": START}], "activity?after=newer"),
            self.response([{"id": 2, "date": "2026-12-11T04:59:59Z"}], "activity?after=older"),
        ]
        with patch.object(audit, "gh_output", side_effect=pages) as call:
            rows = audit.collection("activity", older_than=lambda row: row["date"] < START)
        self.assertEqual([r["id"] for r in rows], [1, 2])
        self.assertEqual(call.call_count, 2)


class CommentTests(unittest.TestCase):
    def test_both_comment_channels_use_creation_window(self):
        def fixture(path):
            def comment(suffix, created, login="contributor"):
                return {"id": path + suffix, "created_at": created, "updated_at": AT,
                        "user": {"login": login}}
            return [comment("/before", "2026-12-11T04:59:59Z"),
                    comment("/start", START), comment("/end", END),
                    comment("/late", LATE), comment("/bot", AT, "github-actions[bot]")]

        with patch.object(audit, "collection", side_effect=fixture):
            result = audit.comments_in_window(audit.parse(START), audit.parse(END))
        self.assertEqual([c["created_at"] for c in result], [START, END] * 2)
        self.assertEqual(len({c["id"] for c in result}), 4)


class VerdictTests(unittest.TestCase):
    def setUp(self):
        self.end = audit.parse(END)
        self.job = {"id": 25, "run_id": 1, "run_attempt": 1, "status": "completed",
                    "conclusion": "success", "started_at": AT, "completed_at": END}

    def verdict(self, runs, shas=None):
        return audit.window_verdict({SHA} if shas is None else shas, runs, [], self.end)

    def test_no_run_or_wrong_sha_stays_unverified(self):
        self.assertEqual(self.verdict([]), audit.UNVERIFIED)
        self.assertEqual(self.verdict([run(head_sha=OTHER)]), audit.UNVERIFIED)

    def test_failed_and_pending_ci_have_different_verdicts(self):
        for result in ("failure", "cancelled", "timed_out"):
            with self.subTest(result=result):
                self.assertEqual(self.verdict([run(conclusion=result)]), audit.FAILED)
        self.assertEqual(self.verdict([run(status="in_progress", conclusion=None)]), audit.PENDING)
        self.assertEqual(self.verdict([run(updated_at=LATE)]), audit.PENDING)

    def test_success_requires_a_successful_job_on_the_first_attempt_before_cutoff(self):
        with patch.object(audit, "collection", return_value=[self.job]) as jobs:
            self.assertEqual(self.verdict([run()]), audit.PASS)
            jobs.assert_called_once_with("repos/example/test/actions/runs/1/attempts/1/jobs",
                                         "jobs", count_key="total_count")
        for change in ({"conclusion": "skipped"}, {"completed_at": LATE}):
            with self.subTest(change=change), patch.object(audit, "collection", return_value=[self.job | change]):
                self.assertEqual(self.verdict([run()]), audit.UNVERIFIED)
        with patch.object(audit, "collection", return_value=[self.job | {"run_id": 2}]):
            with self.assertRaisesRegex(ValueError, "Jobs de otro run o intento"):
                self.verdict([run()])
        failed = self.job | {"id": 26, "conclusion": "failure"}
        with patch.object(audit, "collection", return_value=[self.job, failed]):
            self.assertEqual(self.verdict([run()]), audit.FAILED)

    def test_rerun_does_not_replace_original_result(self):
        with patch.object(audit, "gh", return_value=run(conclusion="failure")) as first:
            self.assertEqual(self.verdict([run(run_attempt=2, updated_at=LATE)]), audit.FAILED)
        first.assert_called_once_with("repos/example/test/actions/runs/1/attempts/1")
        with patch.object(audit, "gh", return_value=run(head_sha=OTHER)):
            with self.assertRaisesRegex(ValueError, "Identidad del primer intento"):
                self.verdict([run(run_attempt=2)])

    def test_green_on_one_sha_does_not_hide_other_shas_or_a_failing_run(self):
        with patch.object(audit, "collection", return_value=[self.job]):
            self.assertEqual(self.verdict([run()], {SHA, OTHER}), audit.UNVERIFIED)
            self.assertEqual(self.verdict([run(), run(id=2, conclusion="failure")]), audit.FAILED)
            self.assertEqual(self.verdict([], set()), audit.IDLE)
            self.assertEqual(self.verdict([run()], set()), audit.OLD_RUNS)


if __name__ == "__main__":
    unittest.main()
