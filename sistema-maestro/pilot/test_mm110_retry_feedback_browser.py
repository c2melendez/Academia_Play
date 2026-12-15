"""The autonomous M6/M7 UI describes the exact cause when an attempt stays open."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Thread
import unittest

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]

from mm110_course_http import Server
from test_mm110_m6_route import answer as answer_m6, values as values_m6
from test_mm110_m7_route import answer as answer_m7, values as values_m7, enter_original_f44_transfer_recovery


class RetryFeedbackBrowser(unittest.TestCase):
    def test_transfer_distinguishes_invalid_format_and_inconclusive_result(self):
        cases = (
            (6, "F38", ("F36", "F37"), "m6-f38-t-3", "1000000001,6", answer_m6, values_m6),
            (7, "F44", (), "m7-f44-t-5", "1000000001,2,16", answer_m7, values_m7),
        )
        with TemporaryDirectory() as tmp, Server(("127.0.0.1", 0), Path(tmp) / "retry.sqlite") as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with sync_playwright() as pw:
                    browser = pw.chromium.launch()
                    base = "http://127.0.0.1:" + str(server.server_port)
                    for module, family, prerequisites, ident, unresolved, answer, values in cases:
                        with self.subTest(family=family):
                            page = browser.new_page(viewport={"width": 390, "height": 844})
                            page.goto(base)
                            expect(page.locator("#status")).to_have_text("Sesión local compartida entre módulos.")
                            token = next(c["value"] for c in page.context.cookies() if c["name"] == "mm110")
                            learner = server.course.m2.learner_for_token(token)
                            with server.course.m1.connect() as db:
                                db.execute("INSERT INTO mm110_access VALUES (?,?,?)", (learner, f"M{module}", "mm110-local-course-access-r1"))
                            stores = getattr(server.course, f"m{module}_stores")
                            for prerequisite in prerequisites:
                                store = stores[prerequisite]
                                for _ in range(5):
                                    self.assertTrue(answer(store, learner, store.start(learner))["accepted"])
                            store = stores[family]
                            for _ in range(4):
                                self.assertTrue(answer(store, learner, store.start(learner))["accepted"])
                            if family == "F44":
                                # Preserve the original construction retry test after a real
                                # conceptual rejection of the new first transfer T6.
                                enter_original_f44_transfer_recovery(store, learner)
                            path = f"/api/{family.lower()}/"
                            page.goto(base + f"/m{module}-{family.lower()}")
                            page.locator("#start").click()
                            expect(page.locator("#stage")).to_have_text("route · T")
                            a = page.evaluate("async path => (await fetch(path+'active')).json()", path)
                            self.assertEqual(ident, a["id"])
                            self.assertFalse({"expected", "correct_reason", "feedback"} & a.keys())
                            step, solution, reason = values(a)
                            page.locator("#step").fill(step)
                            page.get_by_label(a["choices"][reason], exact=True).check()
                            submit = page.get_by_role("button", name="Registrar respuesta")
                            prior = store.progress(learner)
                            for entry, expected, message in (
                                ("@@@", "INVALID_INPUT", "Verifica el formato exacto. Puedes editar tu respuesta."),
                                (unresolved, "RETRY", "La comprobación no concluyó. Puedes volver a intentar."),
                            ):
                                page.locator("#solution").fill(entry)
                                with page.expect_response("**" + path + "submit") as response:
                                    submit.click()
                                self.assertEqual({"status": expected}, response.value.json())
                                expect(page.locator("#feedback")).to_have_text(message)
                                expect(page.locator("#step")).to_be_focused()
                                expect(page.locator("#solution")).to_have_value(entry)
                                expect(page.locator("#lab")).to_be_hidden()
                                self.assertEqual(prior, store.progress(learner))
                                self.assertEqual(a["attempt_id"], store.start(learner)["attempt_id"])
                            page.locator("#solution").fill(solution)
                            submit.click()
                            expect(page.locator("#feedback")).to_contain_text("Correcto.")
                            page.close()
                    browser.close()
            finally:
                server.shutdown()
                thread.join(timeout=5)

    def test_zero_distance_and_constant_contradiction_transfer_mobile(self):
        from test_mm110_m3_cumulative import values as values_m3, complete as complete_m3
        from test_mm110_m4_cumulative import values as values_m4, complete as complete_m4
        from mm110_set_test_support import fill_set
        cases = (
            (3, "F20", values_m3, "Ruta · T", "absolute-panel", "7x-18;7x-18", "18/7"),
            (4, "F23", values_m4, "route · T", "order-demo", "2>5", "vacio"),
        )
        with TemporaryDirectory() as tmp, Server(("127.0.0.1", 0), Path(tmp) / "boundary.sqlite") as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with sync_playwright() as pw:
                    browser = pw.chromium.launch()
                    base = "http://127.0.0.1:" + str(server.server_port)
                    for module, family, values, stage, hidden_panel, proof, solution in cases:
                        with self.subTest(family=family):
                            page = browser.new_page(viewport={"width": 390, "height": 844})
                            page.goto(base)
                            expect(page.locator("#status")).to_have_text("Sesión local compartida entre módulos.")
                            token = next(c["value"] for c in page.context.cookies() if c["name"] == "mm110")
                            learner = server.course.m2.learner_for_token(token)
                            with server.course.m1.connect() as db:
                                db.execute("INSERT INTO mm110_access VALUES (?,?,?)", (learner, f"M{module}", "mm110-local-course-access-r1"))
                            stores = getattr(server.course, f"m{module}_stores")
                            # A route grant does not waive the preceding-family gate.
                            # Use the already-audited fixtures to establish real mastery.
                            ready = getattr(server.course, f"m{module}_ready")
                            self.assertFalse(ready(learner, family))
                            earlier = {f:s for f,s in stores.items() if int(f[1:]) < int(family[1:])}
                            (complete_m3 if module == 3 else complete_m4)(earlier, learner)
                            self.assertTrue(ready(learner, family))
                            self.assertTrue(server.course.status(learner)["modules"][f"M{module}"]["family_ready"][family])
                            store = stores[family]
                            def submit(a, wrong=False):
                                p, q, k = values(a)
                                if wrong:
                                    k = (k+1)%3
                                return store.submit(learner, a["attempt_id"], p, q, k) if module == 3 else store.submit(learner, a["attempt_id"], q, k, p)
                            for _ in range(4):
                                self.assertTrue(submit(store.start(learner))["accepted"])
                            prefix = f"m{module}-{family.lower()}-"
                            for suffix in ("t-3", "t-1", "t-2", "t-4"):
                                a = store.start(learner)
                                self.assertEqual(prefix + suffix, a["id"])
                                self.assertFalse(submit(a, True)["accepted"])
                            path = f"/api/{family.lower()}/"
                            page.goto(base + f"/m{module}-{family.lower()}")
                            page.locator("#start").click()
                            expect(page.locator("#stage")).to_have_text(stage)
                            expect(page.locator("#"+hidden_panel)).to_be_hidden()
                            a = page.evaluate("async path => (await fetch(path+'active')).json()", path)
                            self.assertEqual(prefix+"t-5", a["id"])
                            self.assertFalse({"expected", "correct_reason", "feedback"} & set(a))
                            page.reload()
                            expect(page.locator("#stage")).to_have_text(stage)
                            self.assertEqual(a, page.evaluate("async path => (await fetch(path+'active')).json()", path))
                            p, q, k = values(a)
                            self.assertEqual((proof, solution), (p, q))
                            page.locator("#step").fill(proof)
                            if module == 3:
                                page.locator("#solution").fill(solution)
                            else:
                                fill_set(page, "solution", solution)
                            page.get_by_label(a["choices"][k], exact=True).check()
                            page.get_by_role("button", name="Registrar respuesta").click()
                            expect(page.locator("#feedback")).to_contain_text("Correcto.")
                            expect(page.locator("#feedback")).to_be_focused()
                            self.assertEqual("MASTERED", store.progress(learner)["mastery"])
                            page.locator("#next").click()
                            expect(page.locator("#status")).to_be_focused()
                            print("MM110_BOUNDARY_TRANSFER_BROWSER " + family, flush=True)
                            page.close()
                    browser.close()
            finally:
                server.shutdown()
                thread.join(timeout=5)
