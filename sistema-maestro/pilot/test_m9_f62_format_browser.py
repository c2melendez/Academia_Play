"""F62 textual syntax recovery in the actual unassisted transfer view."""
import sys
import tempfile
import threading
import unittest
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
from mm110_course_http import Server
from mm110_m9_store import Store
from test_mm110_m9_route import answer, values


class F62FormatBrowser(unittest.TestCase):
    def test_textual_format_retry_preserves_withdrawal(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "course.sqlite"
            with Server(("127.0.0.1", 0), path) as server, sync_playwright() as pw:
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    self.check_route(server, path, pw)
                finally:
                    server.shutdown()
                    thread.join(timeout=5)

    def check_route(self, server, path, pw):
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 390, "height": 844})
        base = f"http://127.0.0.1:{server.server_port}"
        page.goto(base)
        expect(page.locator("#status")).to_have_text("Sesión local compartida entre módulos.")
        token = next(cookie["value"] for cookie in page.context.cookies() if cookie["name"] == "mm110")
        learner = server.course.m2.learner_for_token(token)
        with server.course.m1.connect() as db:
            db.execute(
                "INSERT INTO mm110_access VALUES (?,?,?)",
                (learner, "M9", "mm110-local-course-access-r1"),
            )
        for family in ("F60", "F61", "F62"):
            store = server.course.m9_stores[family]
            for _ in range(4 if family == "F62" else 5):
                self.assertTrue(answer(store, learner, store.start(learner))["accepted"])
        before = store.progress(learner)
        page.goto(base + "/m9-f62")
        page.locator("#start").click()
        expect(page.locator("#stage")).to_have_text("route · T")
        active = page.evaluate("async()=>await(await fetch('/api/f62/active')).json()")
        self.assertEqual("m9-f62-t-3", active["id"])
        self.assertFalse({"expected", "feedback", "correct_reason"} & active.keys())
        for selector in ("#lab", "#assessment-graph", "#learner-graph"):
            expect(page.locator(selector)).to_be_hidden()

        p, z, k = values(active)
        for _ in range(2):
            page.get_by_role("button", name="Usar entrada textual").first.click()
        page.locator("#step").fill(p)
        result = page.locator("#solution")
        result.fill("@@@")
        page.get_by_label(active["choices"][k], exact=True).check()
        submit = page.get_by_role("button", name="Registrar respuesta")
        with page.expect_response("**/api/f62/submit") as rejected:
            submit.click()
        self.assertEqual({"status": "INVALID_INPUT"}, rejected.value.json())
        expect(result).to_have_value("@@@")
        reopened = Store(path, "F62")
        self.assertEqual(before, reopened.progress(learner))
        self.assertEqual(active["attempt_id"], reopened.start(learner)["attempt_id"])

        result.fill(z)
        with page.expect_response("**/api/f62/submit") as corrected:
            submit.click()
        self.assertTrue(corrected.value.json()["eligible_evidence"])
        expect(page.locator("#feedback")).to_contain_text("Correcto.")
        browser.close()
