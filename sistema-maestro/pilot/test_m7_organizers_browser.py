"""M7 browser interaction and keyboard, no mastery from voluntary tutor."""
import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from mm110_svg_contrast import assert_svg_label_contrast
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"));sys.path.insert(0,str(ROOT/"tests"))
from mm110_course_http import Server
from test_mm110_m7_route import values
class M7Browser(unittest.TestCase):
    def test_p1410_contextual_transfer_mobile(self):
        from test_mm110_m7_route import answer, enter_original_f44_transfer_recovery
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
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M7","mm110-local-course-access-r1"))
                    cases=[
                        ("F44","m7-f44-t-5","quad",{"a":"-3","h":"2","k":"16"}),
                        ("F45","m7-f45-t-3","",{}),
                        ("F46","m7-f46-t-3","",{}),
                        ("F47","m7-f47-t-6","polycurve",{"a":"-2","r":"-3","m":"2","s":"5","n":"1"}),
                        ("F48","m7-f48-t-3","",{}),
                        ("F49","m7-f49-t-3","",{}),
                        ("F50","m7-f50-t-6","polycurve",{"a":"-2","z":"-4","p":"3","h":"2"}),
                        ("F51","m7-f51-t-3","",{}),
                    ]
                    for f,ident,prefix,params in cases:
                        self.assertIsNone(server.course.m7_active(u),f)
                        store=server.course.m7_stores[f]
                        for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                        if f=="F44":enter_original_f44_transfer_recovery(store,u)
                        page.goto(base+"/m7-"+f.lower());expect(page).to_have_url(base+"/m7-"+f.lower())
                        page.locator("#start").click()
                        expect(page.locator("#stage")).to_have_text("route · T")
                        expect(page.locator("#lab")).to_be_hidden()
                        expect(page.locator("#assessment-graph")).to_be_hidden()
                        a=page.evaluate("async f=>await(await fetch('/api/'+f+'/active')).json()",f.lower())
                        self.assertEqual(ident,a["id"])
                        self.assertFalse({"expected","stimulus","feedback","correct_reason","graph_spec"}&set(a))
                        expect(page.locator("#expression")).to_have_text(a["expression"])
                        p,z,k=values(a)
                        if prefix:
                            expect(page.locator("#learner-graph")).to_be_visible()
                            expect(page.locator("#"+prefix+"-apply")).to_be_disabled()
                            for key,val in params.items():page.locator("#"+prefix+"-"+key).fill(val)
                            expect(page.locator("#"+prefix+"-apply")).to_be_enabled()
                            page.locator("#"+prefix+"-apply").click()
                            expect(page.locator("#solution")).to_have_value(z)
                        else:
                            expect(page.locator("#learner-graph")).to_be_hidden()
                            page.locator("#solution").fill(z)
                        step = page.locator("#step")
                        solution = page.locator("#solution")
                        submit = page.get_by_role("button", name="Registrar respuesta")
                        page.get_by_label(a["choices"][k],exact=True).check()
                        if prefix:
                            before = store.progress(u)
                            wrong = z.removeprefix("-")
                            self.assertNotEqual(z,wrong)
                            invalid = p.rsplit("|",1)[0]+"|@@@"
                            solution.fill(wrong)
                            step.fill(invalid)
                            with page.expect_response("**/api/"+f.lower()+"/submit") as response:
                                submit.click()
                            self.assertEqual({"status":"INVALID_INPUT"},response.value.json())
                            expect(step).to_have_value(invalid)
                            expect(step).to_be_focused()
                            expect(page.locator("#lab")).to_be_hidden()
                            expect(page.locator("#learner-graph")).to_be_visible()
                            self.assertEqual(before,store.progress(u))
                            self.assertEqual(a["attempt_id"],store.start(u)["attempt_id"])
                            page.locator("#"+prefix+"-apply").click()
                            expect(solution).to_have_value(z)
                        if f=="F46":
                            before=store.progress(u)
                            solution.fill("@@@")
                            step.fill("0")
                            with page.expect_response("**/api/f46/submit") as response:
                                submit.click()
                            self.assertEqual({"status":"INVALID_INPUT"},response.value.json())
                            self.assertEqual(before,store.progress(u))
                            self.assertEqual(a,store.active(u))
                            expect(page.locator("#lab")).to_be_hidden()
                            expect(page.locator("#assessment-graph")).to_be_hidden()
                            solution.fill(z)
                        step.fill(p)
                        submit.click()
                        expect(page.locator("#feedback")).to_contain_text("Correcto.")
                        expect(page.locator("#feedback")).to_be_focused()
                        self.assertEqual("MASTERED",store.progress(u)["mastery"])
                        self.assertEqual("COMPLETE",store.progress(u)["status"])
                        page.locator("#next").click();expect(page.locator("#status")).to_be_focused()
                        print("MM110_M7_CONTEXTUAL_TRANSFER "+f,flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_f46_fractional_residue_recovery_mobile(self):
        from test_mm110_m7_route import answer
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
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M7","mm110-local-course-access-r1"))
                    # Complete real prerequisite evidence, rather than bypassing the route lock.
                    for family in ("F44","F45"):
                        prior=server.course.m7_stores[family]
                        for _ in range(5):self.assertTrue(answer(prior,u,prior.start(u))["accepted"])
                        self.assertEqual("MASTERED",prior.progress(u)["mastery"])
                    self.assertTrue(server.course.m7_ready(u,"F46"))
                    store=server.course.m7_stores["F46"]
                    for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                    page.goto(base+"/m7-f46")
                    expect(page.locator("#start")).to_be_enabled()
                    page.locator("#start").click()
                    a=page.evaluate("async()=>await(await fetch('/api/f46/active')).json()")
                    self.assertEqual("m7-f46-t-3",a["id"])
                    p,z,k=values(a)
                    page.locator("#step").fill(p);page.locator("#solution").fill("0,3/2")
                    page.get_by_label(a["choices"][k],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Revisa")
                    page.locator("#next").click();page.locator("#start").click()
                    expect(page.locator("#stage")).to_have_text("route · T")
                    a=page.evaluate("async()=>await(await fetch('/api/f46/active')).json()")
                    self.assertEqual("m7-f46-t-4",a["id"])
                    expect(page.locator("#expression")).to_contain_text("x=3/2")
                    self.assertFalse({"expected","stimulus","feedback","correct_reason","graph_spec"}&set(a))
                    for sel in ("#lab","#learner-graph","#assessment-graph"):
                        expect(page.locator(sel)).to_be_hidden()
                    for width in (320,390):
                        page.set_viewport_size({"width":width,"height":844})
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    p,z,k=values(a)
                    progress = store.progress(u)
                    page.locator("#step").fill("0")
                    page.locator("#solution").fill("s/noo")
                    page.get_by_label(a["choices"][k], exact=True).check()
                    with page.expect_response("**/api/f46/submit") as pending:
                        page.get_by_role("button", name="Registrar respuesta").click()
                    self.assertEqual({"status": "INVALID_INPUT"}, pending.value.json())
                    expect(page.locator("#step")).to_have_value("0")
                    expect(page.locator("#solution")).to_have_value("s/noo")
                    for selector in ("#lab", "#learner-graph", "#assessment-graph"):
                        expect(page.locator(selector)).to_be_hidden()
                    self.assertEqual(progress, store.progress(u))
                    self.assertEqual(a["attempt_id"], store.start(u)["attempt_id"])
                    page.locator("#step").fill(p);page.locator("#solution").fill(z)
                    page.get_by_label(a["choices"][k],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Correcto.")
                    expect(page.locator("#feedback")).to_be_focused()
                    self.assertEqual("MASTERED",store.progress(u)["mastery"])
                    page.locator("#next").click();expect(page.locator("#status")).to_be_focused()
                    print("MM110_F46_RESIDUE_TRANSFER exact mobile recovery, no guide",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_f45_constant_cancellation_recovery_mobile(self):
        from test_mm110_m7_route import answer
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
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M7","mm110-local-course-access-r1"))
                    # Complete real prerequisite evidence, rather than bypassing the route lock.
                    for family in ("F44",):
                        prior=server.course.m7_stores[family]
                        for _ in range(5):self.assertTrue(answer(prior,u,prior.start(u))["accepted"])
                        self.assertEqual("MASTERED",prior.progress(u)["mastery"])
                    self.assertTrue(server.course.m7_ready(u,"F45"))
                    store=server.course.m7_stores["F45"]
                    for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                    page.goto(base+"/m7-f45")
                    expect(page.locator("#start")).to_be_enabled()
                    page.locator("#start").click()
                    a=page.evaluate("async()=>await(await fetch('/api/f45/active')).json()")
                    def assert_format_retry(attempt, step, solution, reason):
                        before = store.progress(u)
                        page.locator("#step").fill(step)
                        page.locator("#solution").fill(solution)
                        page.get_by_label(attempt["choices"][reason], exact=True).check()
                        with page.expect_response("**/api/f45/submit") as pending:
                            page.get_by_role("button", name="Registrar respuesta").click()
                        self.assertEqual({"status": "INVALID_INPUT"}, pending.value.json())
                        expect(page.locator("#step")).to_have_value(step)
                        expect(page.locator("#solution")).to_have_value(solution)
                        expect(page.locator("#stage")).to_have_text("route · T")
                        for selector in ("#lab", "#learner-graph", "#assessment-graph"):
                            expect(page.locator(selector)).to_be_hidden()
                        self.assertEqual(before, store.progress(u))
                        self.assertEqual(attempt["attempt_id"], store.start(u)["attempt_id"])

                    self.assertEqual("m7-f45-t-3",a["id"])
                    p,z,k=values(a)
                    assert_format_retry(a, "7,-3", "--|@@@", k)
                    page.locator("#step").fill(p);page.locator("#solution").fill("++|1")
                    page.get_by_label(a["choices"][k],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Revisa")
                    page.locator("#next").click();page.locator("#start").click()
                    expect(page.locator("#stage")).to_have_text("route · T")
                    a=page.evaluate("async()=>await(await fetch('/api/f45/active')).json()")
                    self.assertEqual("m7-f45-t-4",a["id"])
                    expect(page.locator("#expression")).to_contain_text("discrepancia")
                    self.assertFalse({"expected","stimulus","feedback","correct_reason","graph_spec"}&set(a))
                    for sel in ("#lab","#learner-graph","#assessment-graph"):
                        expect(page.locator(sel)).to_be_hidden()
                    for width in (320,390):
                        page.set_viewport_size({"width":width,"height":844})
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    p,z,k=values(a)
                    assert_format_retry(a, "2", "-@@@", k)
                    page.locator("#step").fill(p);page.locator("#solution").fill(z)
                    page.get_by_label(a["choices"][k],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Correcto.")
                    expect(page.locator("#feedback")).to_be_focused()
                    self.assertEqual("MASTERED",store.progress(u)["mastery"])
                    page.locator("#next").click();expect(page.locator("#status")).to_be_focused()
                    print("MM110_F45_CONSTANT_TRANSFER exact mobile recovery, no guide",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_f51_disconnected_area_recovery_mobile(self):
        from test_mm110_m7_route import answer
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
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M7","mm110-local-course-access-r1"))
                    # Complete real prerequisite evidence, rather than bypassing the route lock.
                    for family in ("F44","F45","F46","F47","F48","F49","F50"):
                        prior=server.course.m7_stores[family]
                        for _ in range(5):self.assertTrue(answer(prior,u,prior.start(u))["accepted"])
                        self.assertEqual("MASTERED",prior.progress(u)["mastery"])
                    self.assertTrue(server.course.m7_ready(u,"F51"))
                    store=server.course.m7_stores["F51"]
                    for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                    page.goto(base+"/m7-f51")
                    expect(page.locator("#start")).to_be_enabled()
                    page.locator("#start").click()
                    a=page.evaluate("async()=>await(await fetch('/api/f51/active')).json()")
                    self.assertEqual("m7-f51-t-3",a["id"])
                    p,z,k=values(a)
                    page.locator("#step").fill(p);page.locator("#solution").fill("12,12")
                    page.get_by_label(a["choices"][k],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Revisa")
                    page.locator("#next").click();page.locator("#start").click()
                    expect(page.locator("#stage")).to_have_text("route · T")
                    a=page.evaluate("async()=>await(await fetch('/api/f51/active')).json()")
                    self.assertEqual("m7-f51-t-1",a["id"])
                    p,z,k=values(a)
                    page.locator("#step").fill(p);page.locator("#solution").fill("7,49")
                    page.get_by_label(a["choices"][k],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Revisa")
                    page.locator("#next").click();page.locator("#start").click()
                    expect(page.locator("#stage")).to_have_text("route · T")
                    a=page.evaluate("async()=>await(await fetch(\x27/api/f51/active\x27)).json()")
                    self.assertEqual("m7-f51-t-4",a["id"])
                    expect(page.locator("#choices")).not_to_contain_text("ancho 11 m")
                    expect(page.locator("#expression")).to_contain_text("restricciones de construcción")
                    self.assertFalse({"expected","stimulus","feedback","correct_reason","graph_spec"}&set(a))
                    for sel in ("#lab","#learner-graph","#assessment-graph"):
                        expect(page.locator(sel)).to_be_hidden()
                    for width in (320,390):
                        page.set_viewport_size({"width":width,"height":844})
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    p,z,k=values(a)
                    before = store.progress(u)
                    page.locator("#step").fill("0|@@@|m|m2")
                    page.locator("#solution").fill(z)
                    page.get_by_label(a["choices"][k],exact=True).check()
                    with page.expect_response("**/api/f51/submit") as response:
                        page.get_by_role("button",name="Registrar respuesta").click()
                    self.assertEqual({"status": "INVALID_INPUT"}, response.value.json())
                    self.assertEqual(before, store.progress(u))
                    self.assertEqual(a["attempt_id"], store.start(u)["attempt_id"])
                    expect(page.locator("#lab")).to_be_hidden()
                    page.locator("#step").fill(p);page.locator("#solution").fill(z)
                    page.get_by_label(a["choices"][k],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Correcto.")
                    expect(page.locator("#feedback")).to_be_focused()
                    self.assertEqual("MASTERED",store.progress(u)["mastery"])
                    page.locator("#next").click();expect(page.locator("#status")).to_be_focused()
                    print("MM110_F51_DISCONNECTED_AREA_TRANSFER exact mobile recovery, no guide",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_f48_two_holes_recovery_mobile(self):
        from test_mm110_m7_route import answer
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
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M7","mm110-local-course-access-r1"))
                    # Complete real prerequisite evidence, rather than bypassing the route lock.
                    for family in ("F44","F45","F46","F47"):
                        prior=server.course.m7_stores[family]
                        for _ in range(5):self.assertTrue(answer(prior,u,prior.start(u))["accepted"])
                        self.assertEqual("MASTERED",prior.progress(u)["mastery"])
                    self.assertTrue(server.course.m7_ready(u,"F48"))
                    store=server.course.m7_stores["F48"]
                    for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                    page.goto(base+"/m7-f48")
                    expect(page.locator("#start")).to_be_enabled()
                    page.locator("#start").click()
                    a=page.evaluate("async()=>await(await fetch('/api/f48/active')).json()")
                    self.assertEqual("m7-f48-t-3",a["id"])
                    p,z,k=values(a)
                    page.locator("#step").fill(p);page.locator("#solution").fill("7,1|-2|-5|-35/4")
                    page.get_by_label(a["choices"][k],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Revisa")
                    page.locator("#next").click();page.locator("#start").click()
                    expect(page.locator("#stage")).to_have_text("route · T")
                    a=page.evaluate("async()=>await(await fetch('/api/f48/active')).json()")
                    self.assertEqual("m7-f48-t-4",a["id"])
                    expect(page.locator("#expression")).to_contain_text("calibración")
                    self.assertFalse({"expected","stimulus","feedback","correct_reason","graph_spec"}&set(a))
                    for sel in ("#lab","#learner-graph","#assessment-graph"):
                        expect(page.locator(sel)).to_be_hidden()
                    for width in (320,390):
                        page.set_viewport_size({"width":width,"height":844})
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    p,z,k=values(a)
                    before = store.progress(u)
                    page.locator("#step").fill("R")
                    page.locator("#solution").fill("0,-18;4,-50/7|-3|-6,9|@@@")
                    page.get_by_label(a["choices"][k],exact=True).check()
                    with page.expect_response("**/api/f48/submit") as response:
                        page.get_by_role("button",name="Registrar respuesta").click()
                    self.assertEqual({"status": "INVALID_INPUT"}, response.value.json())
                    self.assertEqual(before, store.progress(u))
                    self.assertEqual(a["attempt_id"], store.start(u)["attempt_id"])
                    expect(page.locator("#lab")).to_be_hidden()
                    page.locator("#step").fill(p);page.locator("#solution").fill(z)
                    page.get_by_label(a["choices"][k],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Correcto.")
                    expect(page.locator("#feedback")).to_be_focused()
                    self.assertEqual("MASTERED",store.progress(u)["mastery"])
                    page.locator("#next").click();expect(page.locator("#status")).to_be_focused()
                    print("MM110_F48_TWO_HOLES_MOBILE exact mobile recovery, no guide",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_f49_mixed_poles_recovery_mobile(self):
        from test_mm110_m7_route import answer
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
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M7","mm110-local-course-access-r1"))
                    # Complete real prerequisite evidence, rather than bypassing the route lock.
                    for family in ("F44","F45","F46","F47","F48"):
                        prior=server.course.m7_stores[family]
                        for _ in range(5):self.assertTrue(answer(prior,u,prior.start(u))["accepted"])
                        self.assertEqual("MASTERED",prior.progress(u)["mastery"])
                    self.assertTrue(server.course.m7_ready(u,"F49"))
                    store=server.course.m7_stores["F49"]
                    for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                    page.goto(base+"/m7-f49")
                    expect(page.locator("#start")).to_be_enabled()
                    page.locator("#start").click()
                    a=page.evaluate("async()=>await(await fetch('/api/f49/active')).json()")
                    self.assertEqual("m7-f49-t-3",a["id"])
                    p,z,k=values(a)
                    page.locator("#step").fill(p);page.locator("#solution").fill("3*x-13|-3:+-")
                    page.get_by_label(a["choices"][k],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Revisa")
                    page.locator("#next").click();page.locator("#start").click()
                    expect(page.locator("#stage")).to_have_text("route · T")
                    a=page.evaluate("async()=>await(await fetch('/api/f49/active')).json()")
                    self.assertEqual("m7-f49-t-1",a["id"])
                    p,z,k=values(a)
                    page.locator("#step").fill(p);page.locator("#solution").fill("x^2+x+1|1:-+")
                    page.get_by_label(a["choices"][k],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Revisa")
                    page.locator("#next").click();page.locator("#start").click()
                    expect(page.locator("#stage")).to_have_text("route · T")
                    a=page.evaluate("async()=>await(await fetch(\x27/api/f49/active\x27)).json()")
                    self.assertEqual("m7-f49-t-4",a["id"])
                    expect(page.locator("#expression")).to_contain_text("numerador ORIGINAL")
                    self.assertFalse({"expected","stimulus","feedback","correct_reason","graph_spec"}&set(a))
                    for sel in ("#lab","#learner-graph","#assessment-graph"):
                        expect(page.locator(sel)).to_be_hidden()
                    for width in (320,390):
                        page.set_viewport_size({"width":width,"height":844})
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    p,z,k=values(a)
                    before = store.progress(u)
                    page.locator("#step").fill("0|0")
                    page.locator("#solution").fill("2|-5:??;2:++")
                    page.get_by_label(a["choices"][k],exact=True).check()
                    with page.expect_response("**/api/f49/submit") as response:
                        page.get_by_role("button",name="Registrar respuesta").click()
                    self.assertEqual({"status": "INVALID_INPUT"}, response.value.json())
                    self.assertEqual(before, store.progress(u))
                    self.assertEqual(a["attempt_id"], store.start(u)["attempt_id"])
                    expect(page.locator("#lab")).to_be_hidden()
                    page.locator("#step").fill(p);page.locator("#solution").fill(z)
                    page.get_by_label(a["choices"][k],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Correcto.")
                    expect(page.locator("#feedback")).to_be_focused()
                    self.assertEqual("MASTERED",store.progress(u)["mastery"])
                    page.locator("#next").click();expect(page.locator("#status")).to_be_focused()
                    print("MM110_F49_MIXED_POLES_MOBILE exact mobile recovery, no guide",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_f50_crossing_recovery_mobile(self):
        from test_mm110_m7_route import answer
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
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M7","mm110-local-course-access-r1"))
                    # Complete real prerequisite evidence, rather than bypassing the route lock.
                    for family in ("F44","F45","F46","F47","F48","F49"):
                        prior=server.course.m7_stores[family]
                        for _ in range(5):self.assertTrue(answer(prior,u,prior.start(u))["accepted"])
                        self.assertEqual("MASTERED",prior.progress(u)["mastery"])
                    self.assertTrue(server.course.m7_ready(u,"F50"))
                    store=server.course.m7_stores["F50"]
                    for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                    page.goto(base+"/m7-f50")
                    expect(page.locator("#start")).to_be_enabled()
                    page.locator("#start").click()
                    a=page.evaluate("async()=>await(await fetch('/api/f50/active')).json()")
                    self.assertEqual("m7-f50-t-6",a["id"])
                    p,z,k=values(a)
                    page.locator("#step").fill(p);page.locator("#solution").fill("2,-4,3,2")
                    page.get_by_label(a["choices"][k],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Revisa")
                    page.locator("#next").click();page.locator("#start").click()
                    expect(page.locator("#stage")).to_have_text("route · T")
                    a=page.evaluate("async()=>await(await fetch('/api/f50/active')).json()")
                    self.assertEqual("m7-f50-t-4",a["id"])
                    p,z,k=values(a)
                    page.locator("#step").fill(p);page.locator("#solution").fill("2,-3,1,5")
                    page.get_by_label(a["choices"][k],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Revisa")
                    page.locator("#next").click();page.locator("#start").click()
                    expect(page.locator("#stage")).to_have_text("route · T")
                    a=page.evaluate("async()=>await(await fetch(\x27/api/f50/active\x27)).json()")
                    self.assertEqual("m7-f50-t-7",a["id"])
                    expect(page.locator("#expression")).to_contain_text("coincidencias admisibles")
                    self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
                    expect(page.locator("#assessment-graph")).to_be_visible()
                    for sel in ("#lab","#learner-graph"):
                        expect(page.locator(sel)).to_be_hidden()
                    for width in (320,390):
                        page.set_viewport_size({"width":width,"height":844})
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    p,z,k=values(a)
                    before = store.progress(u)
                    page.locator("#step").fill("0|-x^3+15*x^2-56*x")
                    page.locator("#solution").fill("@@@")
                    page.get_by_label(a["choices"][k],exact=True).check()
                    with page.expect_response("**/api/f50/submit") as response:
                        page.get_by_role("button",name="Registrar respuesta").click()
                    self.assertEqual({"status": "INVALID_INPUT"}, response.value.json())
                    expect(page.locator("#solution")).to_have_value("@@@")
                    expect(page.locator("#lab")).to_be_hidden()
                    expect(page.locator("#assessment-graph")).to_be_visible()
                    self.assertEqual(before, store.progress(u))
                    self.assertEqual(a["attempt_id"], store.start(u)["attempt_id"])
                    page.locator("#step").fill(p);page.locator("#solution").fill(z)
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Correcto.")
                    expect(page.locator("#feedback")).to_be_focused()
                    self.assertEqual("MASTERED",store.progress(u)["mastery"])
                    page.locator("#next").click();expect(page.locator("#status")).to_be_focused()
                    print("MM110_F50_CROSSING_MOBILE exact mobile recovery, no guide",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_f44_retries_unreadable_range_without_new_help(self):
        from test_mm110_m7_route import answer
        from test_mm110_m5_route import complete as complete_m5
        from test_mm110_m6_route import answer as answer_m6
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
                                   (learner, "M7", "mm110-local-course-access-r1"))
                    # Seed actual prerequisite mastery: module access alone must not
                    # bypass M5/M6 evidence required by the M7 family route.
                    complete_m5(server.course.m5_stores, learner)
                    for prerequisite in server.course.m6_stores.values():
                        for _ in range(5):
                            self.assertTrue(answer_m6(prerequisite, learner,
                                                      prerequisite.start(learner))["accepted"])
                    self.assertTrue(server.course.m7_ready(learner, "F44"))
                    store = server.course.m7_stores["F44"]
                    for _ in range(2):
                        self.assertTrue(answer(store, learner, store.start(learner))["accepted"])

                    def recover(item, stage, step, malformed):
                        page.goto(base + "/m7-f44")
                        expect(page.locator("#start")).to_be_visible()
                        expect(page.locator("#start")).to_be_enabled()
                        with page.expect_response("**/api/f44/start") as started:
                            page.locator("#start").click()
                        self.assertTrue(started.value.ok, started.value.status)
                        expect(page.locator("#stage")).to_have_text("route · " + stage)
                        a = store.active(learner)
                        self.assertIsNotNone(a, "Successful start must persist the attempt")
                        self.assertEqual(started.value.json(), a)
                        self.assertEqual((item, stage), (a["id"], a["stage"]))
                        self.assertFalse({"expected", "correct_reason", "feedback"} & set(a))
                        correct_step, solution, reason = values(a)
                        before = store.progress(learner)
                        page.locator("#step").fill(step)
                        page.locator("#solution").fill(malformed)
                        page.get_by_label(a["choices"][reason], exact=True).check()
                        with page.expect_response("**/api/f44/submit") as pending:
                            page.get_by_role("button", name="Registrar respuesta").click()
                        self.assertEqual({"status": "INVALID_INPUT"}, pending.value.json())
                        expect(page.locator("#feedback")).to_contain_text("Verifica el formato exacto.")
                        expect(page.locator("#step")).to_have_value(step)
                        expect(page.locator("#solution")).to_have_value(malformed)
                        expect(page.locator("#lab")).to_be_hidden()
                        expect(page.locator("#assessment-graph")).to_be_hidden()
                        self.assertEqual(before, store.progress(learner))
                        self.assertEqual(a, store.active(learner))
                        page.locator("#step").fill(correct_step)
                        page.locator("#solution").fill(solution)
                        page.get_by_role("button", name="Registrar respuesta").click()
                        expect(page.locator("#feedback")).to_contain_text("Correcto.")
                        page.locator("#next").click()
                        expect(page.locator("#controls")).to_be_visible()
                        expect(page.locator("#start")).to_be_enabled()

                    recover("m7-f44-c1-1", "C1", "-2*x^2+8*x-5", "2,3|2|@@@")
                    for item in ("m7-f44-c2-1", "m7-f44-c2-2"):
                        previous = store.start(learner)
                        self.assertEqual(item, previous["id"])
                        step, solution, reason = values(previous)
                        self.assertFalse(store.submit(learner, previous["attempt_id"],
                                                       solution, (reason + 1) % 3, step)["accepted"])
                    recover("m7-f44-c2-3", "C2", "0,0", "[0,@@@]")
                    self.assertEqual("T", store.progress(learner)["stage"])
                    browser.close()
            finally:
                server.shutdown()
                thread.join(timeout=5)

    def test_f44_bounded_range_transfer_mobile_without_help(self):
        from test_mm110_m7_route import answer
        with tempfile.TemporaryDirectory() as tmp, Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port)
                    page.goto(base)
                    expect(page.locator("#status")).to_have_text("Sesión local compartida entre módulos.")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    learner=server.course.m2.learner_for_token(token)
                    with server.course.m1.connect() as db:
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",
                                   (learner,"M7","mm110-local-course-access-r1"))
                    store=server.course.m7_stores["F44"]
                    for _ in range(4):
                        self.assertTrue(answer(store,learner,store.start(learner))["accepted"])
                    page.goto(base+"/m7-f44")
                    expect(page.locator("#start")).to_be_visible()
                    expect(page.locator("#start")).to_be_enabled()
                    with page.expect_response("**/api/f44/start") as started:
                        page.locator("#start").click()
                    self.assertTrue(started.value.ok,started.value.status)
                    expect(page.locator("#stage")).to_have_text("route · T")
                    a=store.active(learner)
                    self.assertIsNotNone(a)
                    self.assertEqual(started.value.json(),a)
                    self.assertEqual("m7-f44-t-6",a["id"])
                    self.assertFalse({"expected","stimulus","correct_reason","feedback","graph_spec"} & set(a))
                    expect(page.locator("#expression")).to_contain_text("1≤t<6")
                    expect(page.locator("#expression")).not_to_contain_text("25")
                    expect(page.locator("#choices")).not_to_contain_text("25")
                    for selector in ("#lab","#learner-graph","#assessment-graph"):
                        expect(page.locator(selector)).to_be_hidden()
                    page.reload()
                    expect(page.locator("#stage")).to_have_text("route · T")
                    self.assertEqual(a,store.active(learner))
                    p,z,k=values(a)
                    before=store.progress(learner)
                    page.locator("#step").fill("0,0")
                    page.locator("#solution").fill("[7,@@@]")
                    page.get_by_label(a["choices"][k],exact=True).check()
                    submit=page.get_by_role("button",name="Registrar respuesta")
                    with page.expect_response("**/api/f44/submit") as invalid:
                        submit.click()
                    self.assertEqual({"status":"INVALID_INPUT"},invalid.value.json())
                    expect(page.locator("#feedback")).to_contain_text("Verifica el formato exacto.")
                    self.assertEqual(before,store.progress(learner))
                    self.assertEqual(a,store.active(learner))
                    for selector in ("#lab","#learner-graph","#assessment-graph"):
                        expect(page.locator(selector)).to_be_hidden()
                    page.locator("#step").fill(p)
                    page.locator("#solution").fill(z)
                    with page.expect_response("**/api/f44/submit") as assessed:
                        submit.click()
                    result=assessed.value.json()
                    self.assertTrue(result["accepted"] and result["eligible_evidence"])
                    self.assertFalse(result["assisted"])
                    expect(page.locator("#feedback")).to_contain_text("Correcto.")
                    self.assertEqual("MASTERED",store.progress(learner)["mastery"])
                    self.assertEqual(3,store.progress(learner)["exam_available"])
                    browser.close()
            finally:
                server.shutdown();thread.join(timeout=5)

    def test_autonomous_quadratic_mobile(self):
        from test_mm110_m7_route import answer
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port)
                    page.goto(base)
                    expect(page.locator("#m7-state")).to_contain_text("Ruta bloqueada")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    u=server.course.m2.learner_for_token(token)
                    with server.course.m1.connect() as db:
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M7","mm110-local-course-access-r1"))
                    store=server.course.m7_stores["F44"]
                    for _ in range(5):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                    while True:
                        a=store.start(u,"coverage")
                        if a["operation"]=="construct_quadratic":break
                        self.assertTrue(answer(store,u,a)["coverage_evidence"])
                    page.goto(base+"/m7-f44")
                    expect(page.locator("#stage")).to_contain_text("coverage")
                    expect(page.locator("#lab")).to_be_hidden()
                    expect(page.locator("#assessment-graph")).to_be_hidden()
                    expect(page.locator("#quad-apply")).to_be_disabled()
                    for key,val in (("a","0"),("h","2"),("k","3")):page.locator("#quad-"+key).fill(val)
                    expect(page.locator("#quad-apply")).to_be_disabled()
                    page.locator("#solution").fill("4,2,3")
                    page.locator("#quad-a").fill("4")
                    expect(page.locator("#solution")).to_have_value("4,2,3")
                    expect(page.locator("[data-quad-curve]")).to_have_count(1)
                    page.locator("#quad-apply").click()
                    expect(page.locator("#solution")).to_have_value("4,2,3")
                    page.locator("#quad-a").fill("5")
                    expect(page.locator("#solution")).to_have_value("")
                    page.locator("#solution").fill("4,2,3")
                    page.locator("#quad-a").fill("4")
                    expect(page.locator("#solution")).to_have_value("4,2,3")
                    page.locator("#step").fill("R|[3,inf)")
                    page.get_by_label(a["choices"][values(a)[2]],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Revisa tu respuesta.")
                    page.locator("#next").click()
                    page.locator("#coverage-start").click()
                    a=page.evaluate("async()=>await(await fetch('/api/f44/active')).json()")
                    self.assertEqual("m7-f44-c2-graph-2",a["id"])
                    expect(page.locator("#quad-a")).to_have_value("")
                    for key,val in (("a","-1/2"),("h","-3"),("k","5")):page.locator("#quad-"+key).fill(val)
                    expect(page.locator("[data-quad-curve]")).to_have_count(1)
                    page.locator("#quad-apply").click()
                    expect(page.locator("#solution")).to_have_value("-1/2,-3,5")
                    page.locator("#step").fill("R|(-inf,5]")
                    page.get_by_label(a["choices"][values(a)[2]],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Correcto.")
                    self.assertIn("construccion_cuadratica",store.progress(u)["coverage"]["observed"])
                    self.assertEqual(5,store.progress(u)["completed"])
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_poly_rational_graph_mobile(self):
        from test_mm110_m7_route import answer,values
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port);page.goto(base)
                    expect(page.locator("#m7-state")).to_contain_text("Ruta bloqueada")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    u=server.course.m2.learner_for_token(token)
                    with server.course.m1.connect() as db:db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M7","mm110-local-course-access-r1"))
                    for f in ("F46","F47","F49","F50"):
                        store=server.course.m7_stores[f]
                        for _ in range(5):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                    for f,skill,params,proof in [
                        ("F47","construccion_polinomica",{"a":"-2","r":"-4","m":"1","s":"2","n":"2"},"+-|(-inf,-4)|(-4,2) union (2,inf)"),
                        ("F50","construccion_racional",{"a":"3","z":"4","p":"2","h":"-1"},"(-inf,-1) union (-1,2) union (2,inf)|5|+-|(-inf,-1) union (-1,2) union (4,inf)|(2,4)")]:
                        s=server.course.m7_stores[f];a=s.start(u,"coverage",skill=skill)
                        page.goto(base+"/m7-"+f.lower())
                        expect(page.locator("#stage")).to_contain_text("coverage")
                        expect(page.locator("#assessment-graph")).to_be_hidden()
                        expect(page.locator("#lab")).to_be_hidden()
                        expect(page.locator("#polycurve-apply")).to_be_disabled()
                        for key,val in params.items():page.locator("#polycurve-"+key).fill(val)
                        expect(page.locator("#polycurve-apply")).to_be_enabled()
                        expect(page.locator("#polycurve-apply")).to_have_attribute("data-learner-invalid","false")
                        page.locator("#solution").fill(",".join(params.values()))
                        page.locator("#polycurve-a").fill("0")
                        expect(page.locator("#solution")).to_have_value(",".join(params.values()))
                        expect(page.locator("#polycurve-apply")).to_be_disabled()
                        expect(page.locator("#polycurve-apply")).to_have_attribute("data-learner-invalid","true")
                        page.locator("#polycurve-a").fill(params["a"])
                        expect(page.locator("#polycurve-apply")).to_be_enabled()
                        self.assertGreater(page.locator("#learner-graph svg path").count(),0)
                        if f=="F50":
                            expect(page.locator('#learner-graph svg circle[fill="#fff"]')).to_have_count(1)
                            self.assertGreaterEqual(page.locator("#learner-graph svg path").count(),2)
                        page.locator("#polycurve-apply").click()
                        expect(page.locator("#solution")).to_have_value(",".join(params.values()))
                        page.locator("#polycurve-a").fill("0")
                        expect(page.locator("#solution")).to_have_value("")
                        page.locator("#solution").fill(",".join(params.values()))
                        page.locator("#polycurve-a").fill(params["a"])
                        expect(page.locator("#solution")).to_have_value(",".join(params.values()))
                        print("MM110_P186_GRAPH_INPUT "+f+" manual preserved; stale import cleared",flush=True)
                        page.locator("#step").fill(proof)
                        page.get_by_label(a["choices"][values(a)[2]],exact=True).check()
                        page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                        result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                        self.assertEqual([],result["violations"])
                        page.get_by_role("button",name="Registrar respuesta").click()
                        expect(page.locator("#feedback")).to_contain_text("Correcto.")
                        self.assertIn(skill,s.progress(u)["coverage"]["observed"])
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_p08_mandatory_graph_transfer_across_m7_m9_mobile(self):
        from test_mm110_m7_route import answer as a7
        from test_mm110_m8_route import answer as a8,values as v8
        from test_mm110_m9_route import answer as a9,values as v9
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
                        for mod in ("M7","M8","M9"):
                            db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,mod,"mm110-local-course-access-r1"))
                    modules={7:(server.course.m7_stores,a7,values),8:(server.course.m8_stores,a8,v8),9:(server.course.m9_stores,a9,v9)}
                    for mod,f in ((7,"F46"),(7,"F49"),(8,"F55"),(9,"F60"),(9,"F62")):
                        stores,answer,_=modules[mod];store=stores[f]
                        for _ in range(5):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                    cases=[
                        (7,"F44","quad",{"a":"3","h":"-3","k":"-7"},"R|[-7,inf)","m7-f44-t-3"),
                        (7,"F47","polycurve",{"a":"3","r":"-6","m":"2","s":"1","n":"1"},"-+|(1,inf)|(-inf,-6) union (-6,1)","m7-f47-t-4"),
                        (7,"F50","polycurve",{"a":"2","z":"-3","p":"5","h":"1"},"(-inf,1) union (1,5) union (5,inf)|-2|-+|(-inf,-3) union (5,inf)|(-3,1) union (1,5)","m7-f50-t-4"),
                        (8,"F56","piece",[("-3","1","-1","3","closed","closed"),("5","-2","11","-5","open","closed")],"[-3,-1] union (5,11]|[-5,-2) union [1,3]","m8-f56-t-3"),
                        (9,"F61","curve",{"base":"2/5","scale":"-5","k":"7"},"R|(-inf,7)","m9-f61-t-3"),
                        (9,"F63","curve",{"base":"3","scale":"-8","side":"1","h":"-4","k":"2"},"(-4,inf)|R","m9-f63-t-3"),
                    ]
                    for mod,f,prefix,params,proof,ident in cases:
                        with self.subTest(family=f):
                            stores,answer,read_values=modules[mod];store=stores[f]
                            for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                            if mod==7:
                                # Preserve the original mandatory-graph proof as a recovery path.
                                first=store.start(u)
                                contextual={"F44":("m7-f44-t-5","3,2,16"),"F47":("m7-f47-t-6","2,-3,2,5,1"),"F50":("m7-f50-t-6","2,-4,3,2")}
                                if f=="F44":
                                    self.assertEqual("m7-f44-t-6",first["id"])
                                    p,z,k=read_values(first)
                                    bad=store.submit(u,first["attempt_id"],"[7,25]",k,p)
                                    self.assertEqual("ASSESSED",bad["status"])
                                    self.assertFalse(bad["accepted"]);self.assertFalse(bad["eligible_evidence"])
                                    first=store.start(u)
                                expected_id,wrong=contextual[f];self.assertEqual(expected_id,first["id"])
                                p,z,k=read_values(first)
                                bad=store.submit(u,first["attempt_id"],wrong,k,p)
                                self.assertFalse(bad["accepted"]);self.assertFalse(bad["eligible_evidence"])
                            if mod==8:
                                first=store.start(u);self.assertEqual("m8-f56-t-5",first["id"])
                                p,z,k=read_values(first)
                                wrong="-5,2,-1,4,closed,closed;1,6,1,6,closed,closed;5,-1,14,-4,closed,closed"
                                bad=store.submit(u,first["attempt_id"],wrong,k,p)
                                self.assertFalse(bad["accepted"]);self.assertFalse(bad["eligible_evidence"])
                            if mod==9:
                                first=store.start(u)
                                contextual={"F61":("m9-f61-t-5","3,12,-9"),"F63":("m9-f63-t-5","4,9,-1,6,7")}
                                expected_id,wrong=contextual[f];self.assertEqual(expected_id,first["id"])
                                p,z,k=read_values(first)
                                bad=store.submit(u,first["attempt_id"],wrong,k,p)
                                self.assertFalse(bad["accepted"]);self.assertFalse(bad["eligible_evidence"])
                            a=store.start(u);self.assertEqual(ident,a["id"])
                            page.goto(base+"/m"+str(mod)+"-"+f.lower())
                            expect(page).to_have_url(base+"/m"+str(mod)+"-"+f.lower())
                            expect(page.locator("#stage")).to_have_text("route · T")
                            expect(page.locator("#lab")).to_be_hidden()
                            expect(page.locator("#learner-graph")).to_be_visible()
                            expect(page.locator("#"+prefix+"-apply")).to_be_disabled()
                            if prefix=="piece":
                                expect(page.locator("#assessment-graph")).to_be_visible()
                                page.locator("#piece-count").select_option("2")
                                for i,row in enumerate(params):
                                    for key,val in zip(("x1","y1","x2","y2","lc","hc"),row):
                                        control=page.locator("#piece-"+str(i)+"-"+key)
                                        if key in ("lc","hc"):control.select_option(val)
                                        else:control.fill(val)
                            else:
                                expect(page.locator("#assessment-graph")).to_be_hidden()
                                for key,val in params.items():page.locator("#"+prefix+"-"+key).fill(val)
                            expect(page.locator("#"+prefix+"-apply")).to_be_enabled()
                            page.locator("#"+prefix+"-apply").click()
                            _,z,reason=read_values(a)
                            expect(page.locator("#solution")).to_have_value(z)
                            page.locator("#step").fill(proof)
                            page.get_by_label(a["choices"][reason],exact=True).check()
                            page.get_by_role("button",name="Registrar respuesta").click()
                            expect(page.locator("#feedback")).to_contain_text("Correcto.")
                            self.assertEqual("MASTERED",store.progress(u)["mastery"])
                            self.assertEqual("COMPLETE",store.progress(u)["status"])
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_eight_organizers_and_tutor(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port)
                    page.goto(base)
                    expect(page.locator("#m7-state")).to_contain_text("Ruta bloqueada")
                    for n in range(44,52):
                        page.goto(base+"/m7-f"+str(n))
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
                        if n==44:
                            page.locator("#u").select_option("-1")
                            expect(page.locator("#lab-result")).to_contain_text("(−∞,-2]")
                            expect(page.locator("#marks circle")).to_have_count(3)
                        elif n==45:
                            page.locator("#v").select_option("-1")
                        elif n==46:
                            page.locator("#v").focus();page.keyboard.press("Home")
                            expect(page.locator("#lab-result")).to_contain_text("cruza")
                            expect(page.locator("#rational-search")).to_be_visible()
                            page.locator("#candidate-check").click()
                            expect(page.locator("#candidate-status")).to_contain_text("Elige un candidato")
                            expected={"-6":"-468","-3":"-42","-2":"0","-3/2":"9","-1":"12","-1/2":"21/2","1/2":"0","1":"-6","3/2":"-21/2","2":"-12","3":"0","6":"264"}
                            for candidate,residue in expected.items():
                                page.locator("#candidate").select_option(candidate)
                                page.locator("#candidate-check").click()
                                row=page.locator('#candidate-rows tr[data-candidate="'+candidate+'"]')
                                expect(row.locator("td").nth(1)).to_have_text(residue)
                                expect(row).to_have_attribute("data-root","true" if residue=="0" else "false")
                            expect(page.locator("#candidate-summary")).to_have_attribute("data-complete","true")
                            expect(page.locator("#candidate-rows tr[data-root=true]")).to_have_count(3)
                            page.locator("#candidate-check").click()
                            expect(page.locator("#candidate-rows tr")).to_have_count(12)
                            page.locator("#candidate-reset").click()
                            expect(page.locator("#candidate-rows tr")).to_have_count(0)
                            print("MM110_F46_RATIONAL_SEARCH 12 exact residues 3 roots",flush=True)
                            expect(page.locator("#candidate-build")).to_be_visible()
                            for case,candidates,roots,proof in (
                                ("0","0,-1,1,-1/2,2/4,-1/4,1/4","0,1/2,-1/2","all"),
                                ("1","-1,1,-1/3,1/3,-1/9,1/9","1/3","repeat"),
                                ("2","-1,1,-7,7,-1/3,1/3,-7/3,7/3","vacío","irrational"),
                                ("3","-1,1,-5,5,-1/2,1/2,-5/2,5/2","vacío","none"),
                                ("4","-1,1,-3,3,-5,5,-15,15,-1/2,1/2,-3/2,3/2,-5/2,5/2,-15/2,15/2","3/2","mixed")):
                                page.locator("#candidate-case").select_option(case)
                                page.locator("#candidate-list").fill("1")
                                page.locator("#candidate-list-check").click()
                                expect(page.locator("#candidate-list-status")).to_contain_text("Revisa")
                                expect(page.locator("#candidate-root-panel")).to_be_hidden()
                                if case=="4":
                                    page.locator("#candidate-list").fill(candidates.rsplit(",",1)[0])
                                    page.locator("#candidate-list-check").click()
                                    expect(page.locator("#candidate-root-panel")).to_be_hidden()
                                page.locator("#candidate-list").fill(candidates)
                                page.locator("#candidate-list-check").click()
                                expect(page.locator("#candidate-root-panel")).to_be_visible()
                                page.locator("#candidate-roots").fill("999")
                                page.locator("#candidate-roots-check").click()
                                expect(page.locator("#candidate-proof-panel")).to_be_hidden()
                                page.locator("#candidate-roots").fill(roots)
                                page.locator("#candidate-roots-check").click()
                                expect(page.locator("#candidate-proof-panel")).to_be_visible()
                                if case=="4":
                                    expect(page.locator("#candidate-quotient-panel")).to_be_visible()
                                    page.locator("#candidate-proof").select_option(proof)
                                    for wrong in ("plus","scaled","linear"):
                                        page.locator("#candidate-quotient").select_option(wrong)
                                        page.locator("#candidate-proof-check").click()
                                        expect(page.locator("#candidate-proof-status")).to_contain_text("Revisa")
                                    page.locator("#candidate-quotient").select_option("minus")
                                else:
                                    expect(page.locator("#candidate-quotient-panel")).to_be_hidden()
                                page.locator("#candidate-proof").select_option("none" if proof!="none" else "irrational")
                                page.locator("#candidate-proof-check").click()
                                expect(page.locator("#candidate-proof-status")).to_contain_text("Revisa")
                                page.locator("#candidate-proof").select_option(proof)
                                page.locator("#candidate-proof-check").click()
                                expect(page.locator("#candidate-proof-status")).to_contain_text("Correcto")
                                page.locator("#candidate-list").fill("")
                                expect(page.locator("#candidate-proof-panel")).to_be_hidden()
                                if case=="3":
                                    expect(page.locator("#progress")).to_have_attribute("value","0")
                                    print("MM110_F46_COMPLETE_SEARCH 4 constructed candidate sets, 12 negative checks, no credit",flush=True)
                            expect(page.locator("#progress")).to_have_attribute("value","0")
                            expect(page.locator("#candidate-quotient-panel")).to_be_hidden()
                            expect(page.locator("#candidate-quotient")).to_have_value("")
                            print("MM110_F46_MIXED_ROOTS 1 exact factorization, 7 negative checks, no credit",flush=True)
                        elif n==47:
                            page.locator("#k").select_option("-1")
                        elif n==48:
                            expect(page.locator('#marks circle[fill="#fff"]')).to_have_count(1)
                            page.locator("#k").focus();page.keyboard.press("End")
                            expect(page.locator('#marks circle[fill="#fff"]')).to_have_count(0)
                            expect(page.locator("#lab-result")).to_contain_text("es polo")
                        elif n==49:
                            page.locator("#sign").select_option("-1")
                            expect(page.locator("#lab-result")).to_contain_text("+∞ / −∞")
                            page.locator("#slope").select_option("1")
                            expect(page.locator("#representation-values")).to_contain_text("oblicua")
                        elif n==50:
                            expect(page.locator("#marks path")).to_have_count(3)
                            page.locator("#v").focus();page.keyboard.press("Home")
                            page.keyboard.press("ArrowRight")
                            expect(page.locator("#lab-result")).to_contain_text("excluido")
                            expect(page.locator('#marks circle[fill="#fff"]')).to_have_count(1)
                        elif n==51:
                            page.locator("#u").focus();page.keyboard.press("Home")
                            page.locator("#lower").focus();page.keyboard.press("End")
                            page.locator("#closed").select_option("0")
                            expect(page.locator("#lab-result")).to_contain_text("No hay máximo alcanzado")
                            expect(page.locator("#representation-values")).to_contain_text("(3,4]")
                            page.locator("#u").focus();page.keyboard.press("Home")
                            for _ in range(4):page.keyboard.press("ArrowRight")
                            page.locator("#case").select_option("1")
                            expect(page.locator("#marks path")).to_have_count(0)
                            expect(page.locator("#marks circle")).to_have_count(8)
                            expect(page.locator("#lab-result")).to_contain_text("Costo medio mínimo")
                        if n in (48,49):
                            expect(page.locator("#rational-depth")).to_be_visible()
                            cases = [("hole","0"),("pole","2"),("hole","-1/13")] if n==48 else [("horizontal","7/3"),("horizontal","0"),("none","quadratic"),("oblique","2x+3")]
                            for i,(first,second) in enumerate(cases):
                                page.locator("#depth-case").select_option(str(i))
                                for width in (320,390):
                                    page.set_viewport_size({"width":width,"height":844})
                                    overflow = page.evaluate("""() => ({width:innerWidth, scroll:document.documentElement.scrollWidth, fields:[...document.querySelectorAll('#rational-depth select')].map(e=>({id:e.id,right:e.getBoundingClientRect().right,left:e.getBoundingClientRect().left}))})""")
                                    self.assertLessEqual(overflow["scroll"],width, (n,i,overflow))
                                    for field in overflow["fields"]:
                                        self.assertGreaterEqual(field["left"],0,(n,i,field))
                                        self.assertLessEqual(field["right"],width,(n,i,field))
                                page.set_viewport_size({"width":390,"height":844})
                                page.locator("#depth-check").click()
                                expect(page.locator("#depth-feedback")).to_have_text("Completa las dos decisiones.")
                                page.locator("#depth-first").select_option("zero" if n==48 else ("none" if first!="none" else "horizontal"))
                                page.locator("#depth-second").select_option(second)
                                page.locator("#depth-check").click()
                                expect(page.locator("#depth-feedback")).to_have_attribute("data-correct","false")
                                page.locator("#depth-first").select_option(first)
                                page.locator("#depth-second").select_option(("1" if second!="1" else "2") if n==48 else ("0" if second!="0" else "7/3"))
                                page.locator("#depth-check").click()
                                expect(page.locator("#depth-feedback")).to_have_attribute("data-correct","false")
                                page.locator("#depth-second").select_option(second)
                                page.locator("#depth-check").click()
                                expect(page.locator("#depth-feedback")).to_have_attribute("data-correct","true")
                                expect(page.locator("#depth-feedback")).to_contain_text("Correcto.")
                            expect(page.locator("#progress")).to_have_attribute("value","0")
                            print("MM110_M7_DEPTH",n,len(cases),"cases; wrong type and wrong proof rejected",flush=True)
                            if n==49:
                                page.locator("#depth-case").select_option("4")
                                expect(page.locator("#depth-sides")).to_be_visible()
                                page.locator("#depth-first").select_option("oblique")
                                page.locator("#depth-second").select_option("2x+1")
                                page.locator("#depth-check").click()
                                expect(page.locator("#depth-feedback")).to_contain_text("Completa los dos")
                                page.locator("#depth-left-pole").select_option("+-")
                                page.locator("#depth-right-pole").select_option("--")
                                for field,wrong,correct in (("depth-first","horizontal","oblique"),
                                    ("depth-second","2x-1","2x+1"),("depth-left-pole","-+","+-"),
                                    ("depth-left-pole","--","+-"),("depth-right-pole","++","--"),
                                    ("depth-right-pole","+-","--")):
                                    page.locator("#"+field).select_option(wrong)
                                    page.locator("#depth-check").click()
                                    expect(page.locator("#depth-feedback")).to_have_attribute("data-correct","false")
                                    page.locator("#"+field).select_option(correct)
                                    expect(page.locator("#depth-feedback")).to_have_text("")
                                page.locator("#depth-check").click()
                                expect(page.locator("#depth-feedback")).to_have_attribute("data-correct","true")
                                expect(page.locator("#depth-feedback")).to_contain_text("resto −6")
                                for width in (320,390):
                                    page.set_viewport_size({"width":width,"height":844})
                                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                                page.locator("#depth-case").select_option("0")
                                expect(page.locator("#depth-sides")).to_be_hidden()
                                expect(page.locator("#depth-left-pole")).to_have_value("")
                                expect(page.locator("#progress")).to_have_attribute("value","0")
                                print("MM110_F49_TWO_POLES 1 exact division, 7 negative checks, no credit",flush=True)
                        if n in (44,45,47,50,51):
                            expect(page.locator("#rational-depth")).to_be_visible()
                            fixtures = {
                                44:[("boundary","3","vertex","2"),("none","11","boundary","2")],
                                45:[("2","++","4","--"),("5","+-","7","-+")],
                                47:[("atleast","3","unique","1"),("unknown","2","none","0")],
                                50:[("2","9","4","none"),("3","none","0","3")],
                                51:[("5","60","5.5","60.5"),("7","11","2","77")],
                            }
                            for i,(first,second,wrong_first,wrong_second) in enumerate(fixtures[n]):
                                page.locator("#depth-case").select_option(str(i))
                                for width in (320,390):
                                    page.set_viewport_size({"width":width,"height":844})
                                    overflow = page.evaluate("""() => ({width:innerWidth, scroll:document.documentElement.scrollWidth, fields:[...document.querySelectorAll('#rational-depth select')].map(e=>({id:e.id,right:e.getBoundingClientRect().right,left:e.getBoundingClientRect().left}))})""")
                                    self.assertLessEqual(overflow["scroll"],width, (n,i,overflow))
                                    for field in overflow["fields"]:
                                        self.assertGreaterEqual(field["left"],0,(n,i,field))
                                        self.assertLessEqual(field["right"],width,(n,i,field))
                                page.set_viewport_size({"width":390,"height":844})
                                page.locator("#depth-check").click()
                                expect(page.locator("#depth-feedback")).to_have_text("Completa las dos decisiones.")
                                page.locator("#depth-first").select_option(wrong_first)
                                page.locator("#depth-second").select_option(second)
                                page.locator("#depth-check").click()
                                expect(page.locator("#depth-feedback")).to_have_attribute("data-correct","false")
                                page.locator("#depth-first").select_option(first)
                                page.locator("#depth-second").select_option(wrong_second)
                                page.locator("#depth-check").click()
                                expect(page.locator("#depth-feedback")).to_have_attribute("data-correct","false")
                                page.locator("#depth-second").select_option(second)
                                page.locator("#depth-check").click()
                                expect(page.locator("#depth-feedback")).to_have_attribute("data-correct","true")
                                expect(page.locator("#depth-feedback")).to_contain_text("Correcto.")
                            expect(page.locator("#progress")).to_have_attribute("value","0")
                            print("MM110_M7_DEPTH_EXTENSION",n,len(fixtures[n]),"paired decisions and independent negative checks",flush=True)
                        expect(page.locator("#lab-result")).not_to_have_text(before)
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                        page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                        result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                        print("M7_F"+str(n)+"_AXE",len(result["passes"]),[x["id"] for x in result["incomplete"]],[x["id"] for x in result["violations"]],flush=True)
                        assert_svg_label_contrast(self,page)
                        self.assertEqual([],result["violations"])
                        page.locator("#reset-lab").click()
                        expect(page.locator("#manipulation")).to_be_hidden()
                        page.locator("#prediction").fill("Nueva predicción")
                        page.locator("#predict").click()
                        expect(page.locator("#lab-result")).to_have_text(before)
                        if n!=46:
                            expect(page.locator("#depth-case")).to_have_value("0")
                            expect(page.locator("#depth-feedback")).to_have_text("")
                        page.locator("#tutor-a").click()
                        expect(page.locator("#stage")).to_contain_text("tutor")
                        a=page.evaluate("async()=>await(await fetch('/api/f"+str(n)+"/active')).json()")
                        if n in (47,50):
                            expect(page.locator("#assessment-graph")).to_be_visible()
                            self.assertGreaterEqual(page.locator("#assessment-marks path").count(),1)
                            self.assertEqual({"numerator","denominator","excluded","open_points"},set(a["graph_spec"]))
                            self.assertFalse({"expected","correct_reason","feedback","stimulus"}&set(a))
                        else:expect(page.locator("#assessment-graph")).to_be_hidden()
                        p,z,k=values(a)
                        if n==48:
                            expect(page.locator("#learner-graph")).to_be_visible()
                            for key,value in (("hole","vacio"),("pole","vacio"),("zero","vacio"),("intercept","fuera")):page.locator("#learner-graph-"+key).fill(value)
                            expect(page.locator("[data-learner-mark]")).to_have_count(0)
                            expect(page.locator("#learner-graph-status")).to_contain_text("Sin marcas cartesianas")
                            expect(page.locator("#learner-graph-desc")).to_contain_text("Sin hueco indicado; Sin polo indicado; Sin cero indicado; Corte vertical fuera del dominio indicado")
                            expect(page.locator("#learner-graph-status")).to_have_text(page.locator("#learner-graph-desc").text_content())
                            expect(page.locator("#learner-graph-apply")).to_be_enabled()
                            for key,value in (("hole","2,1/3"),("pole","-1"),("zero","vacio"),("intercept","1")):page.locator("#learner-graph-"+key).fill(value)
                            expect(page.locator("#learner-graph-status")).to_contain_text("Sin cero indicado")
                            expect(page.locator("#learner-graph-desc")).not_to_contain_text("Sin hueco indicado")
                            expect(page.locator('[data-learner-mark="open"]')).to_have_count(1)
                            expect(page.locator('[data-learner-mark="vertical"]')).to_have_count(1)
                            page.locator("#learner-graph-apply").click()
                            expect(page.locator("#solution")).to_have_value("2,1/3|-1|vacio|1")
                            self.assertEqual(z,"2,1/3|-1|vacio|1")
                            page.locator("#step").fill(p)
                        elif n==44:
                            expect(page.locator("#learner-graph")).to_be_visible()
                            expect(page.locator("#learner-graph-apply")).to_be_disabled()
                            for key,value in [["h","2"],["k","-3"],["axis","2"],["range","[-3,inf)"]]:page.locator("#learner-graph-"+key).fill(value)
                            expect(page.locator("#learner-graph-status")).to_contain_text("Rango indicado: [-3,inf)")
                            expect(page.locator("#learner-graph-desc")).to_contain_text("Rango indicado: [-3,inf)")
                            print("MM110_P185_GRAPH_TEXT F44 vertex and range; F48 explicit absence tested separately",flush=True)
                            target="solution"; expected="2,-3|2|[-3,inf)"
                            expect(page.locator("[data-learner-mark]")).to_have_count(2)
                            page.locator("#learner-graph-apply").click()
                            expect(page.locator("#"+target)).to_have_value(expected)
                            self.assertEqual(expected,p if target=="step" else z)
                            page.locator("#"+("solution" if target=="step" else "step")).fill(z if target=="step" else p)
                        else:
                            expect(page.locator("#learner-graph")).to_be_hidden()
                            page.locator("#step").fill(p);page.locator("#solution").fill(z)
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
                    page.goto(base+"/m7-exam")
                    expect(page.locator("#status")).to_contain_text("Completa las ocho rutas")
                    expect(page.locator("#start")).to_be_hidden()
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
