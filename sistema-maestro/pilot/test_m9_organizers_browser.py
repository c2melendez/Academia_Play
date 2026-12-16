"""M9 browser interaction and keyboard, no mastery from voluntary tutor."""
import os,sys,tempfile,threading,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from playwright.sync_api import sync_playwright,expect
from mm110_svg_contrast import assert_svg_label_contrast
from test_m9_cumulative_browser import fill_m9_answer
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"));sys.path.insert(0,str(ROOT/"tests"))
from mm110_course_http import Server
from test_mm110_m9_route import values
class M9Browser(unittest.TestCase):
    def test_f67_rounded_recovery_keeps_the_unassisted_attempt(self):
        from test_mm110_m9_route import Store, answer

        with tempfile.TemporaryDirectory() as tmp:
            database = Path(tmp) / "m9.sqlite"
            with Server(("127.0.0.1", 0), database) as server:
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    with sync_playwright() as pw:
                        browser = pw.chromium.launch()
                        page = browser.new_page(viewport={"width": 390, "height": 844})
                        base = "http://127.0.0.1:" + str(server.server_port)
                        page.goto(base)
                        expect(page.locator("#status")).to_have_text("Sesión local compartida entre módulos.")
                        token = next(c["value"] for c in page.context.cookies() if c["name"] == "mm110")
                        learner = server.course.m2.learner_for_token(token)
                        with server.course.m1.connect() as db:
                            db.execute("INSERT INTO mm110_access VALUES (?,?,?)", (learner, "M9", "mm110-local-course-access-r1"))
                        for number in range(60, 67):
                            previous = server.course.m9_stores[f"F{number}"]
                            for _ in range(5):
                                self.assertTrue(answer(previous, learner, previous.start(learner))["accepted"])
                        store = server.course.m9_stores["F67"]
                        for _ in range(4):
                            self.assertTrue(answer(store, learner, store.start(learner))["accepted"])
                        for ident, wrong in (("m9-f67-t-3", "2544"), ("m9-f67-t-1", "0")):
                            previous = store.start(learner)
                            self.assertEqual(ident, previous["id"])
                            step, _, reason = values(previous)
                            self.assertFalse(store.submit(learner, previous["attempt_id"], wrong, reason, step)["accepted"])

                        page.goto(base + "/m9-f67")
                        page.locator("#start").click()
                        expect(page.locator("#stage")).to_have_text("route · T")
                        expect(page.locator("#lab")).to_be_hidden()
                        active = page.evaluate("async () => (await fetch('/api/f67/active')).json()")
                        self.assertEqual("m9-f67-t-4", active["id"])
                        self.assertFalse({"expected", "stimulus", "feedback", "correct_reason"} & set(active))
                        step, solution, reason = values(active)
                        before = store.progress(learner)
                        page.get_by_label(active["choices"][reason], exact=True).check()
                        fill_m9_answer(page, active, "step", "151,1/2,5|(837/100,9]|h|g")
                        fill_m9_answer(page, active, "solution", "8.3")
                        submit = page.get_by_role("button", name="Registrar respuesta")
                        with page.expect_response("**/api/f67/submit") as invalid:
                            submit.click()
                        self.assertEqual({"status": "INVALID_INPUT"}, invalid.value.json())
                        expect(page.locator("#lab")).to_be_hidden()
                        reopened = Store(database, "F67")
                        self.assertEqual(before, reopened.progress(learner))
                        self.assertEqual(active, reopened.active(learner))
                        fill_m9_answer(page, active, "step", step)
                        fill_m9_answer(page, active, "solution", solution)
                        with page.expect_response("**/api/f67/submit") as response:
                            submit.click()
                        self.assertTrue(response.value.json()["eligible_evidence"])
                        expect(page.locator("#feedback")).to_contain_text("Correcto.")
                finally:
                    server.shutdown()
                    thread.join(timeout=5)

    def test_p1412_contextual_transfer_mobile(self):
        from test_mm110_m9_route import answer
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port);page.goto(base)
                    expect(page.locator("#status")).to_have_text("Sesión local compartida entre módulos.")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    u=server.course.m2.learner_for_token(token)
                    with server.course.m1.connect() as db:
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M9","mm110-local-course-access-r1"))
                    cases=[
                        ("F60","m9-f60-t-3",{}),
                        ("F61","m9-f61-t-5",{"base":"1/3","scale":"12","k":"-9"}),
                        ("F62","m9-f62-t-3",{}),
                        ("F63","m9-f63-t-5",{"base":"4","scale":"-9","side":"-1","h":"6","k":"7"}),
                        ("F64","m9-f64-t-3",{}),
                        ("F65","m9-f65-t-3",{}),
                        ("F66","m9-f66-t-5",{}),
                        ("F67","m9-f67-t-3",{}),
                    ]
                    for f,ident,params in cases:
                        self.assertIsNone(server.course.m9_active(u),f)
                        store=server.course.m9_stores[f]
                        for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                        page.goto(base+"/m9-"+f.lower());expect(page).to_have_url(base+"/m9-"+f.lower())
                        page.locator("#start").click()
                        expect(page.locator("#stage")).to_have_text("route · T")
                        expect(page.locator("#lab")).to_be_hidden()
                        expect(page.locator("#assessment-graph")).to_be_hidden()
                        a=page.evaluate("async f=>await(await fetch('/api/'+f+'/active')).json()",f.lower())
                        self.assertEqual(ident,a["id"])
                        self.assertFalse({"expected","stimulus","feedback","correct_reason","exp_log_spec"}&set(a))
                        if f == "F61":
                            expect(page.locator("#choices")).not_to_contain_text("A=f(0)")
                        if f == "F63":
                            expect(page.locator("#choices")).not_to_contain_text("argumentos 1 y a")
                        expect(page.locator("#expression")).to_have_text(a["expression"])
                        if f=="F66":
                            p,_,k=values(a)
                            fill_m9_answer(page,a,"step",p)
                            fill_m9_answer(page,a,"solution","7,14")
                            page.get_by_label(a["choices"][k],exact=True).check()
                            page.get_by_role("button",name="Registrar respuesta").click()
                            expect(page.locator("#feedback")).to_contain_text("Revisa tu respuesta.")
                            page.locator("#next").click()
                            page.locator("#start").click()
                            expect(page.locator("#stage")).to_have_text("route · T")
                            a=page.evaluate("async()=>await(await fetch('/api/f66/active')).json()")
                            self.assertEqual("m9-f66-t-7",a["id"])
                            expect(page.locator("#lab")).to_be_hidden()
                            expect(page.locator("#choices")).not_to_contain_text("x>36")
                            expect(page.locator("#choices")).not_to_contain_text("mayor que 1")
                            expect(page.locator("#feedback")).to_have_text("")
                        p,z,k=values(a)
                        malformed = {
                            "F61": ("(0,inf)|@@@", z),
                            "F63": ("R|@@@", z),
                            "F64": ("31-x|26-x", "@@@"),
                        }.get(f)
                        if malformed:
                            before = store.progress(u)
                            fill_m9_answer(page, a, "step", malformed[0])
                            fill_m9_answer(page, a, "solution", malformed[1])
                            page.get_by_label(a["choices"][k],exact=True).check()
                            with page.expect_response(f"**/api/{f.lower()}/submit") as response:
                                page.get_by_role("button",name="Registrar respuesta").click()
                            self.assertEqual({"status": "INVALID_INPUT"}, response.value.json())
                            self.assertEqual(before, store.progress(u))
                            self.assertEqual(a["attempt_id"], store.start(u)["attempt_id"])
                            expect(page.locator("#lab")).to_be_hidden()
                            expect(page.locator("#assessment-graph")).to_be_hidden()
                        if params:
                            expect(page.locator("#learner-graph")).to_be_visible()
                            expect(page.locator("#curve-apply")).to_be_disabled()
                            for key,val in params.items():page.locator("#curve-"+key).fill(val)
                            expect(page.locator("#curve-apply")).to_be_enabled()
                            page.locator("#curve-apply").click()
                            expect(page.locator("#solution")).to_have_value(z)
                        else:
                            expect(page.locator("#learner-graph")).to_be_hidden()
                            fill_m9_answer(page, a, "solution", z)
                        fill_m9_answer(page, a, "step", p)
                        page.get_by_label(a["choices"][k],exact=True).check()
                        page.get_by_role("button",name="Registrar respuesta").click()
                        expect(page.locator("#feedback")).to_contain_text("Correcto.")
                        expect(page.locator("#feedback")).to_be_focused()
                        self.assertEqual("MASTERED",store.progress(u)["mastery"])
                        self.assertEqual("COMPLETE",store.progress(u)["status"])
                        page.locator("#next").click();expect(page.locator("#status")).to_be_focused()
                        print("MM110_M9_CONTEXTUAL_TRANSFER "+f,flush=True)
                        if f=="F63":
                            self.assertEqual(("(-inf,6)|R","4,-9,-1,6,7"),(p,z))
                            from mm110_exp_log_checks import verify
                            fixture=("construct_log","4|6,-1,7,-2","(-inf,6)|R")
                            self.assertEqual("VERIFIED",verify(*fixture,"4,-9,-1,6,7").status)
                            self.assertEqual("EXP_LOG_MISMATCH",verify(*fixture,"4,-9,1,6,7").reason)
                            print("MM110_F63_DEPTH left domain and reflected logarithm",flush=True)
                        if f=="F61":
                            self.assertEqual(("R|(-9,inf)","1/3,12,-9"),(p,z))
                            from mm110_exp_log_checks import verify
                            fixture=("construct_exp","-9,3,-5","R|(-9,inf)")
                            self.assertEqual("VERIFIED",verify(*fixture,"1/3,12,-9").status)
                            self.assertEqual("EXP_LOG_MISMATCH",verify(*fixture,"3,12,-9").reason)
                            print("MM110_F61_DEPTH positive scale with decreasing base and excluded limit",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_f62_f64_log_diversity_mobile(self):
        from test_mm110_m9_route import answer
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port);page.goto(base)
                    expect(page.locator("#status")).to_have_text("Sesión local compartida entre módulos.")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    u=server.course.m2.learner_for_token(token)
                    with server.course.m1.connect() as db:
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M9","mm110-local-course-access-r1"))
                    for family in ("F60","F61","F62","F63","F64"):
                        f=family.lower();store=server.course.m9_stores[family]
                        if family not in ("F62","F64"):
                            for _ in range(5):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                            self.assertEqual("MASTERED",store.progress(u)["mastery"])
                            continue
                        for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                        page.goto(base+"/m9-"+f)
                        expect(page.locator("#start")).to_be_enabled()
                        wrong="3" if family=="F62" else "(-inf,26) union (30,inf)"
                        for n in ("3","4"):
                            page.locator("#start").click()
                            expect(page.locator("#stage")).to_have_text("route · T")
                            a=page.evaluate("async f=>await(await fetch('/api/'+f+'/active')).json()",f)
                            self.assertEqual("m9-"+f+"-t-"+n,a["id"])
                            self.assertFalse({"expected","stimulus","feedback","correct_reason","exp_log_spec"}&set(a))
                            p,z,k=values(a)
                            if n=="4":
                                for sel in ("#lab","#assessment-graph","#learner-graph"):
                                    expect(page.locator(sel)).to_be_hidden()
                                for width in (320,390):
                                    page.set_viewport_size({"width":width,"height":844})
                                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                                if family=="F62":
                                    expect(page.locator("#choices")).not_to_contain_text("(7/2)/(3/4)")
                                    # Squaring or inverting both log arguments preserves the ratio.
                                    self.assertEqual(("7/2|3/4","7/2|3/4"),(p,z))
                                    p,z="49/4|9/16","2/7|4/3"
                                else:p="-3:x-29;1:37-x;2:x-31"
                            fill_m9_answer(page, a, "step", p)
                            fill_m9_answer(page, a, "solution", wrong if n=="3" else z, log_form="base")
                            page.get_by_label(a["choices"][k],exact=True).check()
                            page.get_by_role("button",name="Registrar respuesta").click()
                            expect(page.locator("#feedback")).to_contain_text("Revisa" if n=="3" else "Correcto.")
                            page.locator("#next").click()
                        self.assertEqual("MASTERED",store.progress(u)["mastery"])
                        expect(page.locator("#status")).to_be_focused()
                        print("MM110_LOG_DIVERSITY_MOBILE "+family+" exact mobile recovery, no guide",flush=True)
                        if family=="F62":
                            print("MM110_F62_DEPTH equivalent ratios of logarithms for a decreasing base",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_f62_identity_decision_keeps_the_unaided_attempt(self):
        from test_mm110_m9_route import answer
        with tempfile.TemporaryDirectory() as tmp, Server(("127.0.0.1", 0), Path(tmp)/"db.sqlite") as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with sync_playwright() as pw:
                    browser = pw.chromium.launch()
                    page = browser.new_page(viewport={"width": 390, "height": 844})
                    base = "http://127.0.0.1:" + str(server.server_port)
                    page.goto(base)
                    expect(page.locator("#status")).to_have_text("Sesión local compartida entre módulos.")
                    token = next(c["value"] for c in page.context.cookies() if c["name"] == "mm110")
                    learner = server.course.m2.learner_for_token(token)
                    with server.course.m1.connect() as db:
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",
                                   (learner, "M9", "mm110-local-course-access-r1"))
                    for prerequisite in ("F60", "F61"):
                        prior = server.course.m9_stores[prerequisite]
                        for _ in range(5):
                            self.assertTrue(answer(prior, learner, prior.start(learner))["accepted"])
                    store = server.course.m9_stores["F62"]
                    for _ in range(4):
                        self.assertTrue(answer(store, learner, store.start(learner))["accepted"])
                    for expected in ("m9-f62-t-3", "m9-f62-t-4"):
                        current = store.start(learner)
                        self.assertEqual(expected, current["id"])
                        step, result, reason = values(current)
                        self.assertFalse(store.submit(learner, current["attempt_id"], result,
                                                       (reason + 1) % 3, step)["accepted"])
                    page.goto(base + "/m9-f62")
                    with page.expect_response("**/api/f62/start") as started:
                        page.locator("#start").click()
                    self.assertTrue(started.value.ok, started.value.status)
                    expect(page.locator("#stage")).to_have_text("route · T")
                    a = store.active(learner)
                    self.assertEqual("m9-f62-t-2", a["id"])
                    self.assertFalse({"expected", "feedback", "correct_reason", "exp_log_spec"} & set(a))
                    step, solution, reason = values(a)
                    before = store.progress(learner)
                    page.locator("#step").fill("R")
                    page.locator("#solution").fill("ilegible")
                    page.get_by_label(a["choices"][reason], exact=True).check()
                    with page.expect_response("**/api/f62/submit") as submitted:
                        page.get_by_role("button", name="Registrar respuesta").click()
                    self.assertEqual({"status": "INVALID_INPUT"}, submitted.value.json())
                    expect(page.locator("#solution")).to_have_value("ilegible")
                    for selector in ("#lab", "#assessment-graph", "#learner-graph"):
                        expect(page.locator(selector)).to_be_hidden()
                    self.assertEqual(before, store.progress(learner))
                    self.assertEqual(a, store.active(learner))
                    page.locator("#step").fill(step)
                    page.locator("#solution").fill(solution)
                    page.get_by_role("button", name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Correcto.")
                    self.assertEqual("MASTERED", store.progress(learner)["mastery"])
                    browser.close()
            finally:
                server.shutdown()
                thread.join(timeout=5)

    def test_f64_equivalent_change_base_mobile(self):
        from test_mm110_m9_route import Store, answer
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port);page.goto(base)
                    expect(page.locator("#status")).to_have_text("Sesión local compartida entre módulos.")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    u=server.course.m2.learner_for_token(token)
                    with server.course.m1.connect() as db:
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M9","mm110-local-course-access-r1"))
                    for n in range(60,64):
                        prior=server.course.m9_stores["F"+str(n)]
                        for _ in range(5):self.assertTrue(answer(prior,u,prior.start(u))["accepted"])
                    store=server.course.m9_stores["F64"]
                    for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                    page.goto(base+"/m9-f64")
                    for ident,wrong in (("3","(-inf,26) union (30,inf)"),("4","(31,37]"),("2",None)):
                        expect(page.locator("#start")).to_be_enabled()
                        page.locator("#start").click()
                        expect(page.locator("#stage")).to_have_text("route · T")
                        a=page.evaluate("async()=>await(await fetch('/api/f64/active')).json()")
                        self.assertEqual("m9-f64-t-"+ident,a["id"])
                        self.assertFalse({"expected","stimulus","feedback","correct_reason","exp_log_spec"}&set(a))
                        expect(page.locator("#lab")).to_be_hidden()
                        p,z,k=values(a)
                        if wrong is None:
                            p,z="2/6|18/2|6/2","-2/4"
                            for width in (320,390):
                                page.set_viewport_size({"width":width,"height":844})
                                self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                        page.locator("#step").fill(p);page.locator("#solution").fill(z if wrong is None else wrong)
                        page.get_by_label(a["choices"][k],exact=True).check()
                        if ident == "2":
                            before = store.progress(u)
                            page.locator("#solution").fill("@@@")
                            with page.expect_response("**/api/f64/submit") as response:
                                page.get_by_role("button",name="Registrar respuesta").click()
                            self.assertEqual({"status": "INVALID_INPUT"}, response.value.json())
                            expect(page.locator("#solution")).to_have_value("@@@")
                            expect(page.locator("#lab")).to_be_hidden()
                            persisted = Store(Path(tmp) / "db.sqlite", "F64")
                            self.assertEqual(before, persisted.progress(u))
                            self.assertEqual(a["attempt_id"], persisted.start(u)["attempt_id"])
                            page.locator("#solution").fill(z)
                        page.get_by_role("button",name="Registrar respuesta").click()
                        expect(page.locator("#feedback")).to_contain_text("Correcto." if wrong is None else "Revisa")
                        page.locator("#next").click()
                    self.assertEqual("MASTERED",store.progress(u)["mastery"])
                    expect(page.locator("#status")).to_be_focused()
                    print("MM110_F64_EQUIVALENT_BASE_MOBILE",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_f65_f67_numeric_transfer_mobile(self):
        from test_mm110_m9_route import answer
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port);page.goto(base)
                    expect(page.locator("#status")).to_have_text("Sesión local compartida entre módulos.")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    u=server.course.m2.learner_for_token(token)
                    with server.course.m1.connect() as db:
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M9","mm110-local-course-access-r1"))
                    for n in range(60,68):
                        family="F"+str(n);f=family.lower();store=server.course.m9_stores[family]
                        if n not in (60,65,67):
                            for _ in range(5):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                            self.assertEqual("MASTERED",store.progress(u)["mastery"])
                            continue
                        for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                        page.goto(base+"/m9-"+f)
                        expect(page.locator("#start")).to_be_enabled()
                        cases=(("3","geometrica|102"),("1","aritmetica|4"),("4",None)) if n==60 else (("3","1"),("5",None)) if n==65 else (("3","2544"),("1","0"),("4",None))
                        for ident,wrong in cases:
                            page.locator("#start").click()
                            expect(page.locator("#stage")).to_have_text("route · T")
                            a=page.evaluate("async f=>await(await fetch('/api/'+f+'/active')).json()",f)
                            self.assertEqual("m9-"+f+"-t-"+ident,a["id"])
                            self.assertFalse({"expected","stimulus","feedback","correct_reason","exp_log_spec"}&set(a))
                            p,z,k=values(a)
                            if n==60 and wrong is None:
                                # Positive square root of (4/5)^3, rationalized.
                                self.assertEqual(("64/125","8*sqrt(5)/25"),(p,z))
                            if wrong is None:
                                for sel in ("#lab","#assessment-graph","#learner-graph"):
                                    expect(page.locator(sel)).to_be_hidden()
                                for width in (320,390):
                                    page.set_viewport_size({"width":width,"height":844})
                                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                                z=z.replace(".",",")
                            page.locator("#step").fill(p)
                            page.get_by_label(a["choices"][k],exact=True).check()
                            if n==65 and ident=="3":
                                before = store.progress(u)
                                expect(page.locator("#lab")).to_be_hidden()
                                page.locator("#solution").fill("@@@")
                                with page.expect_response("**/api/f65/submit") as response:
                                    page.get_by_role("button",name="Registrar respuesta").click()
                                self.assertEqual({"status": "INVALID_INPUT"}, response.value.json())
                                expect(page.locator("#solution")).to_have_value("@@@")
                                expect(page.locator("#lab")).to_be_hidden()
                                self.assertEqual(before, store.progress(u))
                                self.assertEqual(a["attempt_id"], store.start(u)["attempt_id"])
                            page.locator("#solution").fill(z if wrong is None else wrong)
                            page.get_by_role("button",name="Registrar respuesta").click()
                            expect(page.locator("#feedback")).to_contain_text("Correcto." if wrong is None else "Revisa")
                            page.locator("#next").click()
                        self.assertEqual("MASTERED",store.progress(u)["mastery"])
                        expect(page.locator("#status")).to_be_focused()
                        print("MM110_NUMERIC_MOBILE "+family+" exact mobile recovery, no guide",flush=True)
                        if family=="F60":
                            print("MM110_F60_DEPTH negative rational exponent and exact positive scale",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_f66_empty_admissible_solution_mobile(self):
        from test_mm110_m9_route import answer
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port);page.goto(base)
                    expect(page.locator("#status")).to_have_text("Sesión local compartida entre módulos.")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    u=server.course.m2.learner_for_token(token)
                    with server.course.m1.connect() as db:
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M9","mm110-local-course-access-r1"))
                    for n in range(60,66):
                        prior=server.course.m9_stores["F"+str(n)]
                        for _ in range(5):self.assertTrue(answer(prior,u,prior.start(u))["accepted"])
                    store=server.course.m9_stores["F66"]
                    for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                    page.goto(base+"/m9-f66")
                    for ident,wrong in (("5","7,14"),("7",None)):
                        expect(page.locator("#start")).to_be_enabled()
                        page.locator("#start").click()
                        expect(page.locator("#stage")).to_have_text("route · T")
                        a=page.evaluate("async()=>await(await fetch('/api/f66/active')).json()")
                        self.assertEqual("m9-f66-t-"+ident,a["id"])
                        self.assertFalse({"expected","stimulus","feedback","correct_reason","exp_log_spec"}&set(a))
                        for sel in ("#lab","#assessment-graph","#learner-graph"):
                            expect(page.locator(sel)).to_be_hidden()
                        if wrong is None:
                            for width in (320,390):
                                page.set_viewport_size({"width":width,"height":844})
                                self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                        p,z,k=values(a)
                        if ident == "7" and wrong is None:
                            before = store.progress(u)
                            fill_m9_answer(page, a, "step", "R|3/4*x-23|92/3")
                            fill_m9_answer(page, a, "solution", "@@@")
                            page.get_by_label(a["choices"][k],exact=True).check()
                            with page.expect_response("**/api/f66/submit") as response:
                                page.get_by_role("button",name="Registrar respuesta").click()
                            self.assertEqual({"status": "INVALID_INPUT"}, response.value.json())
                            self.assertEqual(before, store.progress(u))
                            self.assertEqual(a["attempt_id"], store.start(u)["attempt_id"])
                            expect(page.locator("#lab")).to_be_hidden()
                        fill_m9_answer(page, a, "step", p)
                        fill_m9_answer(page, a, "solution", z if wrong is None else wrong)
                        page.get_by_label(a["choices"][k],exact=True).check()
                        submit = page.get_by_role("button", name="Registrar respuesta")
                        if wrong is None:
                            feedback = page.locator("#feedback")
                            domain = page.locator("#log-equation-domain")
                            solution = page.locator("#log-equation-solutions")
                            prior = store.progress(u)
                            solution.fill("1/0")
                            with page.expect_response("**/api/f66/submit") as malformed:
                                submit.click()
                            self.assertEqual({"status": "INVALID_INPUT"}, malformed.value.json())
                            expect(feedback).to_contain_text("Revisa el formato")
                            expect(domain).to_be_focused()
                            expect(domain).to_have_attribute("aria-describedby", "prompt feedback")
                            expect(solution).to_have_value("1/0")
                            self.assertEqual(prior, store.progress(u))

                            fill_m9_answer(page, a, "solution", z)
                            with patch("mm110_m9_assess.verify_isolated",
                                       return_value=SimpleNamespace(status="INCONCLUSIVE")):
                                with page.expect_response("**/api/f66/submit") as inconclusive:
                                    submit.click()
                                self.assertEqual({"status": "RETRY"}, inconclusive.value.json())
                            expect(feedback).to_contain_text("No se pudo comprobar la respuesta")
                            expect(feedback).to_be_focused()
                            expect(solution).to_have_value("∅")
                            self.assertEqual(prior, store.progress(u))
                            active = page.evaluate("async()=>await(await fetch('/api/f66/active')).json()")
                            self.assertEqual(a["attempt_id"], active["attempt_id"])
                        submit.click()
                        expect(page.locator("#feedback")).to_contain_text("Correcto." if wrong is None else "Revisa")
                        if wrong is None:
                            expect(page.locator("#feedback")).to_contain_text("los logaritmos originales no existen")
                            expect(page.locator("#feedback")).to_be_focused()
                        page.locator("#next").click()
                    self.assertEqual("MASTERED",store.progress(u)["mastery"])
                    expect(page.locator("#status")).to_be_focused()
                    print("MM110_F66_EMPTY_SOLUTION_MOBILE exact candidate rejected by original domain",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_autonomous_exp_log_construction_mobile(self):
        from test_mm110_m9_route import answer
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port);page.goto(base)
                    expect(page.locator("#m9-state")).to_contain_text("Ruta bloqueada")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    u=server.course.m2.learner_for_token(token)
                    with server.course.m1.connect() as db:db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M9","mm110-local-course-access-r1"))
                    for f in ("F60","F61","F62","F63"):
                        s=server.course.m9_stores[f]
                        for _ in range(5):self.assertTrue(answer(s,u,s.start(u))["accepted"])
                    for f,skill,params,domain in [
                        ("F61","construccion_exponencial",{"base":"3","scale":"-3","k":"4"},"R|(-inf,4)"),
                        ("F63","construccion_logaritmica",{"base":"2","scale":"-3","side":"-1","h":"3","k":"5"},"(-inf,3)|R")]:
                        s=server.course.m9_stores[f];a=s.start(u,"coverage",skill=skill)
                        page.goto(base+"/m9-"+f.lower())
                        expect(page.locator("#stage")).to_contain_text("coverage")
                        expect(page.locator("#assessment-graph")).to_be_hidden()
                        expect(page.locator("#lab")).to_be_hidden()
                        expect(page.locator("#curve-apply")).to_be_disabled()
                        expect(page.locator("#curve-status")).to_contain_text("Completa parámetros")
                        for key, value in params.items():
                            page.locator("#curve-" + key).fill(value.replace("-", "−"))
                        expect(page.locator("#curve-scale")).to_have_value("−3")
                        if f == "F63":
                            expect(page.locator("#curve-side")).to_have_value("−1")
                        expect(page.locator("#curve-apply")).to_be_enabled()
                        expect(page.locator("#curve-apply")).to_have_attribute("data-learner-invalid","false")
                        expect(page.locator("#curve-status")).to_contain_text("Escala A: −3")
                        if f == "F63":
                            expect(page.locator("#curve-status")).to_contain_text("Signo B (1 o −1): −1")
                        page.locator("#solution").fill(",".join(params.values()))
                        page.locator("#curve-base").fill("0")
                        expect(page.locator("#solution")).to_have_value(",".join(params.values()))
                        expect(page.locator("#curve-apply")).to_be_disabled()
                        expect(page.locator("#curve-apply")).to_have_attribute("data-learner-invalid","true")
                        page.locator("#curve-base").fill(params["base"])
                        expect(page.locator("#curve-apply")).to_be_enabled()
                        expect(page.locator("#learner-graph svg path")).to_have_count(1)
                        page.locator("#curve-apply").click()
                        expect(page.locator("#solution")).to_have_value(",".join(params.values()))
                        page.locator("#curve-base").fill("0")
                        expect(page.locator("#solution")).to_have_value("")
                        page.locator("#solution").fill(",".join(params.values()))
                        page.locator("#curve-base").fill(params["base"])
                        expect(page.locator("#solution")).to_have_value(",".join(params.values()))
                        print("MM110_P186_GRAPH_INPUT "+f+" manual preserved; stale import cleared",flush=True)
                        page.locator("#step").fill(domain)
                        page.get_by_label(a["choices"][values(a)[2]],exact=True).check()
                        page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                        result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                        self.assertEqual([],result["violations"])
                        page.get_by_role("button",name="Registrar respuesta").click()
                        expect(page.locator("#feedback")).to_contain_text("Correcto.")
                        self.assertIn(skill,s.progress(u)["coverage"]["observed"])
                        self.assertEqual(5,s.progress(u)["completed"])
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_f67_matched_model_comparisons_mobile(self):
        # Independent numerical expectations at identical inputs. Exploration
        # remains formative, including when course access is locked.
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port)
                    page.goto(base+"/m9-f67")
                    expect(page.locator("#tutor-a")).to_be_visible()
                    expect(page.locator("#start")).to_be_hidden()
                    page.locator("#prediction").fill("Coinciden al principio, después se separan.")
                    page.locator("#predict").click()
                    page.locator("#case").select_option("4")
                    page.locator("#u").focus();page.keyboard.press("Home")
                    expect(page.locator("#lab-result")).to_have_text("Aditivo 120; multiplicativo 120 unidades")
                    page.keyboard.press("ArrowRight")
                    expect(page.locator("#lab-result")).to_have_text("Aditivo 132; multiplicativo 132 unidades")
                    page.keyboard.press("ArrowRight")
                    expect(page.locator("#lab-result")).to_have_text("Aditivo 144; multiplicativo 145.2 unidades")
                    expect(page.locator("#representation-values tr").filter(has_text="Diferencia M−A")).to_contain_text("1.2 unidades")
                    expect(page.locator("#marks circle")).to_have_count(26)
                    expect(page.locator("#graph-desc")).to_contain_text("no se supone interpolación")
                    page.locator("#case").select_option("5")
                    expect(page.locator("#lab-result")).to_have_text("Periódica 145.861 L; continua 146.568 L")
                    expect(page.locator("#representation-values tr").filter(has_text="Tasa efectiva periódica")).to_contain_text("10.25 %")
                    expect(page.locator("#representation-values tr").filter(has_text="Tasa efectiva continua")).to_contain_text("10.517 %")
                    expect(page.locator("#marks circle")).to_have_count(25)
                    expect(page.locator("#graph-desc")).to_contain_text("fechas intermedias no son saldos periódicos")
                    page.locator("#periods").focus();page.keyboard.press("ArrowRight")
                    expect(page.locator("#marks circle")).to_have_count(37)
                    expect(page.locator("#representation-values tr").filter(has_text="Tasa efectiva periódica")).to_contain_text("10.337 %")
                    expect(page.locator("#progress")).to_have_attribute("value","0")
                    for width in (390,320):
                        page.set_viewport_size({"width":width,"height":844})
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"),width)
                        self.assertTrue(page.evaluate("document.getElementById('case').getBoundingClientRect().right <= innerWidth"),width)
                    page.set_viewport_size({"width":390,"height":844})
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    self.assertEqual([],result["violations"])
                    page.locator("#reset-lab").click()
                    expect(page.locator("#manipulation")).to_be_hidden()
                    expect(page.locator("#case")).to_have_value("0")
                    expect(page.locator("#progress")).to_have_attribute("value","0")
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_numeric_format_recovery_mobile(self):
        from test_mm110_m9_route import answer
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port)
                    page.goto(base)
                    expect(page.locator("#status")).to_have_text("Sesión local compartida entre módulos.")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    u=server.course.m2.learner_for_token(token)
                    with server.course.m1.connect() as db:
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M9","mm110-local-course-access-r1"))
                    cases={
                        60:(("3","1|10","geometrica|@@@",None),),
                        67:(("3","1,2","@@@","2544"),("1","11,1,1|[0,8]|h|g","@@@",None)),
                    }
                    for n in range(60,68):
                        store=server.course.m9_stores["F"+str(n)]
                        for _ in range(4 if n in cases else 5):
                            self.assertTrue(answer(store,u,store.start(u))["accepted"])
                        if n not in cases:
                            continue
                        route=f"/m9-f{n}"
                        api=f"/api/f{n}/"
                        page.goto(base+route)
                        for ident,bad_step,bad_solution,conceptual in cases[n]:
                            page.locator("#start").click()
                            expect(page.locator("#stage")).to_have_text("route · T")
                            expect(page.locator("#lab")).to_be_hidden()
                            expect(page.locator("#assessment-graph")).to_be_hidden()
                            a=page.evaluate("async path=>(await fetch(path+'active')).json()",api)
                            self.assertEqual(f"m9-f{n}-t-{ident}",a["id"])
                            self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
                            step,solution,reason=values(a)
                            before=store.progress(u)
                            page.locator("#step").fill(bad_step)
                            page.locator("#solution").fill(bad_solution)
                            page.get_by_label(a["choices"][reason],exact=True).check()
                            submit=page.get_by_role("button",name="Registrar respuesta")
                            with page.expect_response("**"+api+"submit") as response:
                                submit.click()
                            self.assertEqual({"status":"INVALID_INPUT"},response.value.json())
                            self.assertEqual(before,store.progress(u))
                            self.assertEqual(a["attempt_id"],store.start(u)["attempt_id"])
                            page.locator("#step").fill(step)
                            page.locator("#solution").fill(solution if conceptual is None else conceptual)
                            submit.click()
                            expect(page.locator("#feedback")).to_contain_text("Correcto." if conceptual is None else "Revisa")
                            page.locator("#next").click()
                    browser.close()
            finally:
                server.shutdown()
                thread.join(timeout=5)

    def test_eight_organizers_and_tutor(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port)
                    page.goto(base)
                    expect(page.locator("#m9-state")).to_contain_text("Ruta bloqueada")
                    for n in range(60,68):
                        page.goto(base+"/m9-f"+str(n))
                        expect(page.locator("#tutor-a")).to_be_visible()
                        expect(page.locator("#start")).to_be_hidden()
                        expect(page.locator("#manipulation")).to_be_hidden()
                        page.locator("#predict").click()
                        expect(page.locator("#lab-msg")).to_contain_text("Escribe una predicción")
                        page.locator("#prediction").fill("Mi predicción")
                        page.locator("#predict").click()
                        expect(page.locator("#manipulation")).to_be_visible()
                        self.assertGreaterEqual(page.locator("#representation-values tr").count(),3)
                        before=page.locator("#lab-result").inner_text()
                        if n==60:
                            page.locator("#v").select_option("0.5")
                            expect(page.locator("#lab-result")).to_contain_text("0.5")
                        elif n==61:
                            page.locator("#v").select_option("-1")
                            expect(page.locator("#lab-result")).to_contain_text("decrece")
                        elif n==62:
                            page.locator("#v").focus();page.keyboard.press("Home")
                            expect(page.locator("#lab-result")).to_contain_text("recupera -3")
                            expect(page.locator("#marks path")).to_have_count(2)
                        elif n==63:
                            page.locator("#v").select_option("-1")
                            expect(page.locator("#lab-result")).to_contain_text("(−∞,1)")
                            expect(page.locator("#domain-visual")).to_be_visible()
                            expect(page.locator('#domain-marks circle[data-boundary="open"]')).to_have_attribute("fill","#fff")
                            expect(page.locator("#domain-desc")).to_have_text("x menor que 1; extremo abierto.")
                        elif n==64:
                            page.locator("#v").focus();page.keyboard.press("Home")
                            page.locator("#k").focus();page.keyboard.press("Home")
                            expect(page.locator("#lab-result")).to_contain_text("fuera del dominio")
                            page.locator("#case").select_option("2")
                            expect(page.locator("#lab-result")).to_contain_text("2log(|u|)")
                        elif n==65:
                            page.locator("#k").focus();page.keyboard.press("Home")
                            expect(page.locator("#lab-result")).to_contain_text("Sin solución real")
                        elif n==66:
                            expect(page.locator("#lab-result")).to_contain_text("Candidatos -2, 3; válidos 3")
                            page.locator("#k").focus();page.keyboard.press("End")
                            expect(page.locator("#marks circle")).to_have_count(2)
                        elif n==67:
                            expect(page.locator("#representation-values tr").filter(has_text="Tiempo recuperado")).to_contain_text("12 h")
                            page.locator("#case").select_option("1")
                            page.locator("#u").focus();page.keyboard.press("ArrowLeft")
                            expect(page.locator("#lab-result")).to_contain_text("fuera del conjunto discreto")
                            page.locator("#target").focus();page.keyboard.press("ArrowRight")
                            expect(page.locator("#representation-values tr").filter(has_text="Tiempo recuperado")).to_contain_text("fuera del dominio")
                            page.locator("#case").select_option("2")
                            expect(page.locator("#representation-values tr").filter(has=page.get_by_role("rowheader",name="Dominio",exact=True))).to_contain_text("t = j/2 años; j entero de 0 a 24")
                            expect(page.locator("#marks path")).to_have_count(0)
                            expect(page.locator("#marks circle")).to_have_count(25)
                            page.locator("#periods").focus();page.keyboard.press("End")
                            expect(page.locator("#representation-values tr").filter(has=page.get_by_role("rowheader",name="Dominio",exact=True))).to_contain_text("t = j/4 años; j entero de 0 a 48")
                            expect(page.locator("#marks circle")).to_have_count(49)
                            page.locator("#case").select_option("3")
                            expect(page.locator("#representation-values")).to_contain_text("e^")
                            expect(page.locator("#representation-values tr").filter(has=page.get_by_role("rowheader",name="Dominio",exact=True))).to_contain_text("0≤t≤12 años")
                            expect(page.locator("#marks path")).to_have_count(1)
                        if n==67:
                            expect(page.locator("#m9-depth")).to_be_visible()
                            expect(page.locator("#m9-depth-first-label")).to_have_text("Interpretación del modelo")
                            for i,first,second,wrong_first,wrong_second in (
                                (0,"constant","all","unique","closed"),
                                (1,"constant","all","unique","continuous"),
                                (2,"constant","none","zero","all"),
                                (3,"half","time","wrong","five"),
                                (4,"half","none","five","time")):
                                page.locator("#m9-depth-case").select_option(str(i))
                                expect(page.locator("#m9-depth-candidates-panel")).to_be_hidden()
                                page.locator("#m9-depth-check").click()
                                expect(page.locator("#m9-depth-result")).to_have_text("Completa las dos decisiones.")
                                page.locator("#m9-depth-first").select_option(wrong_first)
                                page.locator("#m9-depth-second").select_option(second)
                                page.locator("#m9-depth-check").click()
                                expect(page.locator("#m9-depth-result")).to_have_attribute("data-correct","false")
                                page.locator("#m9-depth-first").select_option(first)
                                page.locator("#m9-depth-second").select_option(wrong_second)
                                page.locator("#m9-depth-check").click()
                                expect(page.locator("#m9-depth-result")).to_have_attribute("data-correct","false")
                                page.locator("#m9-depth-second").select_option(second)
                                expect(page.locator("#m9-depth-result")).to_have_text("")
                                page.locator("#m9-depth-check").click()
                                expect(page.locator("#m9-depth-result")).to_have_attribute("data-correct","true")
                                for width in (320,390):
                                    page.set_viewport_size({"width":width,"height":844})
                                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                            expect(page.locator("#progress")).to_have_attribute("value","0")
                            print("MM110_F67_RECOVERY_PREIMAGE 5 exact cases, 15 negative checks, no credit",flush=True)
                        if n==65:
                            expect(page.locator("#m9-depth")).to_be_visible()
                            expect(page.locator("#m9-depth-first-label")).to_have_text("Igualdad de exponentes en base común")
                            for i,first,second,wrong_first,wrong_second in (
                                (0,"identity","all","contradiction","none"),
                                (1,"contradiction","none","identity","all"),
                                (2,"unique","five","wrong","other")):
                                page.locator("#m9-depth-case").select_option(str(i))
                                expect(page.locator("#m9-depth-candidates-panel")).to_be_hidden()
                                page.locator("#m9-depth-check").click()
                                expect(page.locator("#m9-depth-result")).to_have_text("Completa las dos decisiones.")
                                page.locator("#m9-depth-first").select_option(wrong_first)
                                page.locator("#m9-depth-second").select_option(second)
                                page.locator("#m9-depth-check").click()
                                expect(page.locator("#m9-depth-result")).to_have_attribute("data-correct","false")
                                page.locator("#m9-depth-first").select_option(first)
                                page.locator("#m9-depth-second").select_option(wrong_second)
                                page.locator("#m9-depth-check").click()
                                expect(page.locator("#m9-depth-result")).to_have_attribute("data-correct","false")
                                page.locator("#m9-depth-second").select_option(second)
                                expect(page.locator("#m9-depth-result")).to_have_text("")
                                page.locator("#m9-depth-check").click()
                                expect(page.locator("#m9-depth-result")).to_have_attribute("data-correct","true")
                                for width in (320,390):
                                    page.set_viewport_size({"width":width,"height":844})
                                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                            expect(page.locator("#progress")).to_have_attribute("value","0")
                            print("MM110_F65_COMMON_BASE_DEGENERACY 3 exact cases, 9 negative checks, no credit",flush=True)
                        if n in (64,66):
                            expect(page.locator("#m9-depth")).to_be_visible()
                            fixtures = {
                                64:[("excluded","no","positive","yes"),("both","no","right","yes")],
                                66:[("both","two","closed","one"),("both","none","outside","two")],
                            }
                            for i,(first,second,wrong_first,wrong_second) in enumerate(fixtures[n]):
                                page.locator("#m9-depth-case").select_option(str(i))
                                for width in (320,390):
                                    page.set_viewport_size({"width":width,"height":844})
                                    overflow = page.evaluate("""() => ({width:innerWidth, scroll:document.documentElement.scrollWidth, fields:[...document.querySelectorAll('#m9-depth select')].map(e=>({id:e.id,right:e.getBoundingClientRect().right,left:e.getBoundingClientRect().left}))})""")
                                    self.assertLessEqual(overflow["scroll"],width, (n,i,overflow))
                                    for field in overflow["fields"]:
                                        self.assertGreaterEqual(field["left"],0,(n,i,field))
                                        self.assertLessEqual(field["right"],width,(n,i,field))
                                page.set_viewport_size({"width":390,"height":844})
                                page.locator("#m9-depth-check").click()
                                expect(page.locator("#m9-depth-result")).to_have_text("Completa las dos decisiones.")
                                page.locator("#m9-depth-first").select_option(wrong_first)
                                page.locator("#m9-depth-second").select_option(second)
                                page.locator("#m9-depth-check").click()
                                expect(page.locator("#m9-depth-result")).to_have_attribute("data-correct","false")
                                page.locator("#m9-depth-first").select_option(first)
                                page.locator("#m9-depth-second").select_option(wrong_second)
                                page.locator("#m9-depth-check").click()
                                expect(page.locator("#m9-depth-result")).to_have_attribute("data-correct","false")
                                page.locator("#m9-depth-second").select_option(second)
                                page.locator("#m9-depth-check").click()
                                expect(page.locator("#m9-depth-result")).to_have_attribute("data-correct","true")
                                expect(page.locator("#m9-depth-result")).to_contain_text("Correcto.")
                            expect(page.locator("#progress")).to_have_attribute("value","0")
                            print("MM110_M9_DEPTH",n,len(fixtures[n]),"paired decisions; negative checks",flush=True)
                            if n==66:
                                page.locator("#m9-depth-case").select_option("2")
                                expect(page.locator("#m9-depth-candidates-panel")).to_be_visible()
                                page.locator("#m9-depth-first").select_option("right")
                                page.locator("#m9-depth-second").select_option("only")
                                page.locator("#m9-depth-check").click()
                                expect(page.locator("#m9-depth-result")).to_contain_text("Completa también")
                                page.locator("#m9-depth-candidates").select_option("both")
                                for field,wrong,correct in (
                                    ("m9-depth-first","both","right"),("m9-depth-first","closed","right"),
                                    ("m9-depth-candidates","only","both"),("m9-depth-candidates","wrong","both"),
                                    ("m9-depth-second","both","only"),("m9-depth-second","wrong","only"),
                                    ("m9-depth-second","none","only")):
                                    page.locator("#"+field).select_option(wrong)
                                    page.locator("#m9-depth-check").click()
                                    expect(page.locator("#m9-depth-result")).to_have_attribute("data-correct","false")
                                    page.locator("#"+field).select_option(correct)
                                    expect(page.locator("#m9-depth-result")).to_have_text("")
                                page.locator("#m9-depth-check").click()
                                expect(page.locator("#m9-depth-result")).to_have_attribute("data-correct","true")
                                expect(page.locator("#m9-depth-result")).to_contain_text("Solo 39 es solución")
                                for width in (320,390):
                                    page.set_viewport_size({"width":width,"height":844})
                                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                                page.locator("#m9-depth-case").select_option("0")
                                expect(page.locator("#m9-depth-candidates-panel")).to_be_hidden()
                                expect(page.locator("#m9-depth-candidates")).to_have_value("")
                                expect(page.locator("#progress")).to_have_attribute("value","0")
                                print("MM110_F66_EXTRANEOUS_CANDIDATE 1 exact filtered equation, 8 negative checks, no credit",flush=True)
                        expect(page.locator("#lab-result")).not_to_have_text(before)
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                        page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                        result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                        print("M9_F"+str(n)+"_AXE",len(result["passes"]),[x["id"] for x in result["incomplete"]],[x["id"] for x in result["violations"]],flush=True)
                        assert_svg_label_contrast(self,page)
                        self.assertEqual([],result["violations"])
                        page.locator("#reset-lab").click()
                        expect(page.locator("#manipulation")).to_be_hidden()
                        page.locator("#prediction").fill("Nueva predicción")
                        page.locator("#predict").click()
                        expect(page.locator("#lab-result")).to_have_text(before)
                        if n in (64,65,66,67):
                            expect(page.locator("#m9-depth-case")).to_have_value("0")
                            expect(page.locator("#m9-depth-result")).to_have_text("")
                        page.locator("#tutor-a").click()
                        expect(page.locator("#stage")).to_contain_text("tutor")
                        a=page.evaluate("async()=>await(await fetch('/api/f"+str(n)+"/active')).json()")
                        if n in (61,63):
                            expect(page.locator("#assessment-graph")).to_be_visible()
                            self.assertEqual({"kind","base","params"},set(a["exp_log_spec"]))
                            self.assertGreaterEqual(page.locator("#assessment-marks path").count(),1)
                            self.assertFalse({"expected","correct_reason","feedback","stimulus"}&set(a))
                        else:expect(page.locator("#assessment-graph")).to_be_hidden()
                        p,z,k=values(a)
                        if n in (61,63):
                            expect(page.locator("#learner-graph")).to_be_visible()
                            expect(page.locator("#learner-graph-apply")).to_be_disabled()
                            fields=(("asym","0"),("anchor","1")) if n==61 else (("asym","2"),("root","3"))
                            page.locator("#learner-graph-direction").select_option("crece")
                            for key,value in fields:page.locator("#learner-graph-"+key).fill(value)
                            expect(page.locator("#learner-graph-status")).to_contain_text("Variación indicada: crece")
                            expect(page.locator("#learner-graph-desc")).to_contain_text("Variación indicada: crece")
                            page.locator("#solution").fill("crece|0|1" if n==61 else "crece|2|3")
                            page.locator("#learner-graph-direction").select_option("decrece")
                            expect(page.locator("#solution")).to_have_value("crece|0|1" if n==61 else "crece|2|3")
                            expect(page.locator("#learner-graph-status")).to_contain_text("Variación indicada: decrece")
                            expect(page.locator("#learner-graph-desc")).to_contain_text("Variación indicada: decrece")
                            expect(page.locator("#learner-graph-status")).to_contain_text("sin corrección")
                            page.locator("#learner-graph-direction").select_option("crece")
                            print("MM110_P185_GRAPH_TEXT F"+str(n)+" learner variation in text and SVG description; no correctness claim",flush=True)
                            target="solution"; expected="crece|0|1" if n==61 else "crece|2|3"
                            expect(page.locator("[data-learner-mark]")).to_have_count(2)
                            page.locator("#learner-graph-apply").click()
                            expect(page.locator("#"+target)).to_have_value(expected)
                            page.locator("#learner-graph-direction").select_option("decrece")
                            expect(page.locator("#"+target)).to_have_value("")
                            page.locator("#"+target).fill(expected)
                            page.locator("#learner-graph-direction").select_option("crece")
                            expect(page.locator("#"+target)).to_have_value(expected)
                            self.assertEqual(expected,p if target=="step" else z)
                            page.locator("#"+("solution" if target=="step" else "step")).fill(z if target=="step" else p)
                        else:
                            expect(page.locator("#learner-graph")).to_be_hidden()
                            fill_m9_answer(page, a, "step", p)
                            fill_m9_answer(page, a, "solution", z)
                        page.get_by_label(a["choices"][k],exact=True).check()
                        page.get_by_role("button",name="Registrar respuesta").click()
                        expect(page.locator("#feedback")).to_contain_text("Correcto.")
                        expect(page.locator("#feedback")).to_be_focused()
                        page.keyboard.press("Tab")
                        expect(page.locator("#next")).to_be_focused()
                        page.keyboard.press("Enter")
                        expect(page.locator("#status")).to_be_focused()
                        print("MM110_FOCUS_RETURN F"+str(n),flush=True)
                        expect(page.locator("#tutor-a")).to_be_visible()
                        expect(page.locator("#progress")).to_have_attribute("value","0")
                    page.goto(base+"/m9-exam")
                    expect(page.locator("#status")).to_contain_text("Completa las ocho rutas")
                    expect(page.locator("#start")).to_be_hidden()
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
