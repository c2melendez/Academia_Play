"""M8 browser interaction and keyboard, no mastery from voluntary tutor."""
import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from mm110_svg_contrast import assert_svg_label_contrast
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"));sys.path.insert(0,str(ROOT/"tests"))
from mm110_course_http import Server
from test_mm110_m8_route import values
class M8Browser(unittest.TestCase):
    def test_f56_inverse_relation_mobile(self):
        from test_mm110_m8_route import answer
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
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M8","mm110-local-course-access-r1"))
                    for n in range(52,56):
                        store=server.course.m8_stores["F"+str(n)]
                        for _ in range(5):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                    store=server.course.m8_stores["F56"]
                    for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                    for suffix in ("5","3","4"):
                        a=store.start(u)
                        self.assertEqual("m8-f56-t-"+suffix,a["id"])
                        p,z,k=values(a)
                        self.assertFalse(store.submit(u,a["attempt_id"],z,(k+1)%len(a["choices"]),p)["accepted"])
                    page.goto(base+"/m8-f56")
                    page.locator("#start").click()
                    expect(page.locator("#stage")).to_have_text("route · T")
                    a=page.evaluate("async()=>await(await fetch('/api/f56/active')).json()")
                    self.assertEqual("m8-f56-t-6",a["id"])
                    self.assertFalse({"stimulus","expected","feedback","correct_reason"}&set(a))
                    self.assertEqual(2,len(a["source_segments"]))
                    expect(page.locator("#assessment-graph")).to_be_visible()
                    expect(page.locator("#learner-graph")).to_be_visible()
                    expect(page.locator("#lab")).to_be_hidden()
                    expect(page.locator("#piece-apply")).to_be_disabled()
                    expect(page.locator("#solution")).to_have_value("")
                    page.locator("#piece-count").select_option("2")
                    for i,row in enumerate([("3","-4","7","-2","closed","closed"),("5","4","8","1","closed","open")]):
                        for key,val in zip(("x1","y1","x2","y2","lc","hc"),row):
                            control=page.locator("#piece-"+str(i)+"-"+key)
                            if key in ("lc","hc"):control.select_option(val)
                            else:control.fill(val)
                    page.locator("#piece-apply").press("Enter")
                    graph="3,-4,7,-2,closed,closed;5,4,8,1,closed,open"
                    expect(page.locator("#solution")).to_have_value(graph)
                    prefix="[3,8)|[-4,-2] union (1,4]|no|"
                    page.locator("#step").fill(prefix+"-3,@@,5")
                    page.get_by_label(a["choices"][values(a)[2]],exact=True).check()
                    submit=page.get_by_role("button",name="Registrar respuesta")
                    before=store.progress(u)
                    with page.expect_response("**/api/f56/submit") as response:submit.click()
                    self.assertEqual({"status":"INVALID_INPUT"},response.value.json())
                    expect(page.locator("#step")).to_be_focused()
                    self.assertEqual(before,store.progress(u))
                    self.assertEqual(a["attempt_id"],store.active(u)["attempt_id"])
                    expect(page.locator("#solution")).to_have_value(graph)
                    expect(page.locator("#lab")).to_be_hidden()
                    expect(page.locator("#assessment-graph")).to_be_visible()
                    page.locator("#step").fill(prefix+"-3,4,5")
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    self.assertEqual([],result["violations"])
                    submit.click()
                    expect(page.locator("#feedback")).to_contain_text("Correcto.")
                    self.assertEqual("MASTERED",store.progress(u)["mastery"])
                    self.assertEqual(3,store.progress(u)["exam_available"])
                    print("MM110_F56_DEPTH overlapping images with distinct preimages and complete inverse relation",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_p1411_contextual_transfer_mobile(self):
        from test_mm110_m8_route import answer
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
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M8","mm110-local-course-access-r1"))
                    for n in range(52,60):
                        f="F"+str(n);store=server.course.m8_stores[f]
                        self.assertIsNone(server.course.m8_active(u),f)
                        for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                        page.goto(base+"/m8-"+f.lower());expect(page).to_have_url(base+"/m8-"+f.lower())
                        page.locator("#start").click()
                        expect(page.locator("#stage")).to_have_text("route · T")
                        expect(page.locator("#lab")).to_be_hidden()
                        a=page.evaluate("async f=>await(await fetch('/api/'+f+'/active')).json()",f.lower())
                        self.assertEqual("m8-f"+str(n)+"-t-"+("5" if n==56 else "3"),a["id"])
                        self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
                        expect(page.locator("#expression")).to_have_text(a["expression"])
                        p,z,k=values(a)
                        if n==56:
                            self.assertEqual(3,len(a["source_segments"]))
                            expect(page.locator("#assessment-graph")).to_be_visible()
                            expect(page.locator("#learner-graph")).to_be_visible()
                            before = store.progress(u)
                            page.locator("#step").fill("R|R")
                            page.locator("#solution").fill("0,0,0,0,closed,@@@")
                            page.get_by_label(a["choices"][k],exact=True).check()
                            with page.expect_response("**/api/f56/submit") as response:
                                page.get_by_role("button",name="Registrar respuesta").click()
                            self.assertEqual({"status": "INVALID_INPUT"}, response.value.json())
                            self.assertEqual(before, store.progress(u))
                            self.assertEqual(a["attempt_id"], store.start(u)["attempt_id"])
                            expect(page.locator("#lab")).to_be_hidden()
                            expect(page.locator("#assessment-graph")).to_be_visible()
                            expect(page.locator("#piece-apply")).to_be_disabled()
                            page.locator("#piece-count").select_option("3")
                            for i,row in enumerate([("-5","2","-1","4","closed","closed"),("1","6","1","6","closed","closed"),("5","-1","14","-4","open","closed")]):
                                for key,val in zip(("x1","y1","x2","y2","lc","hc"),row):
                                    control=page.locator("#piece-"+str(i)+"-"+key)
                                    if key in ("lc","hc"):control.select_option(val)
                                    else:control.fill(val)
                            expect(page.locator("#piece-apply")).to_be_enabled()
                            page.locator("#piece-apply").click()
                            expect(page.locator("#solution")).to_have_value(z)
                        else:
                            expect(page.locator("#assessment-graph")).to_be_hidden()
                            expect(page.locator("#learner-graph")).to_be_hidden()
                            page.locator("#solution").fill(z)
                        page.locator("#step").fill(p)
                        page.get_by_label(a["choices"][k],exact=True).check()
                        page.get_by_role("button",name="Registrar respuesta").click()
                        expect(page.locator("#feedback")).to_contain_text("Correcto.")
                        expect(page.locator("#feedback")).to_be_focused()
                        self.assertEqual("MASTERED",store.progress(u)["mastery"])
                        self.assertEqual("COMPLETE",store.progress(u)["status"])
                        page.locator("#next").click();expect(page.locator("#status")).to_be_focused()
                        print("MM110_M8_CONTEXTUAL_TRANSFER "+f,flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_f58_wrong_branch_disconnected_image_mobile(self):
        from test_mm110_m8_route import Store, answer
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
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M8","mm110-local-course-access-r1"))
                    for n in range(52,58):
                        prior=server.course.m8_stores["F"+str(n)]
                        for _ in range(5):self.assertTrue(answer(prior,u,prior.start(u))["accepted"])
                    store=server.course.m8_stores["F58"]
                    for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                    page.goto(base+"/m8-f58")
                    for ident,wrong in (("3","si"),("5",None)):
                        expect(page.locator("#start")).to_be_enabled()
                        page.locator("#start").click()
                        expect(page.locator("#stage")).to_have_text("route · T")
                        a=page.evaluate("async()=>await(await fetch('/api/f58/active')).json()")
                        self.assertEqual("m8-f58-t-"+ident,a["id"])
                        self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
                        expect(page.locator("#lab")).to_be_hidden()
                        if wrong is None:
                            for width in (320,390):
                                page.set_viewport_size({"width":width,"height":844})
                                self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                        p,z,k=values(a)
                        page.locator("#step").fill(p)
                        page.get_by_label(a["choices"][k],exact=True).check()
                        if wrong is not None:
                            before = store.progress(u)
                            for entered_step, entered_decision in (("@@@", z), (p, "@@@")):
                                page.locator("#step").fill(entered_step)
                                page.locator("#solution").fill(entered_decision)
                                with page.expect_response("**/api/f58/submit") as response:
                                    page.get_by_role("button",name="Registrar respuesta").click()
                                self.assertEqual({"status": "INVALID_INPUT"}, response.value.json())
                                expect(page.locator("#step")).to_be_focused()
                                expect(page.locator("#step")).to_have_value(entered_step)
                                expect(page.locator("#solution")).to_have_value(entered_decision)
                                expect(page.locator("#lab")).to_be_hidden()
                                persisted = Store(Path(tmp) / "db.sqlite", "F58")
                                self.assertEqual(before, persisted.progress(u))
                                self.assertEqual(a["attempt_id"], persisted.start(u)["attempt_id"])
                            page.locator("#step").fill(p)
                        page.locator("#solution").fill(z if wrong is None else wrong)
                        page.get_by_role("button",name="Registrar respuesta").click()
                        expect(page.locator("#feedback")).to_contain_text("Correcto." if wrong is None else "Revisa")
                        if wrong is None:
                            expect(page.locator("#feedback")).to_contain_text("f(8)=3")
                            expect(page.locator("#feedback")).to_be_focused()
                        page.locator("#next").click()
                    self.assertEqual("MASTERED",store.progress(u)["mastery"])
                    expect(page.locator("#status")).to_be_focused()
                    print("MM110_F58_BRANCH_MOBILE exact domain but wrong branch; recovery verified",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_f57_quadratic_branch_format_mobile(self):
        from test_mm110_m8_route import Store, answer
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
                                   (learner, "M8", "mm110-local-course-access-r1"))
                    for family in ("F52", "F53", "F54", "F55", "F56"):
                        prerequisite = server.course.m8_stores[family]
                        for _ in range(5):
                            self.assertTrue(answer(prerequisite, learner, prerequisite.start(learner))["accepted"])
                    store = server.course.m8_stores["F57"]
                    for _ in range(4):
                        self.assertTrue(answer(store, learner, store.start(learner))["accepted"])
                    for item in ("m8-f57-t-3", "m8-f57-t-4"):
                        previous = store.start(learner)
                        self.assertEqual(item, previous["id"])
                        step, solution, reason = values(previous)
                        self.assertFalse(store.submit(learner, previous["attempt_id"],
                                                       solution, (reason + 1) % 3, step)["accepted"])
                    page.goto(base + "/m8-f57")
                    page.locator("#start").click()
                    expect(page.locator("#stage")).to_have_text("route · T")
                    a = store.active(learner)
                    self.assertEqual("m8-f57-t-2", a["id"])
                    self.assertFalse({"expected", "feedback", "correct_reason"} & set(a))
                    step, solution, reason = values(a)
                    prior = store.progress(learner)
                    malformed = "@@@|3|2|1|[2,11]"
                    page.locator("#step").fill("1,2,3")
                    page.locator("#solution").fill(malformed)
                    page.get_by_label(a["choices"][reason], exact=True).check()
                    with page.expect_response("**/api/f57/submit") as pending:
                        page.get_by_role("button", name="Registrar respuesta").click()
                    self.assertEqual({"status": "INVALID_INPUT"}, pending.value.json())
                    expect(page.locator("#solution")).to_have_value(malformed)
                    expect(page.locator("#lab")).to_be_hidden()
                    persisted = Store(Path(tmp) / "db.sqlite", "F57")
                    self.assertEqual(prior, persisted.progress(learner))
                    self.assertEqual(a, persisted.active(learner))
                    page.locator("#step").fill(step)
                    page.locator("#solution").fill(solution)
                    page.get_by_role("button", name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Correcto.")
                    self.assertEqual("MASTERED", persisted.progress(learner)["mastery"])
                    browser.close()
            finally:
                server.shutdown()
                thread.join(timeout=5)

    def test_f57_mobius_disconnected_domain_mobile(self):
        from test_mm110_m8_route import answer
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
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M8","mm110-local-course-access-r1"))
                    for n in range(52,57):
                        prior=server.course.m8_stores["F"+str(n)]
                        for _ in range(5):self.assertTrue(answer(prior,u,prior.start(u))["accepted"])
                        self.assertEqual("MASTERED",prior.progress(u)["mastery"])
                    store=server.course.m8_stores["F57"]
                    for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                    page.goto(base+"/m8-f57")
                    expect(page.locator("#start")).to_be_enabled()
                    page.locator("#start").click()
                    a=page.evaluate("async()=>await(await fetch('/api/f57/active')).json()")
                    self.assertEqual("m8-f57-t-3",a["id"])
                    p,z,k=values(a)
                    page.locator("#step").fill(p);page.locator("#solution").fill("2,7,0,5|[-17/2,13/2]")
                    page.get_by_label(a["choices"][k],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Revisa")
                    page.locator("#next").click();page.locator("#start").click()
                    expect(page.locator("#stage")).to_have_text("route · T")
                    a=page.evaluate("async()=>await(await fetch('/api/f57/active')).json()")
                    self.assertEqual("m8-f57-t-4",a["id"])
                    expect(page.locator("#expression")).to_contain_text("dos imágenes")
                    self.assertFalse({"expected","stimulus","feedback","correct_reason","source_segments"}&set(a))
                    for sel in ("#lab","#assessment-graph","#learner-graph"):
                        expect(page.locator(sel)).to_be_hidden()
                    for width in (320,390):
                        page.set_viewport_size({"width":width,"height":844})
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    p,z,k=values(a)
                    # T=(2R+5)/(R-3) decreases on each component, reversing open ends.
                    self.assertEqual(("2,5,1,-3","2,5,1,-3|(-5/2,7/6] union [23/4,14)"),(p,z))
                    before = store.progress(u)
                    page.locator("#step").fill("1,0,0,1")
                    page.locator("#solution").fill("2,5,1,-3|@@@")
                    page.get_by_label(a["choices"][k],exact=True).check()
                    with page.expect_response("**/api/f57/submit") as response:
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
                    print("MM110_F57_MOBIUS_MOBILE exact mobile recovery, no guide",flush=True)
                    print("MM110_F57_DEPTH Mobius inverse with two disjoint image intervals",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_f54_reciprocal_isolated_endpoint_mobile(self):
        from test_mm110_m8_route import answer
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
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M8","mm110-local-course-access-r1"))
                    for n in range(52,54):
                        prior=server.course.m8_stores["F"+str(n)]
                        for _ in range(5):self.assertTrue(answer(prior,u,prior.start(u))["accepted"])
                        self.assertEqual("MASTERED",prior.progress(u)["mastery"])
                    store=server.course.m8_stores["F54"]
                    for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                    page.goto(base+"/m8-f54")
                    expect(page.locator("#start")).to_be_enabled()
                    page.locator("#start").click()
                    a=page.evaluate("async()=>await(await fetch('/api/f54/active')).json()")
                    self.assertEqual("m8-f54-t-3",a["id"])
                    p,z,k=values(a)
                    page.locator("#step").fill(p);page.locator("#solution").fill("[5,6]")
                    page.get_by_label(a["choices"][k],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Revisa")
                    page.locator("#next").click();page.locator("#start").click()
                    expect(page.locator("#stage")).to_have_text("route · T")
                    a=page.evaluate("async()=>await(await fetch('/api/f54/active')).json()")
                    self.assertEqual("m8-f54-t-1",a["id"])
                    p,z,k=values(a)
                    page.locator("#step").fill(p);page.locator("#solution").fill("[-1,10]")
                    page.get_by_label(a["choices"][k],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Revisa")
                    page.locator("#next").click();page.locator("#start").click()
                    expect(page.locator("#stage")).to_have_text("route · T")
                    a=page.evaluate("async()=>await(await fetch(\x27/api/f54/active\x27)).json()")
                    self.assertEqual("m8-f54-t-4",a["id"])
                    expect(page.locator("#expression")).to_contain_text("entradas aisladas")
                    expect(page.locator("#choices")).not_to_contain_text("x=5")
                    self.assertFalse({"expected","stimulus","feedback","correct_reason","source_segments"}&set(a))
                    for sel in ("#lab","#assessment-graph","#learner-graph"):
                        expect(page.locator(sel)).to_be_hidden()
                    for width in (320,390):
                        page.set_viewport_size({"width":width,"height":844})
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    p,z,k=values(a)
                    before = store.progress(u)
                    page.locator("#step").fill("R")
                    page.locator("#solution").fill("[1,3) union [8,@@@]")
                    page.get_by_label(a["choices"][k],exact=True).check()
                    with page.expect_response("**/api/f54/submit") as response:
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
                    print("MM110_F54_RECIPROCAL_MOBILE exact mobile recovery, no guide",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_f55_mobius_injectivity_mobile(self):
        from test_mm110_m8_route import answer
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
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M8","mm110-local-course-access-r1"))
                    for n in range(52,55):
                        prior=server.course.m8_stores["F"+str(n)]
                        for _ in range(5):self.assertTrue(answer(prior,u,prior.start(u))["accepted"])
                        self.assertEqual("MASTERED",prior.progress(u)["mastery"])
                    store=server.course.m8_stores["F55"]
                    for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                    page.goto(base+"/m8-f55")
                    expect(page.locator("#start")).to_be_enabled()
                    page.locator("#start").click()
                    a=page.evaluate("async()=>await(await fetch('/api/f55/active')).json()")
                    self.assertEqual("m8-f55-t-3",a["id"])
                    p,z,k=values(a)
                    before = store.progress(u)
                    for selector in ("#lab", "#assessment-graph", "#learner-graph"):
                        expect(page.locator(selector)).to_be_hidden()
                    page.locator("#step").fill(p);page.locator("#solution").fill("@@@")
                    page.get_by_label(a["choices"][k],exact=True).check()
                    with page.expect_response("**/api/f55/submit") as malformed:
                        page.get_by_role("button",name="Registrar respuesta").click()
                    self.assertEqual({"status": "INVALID_INPUT"}, malformed.value.json())
                    expect(page.locator("#feedback")).to_contain_text("Verifica el formato exacto")
                    expect(page.locator("#solution")).to_have_value("@@@")
                    expect(page.locator("#step")).to_be_focused()
                    self.assertEqual(before, store.progress(u))
                    self.assertEqual(a["attempt_id"], store.start(u)["attempt_id"])
                    page.locator("#solution").fill("no")
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Revisa")
                    page.locator("#next").click();page.locator("#start").click()
                    expect(page.locator("#stage")).to_have_text("route · T")
                    a=page.evaluate("async()=>await(await fetch('/api/f55/active')).json()")
                    self.assertEqual("m8-f55-t-1",a["id"])
                    p,z,k=values(a)
                    page.locator("#step").fill(p);page.locator("#solution").fill("si")
                    page.get_by_label(a["choices"][k],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Revisa")
                    page.locator("#next").click();page.locator("#start").click()
                    expect(page.locator("#stage")).to_have_text("route · T")
                    a=page.evaluate("async()=>await(await fetch(\x27/api/f55/active\x27)).json()")
                    self.assertEqual("m8-f55-t-4",a["id"])
                    expect(page.locator("#expression")).to_contain_text("entrada única")
                    self.assertFalse({"expected","stimulus","feedback","correct_reason","source_segments"}&set(a))
                    for sel in ("#lab","#assessment-graph","#learner-graph"):
                        expect(page.locator(sel)).to_be_hidden()
                    for width in (320,390):
                        page.set_viewport_size({"width":width,"height":844})
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    p,z,k=values(a)
                    step = page.locator("#step")
                    feedback = page.locator("#feedback")
                    submit = page.get_by_role("button", name="Registrar respuesta")
                    page.locator("#solution").fill(z)
                    page.get_by_label(a["choices"][k],exact=True).check()
                    before = store.progress(u)
                    for entry, status, message in (
                        ("@@@", "INVALID_INPUT", "Verifica el formato exacto. Puedes editar tu respuesta."),
                        ("1000000001", "RETRY", "La comprobación no concluyó. Puedes volver a intentar."),
                    ):
                        step.fill(entry)
                        with page.expect_response("**/api/f55/submit") as response:
                            submit.click()
                        self.assertEqual({"status": status}, response.value.json())
                        expect(feedback).to_have_text(message)
                        expect(step).to_have_value(entry)
                        expect(step).to_be_focused()
                        expect(page.locator("#lab")).to_be_hidden()
                        self.assertEqual(before, store.progress(u))
                        self.assertEqual(a["attempt_id"], store.start(u)["attempt_id"])
                    step.fill(p)
                    submit.click()
                    expect(feedback).to_contain_text("Correcto.")
                    expect(page.locator("#feedback")).to_be_focused()
                    self.assertEqual("MASTERED",store.progress(u)["mastery"])
                    page.locator("#next").click();expect(page.locator("#status")).to_be_focused()
                    print("MM110_F55_MOBIUS_MOBILE exact mobile recovery, no guide",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_f52_f53_composition_recovery_mobile(self):
        from test_mm110_m8_route import Store, answer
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
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M8","mm110-local-course-access-r1"))
                    for family,wrong1,wrong2,phrase in (
                        ("F52","4,0","25,25","entrada inicial"),
                        ("F53","(3*x-2)^2+5|[1,4]","4*x^2+8*x+2","dominio discontinuo")):
                        f=family.lower();store=server.course.m8_stores[family]
                        for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                        page.goto(base+"/m8-"+f)
                        expect(page.locator("#start")).to_be_enabled()
                        for n,wrong in (("3",wrong1),("1",wrong2),("4",None)):
                            page.locator("#start").click()
                            expect(page.locator("#stage")).to_have_text("route · T")
                            a=page.evaluate("async f=>await(await fetch('/api/'+f+'/active')).json()",f)
                            self.assertEqual("m8-"+f+"-t-"+n,a["id"])
                            self.assertFalse({"expected","stimulus","feedback","correct_reason","source_segments"}&set(a))
                            p,z,k=values(a)
                            if wrong is None:
                                expect(page.locator("#expression")).to_contain_text(phrase)
                                if family == "F53":
                                    before = store.progress(u)
                                    page.locator("#step").fill("x|x|R|[-1,1) union (3,5]")
                                    page.locator("#solution").fill("x|@@@")
                                    page.get_by_label(a["choices"][k],exact=True).check()
                                    with page.expect_response("**/api/f53/submit") as response:
                                        page.get_by_role("button",name="Registrar respuesta").click()
                                    self.assertEqual({"status": "INVALID_INPUT"}, response.value.json())
                                    self.assertEqual(before, store.progress(u))
                                    self.assertEqual(a["attempt_id"], store.start(u)["attempt_id"])
                                for sel in ("#lab","#assessment-graph","#learner-graph"):
                                    expect(page.locator(sel)).to_be_hidden()
                                for width in (320,390):
                                    page.set_viewport_size({"width":width,"height":844})
                                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                                if family=="F53":p="x^2+3|(5-2*x)^2|R|[-1,1) union (3,5]"
                                if family=="F52":
                                    # g(-3) is absent but g(f(-3)) = g(6) = -2.
                                    self.assertEqual(("fuera,6","fuera,-2"),(p,z))
                                else:
                                    self.assertEqual("(5-2*x)^4+3|[-1,1) union (3,5]",z)
                            page.locator("#step").fill(p);page.locator("#solution").fill(z if wrong is None else wrong)
                            page.get_by_label(a["choices"][k],exact=True).check()
                            if family == "F52" and n in ("3", "1"):
                                before = store.progress(u)
                                malformed = "4,@@@" if n == "3" else "25,@@@"
                                if n == "1":
                                    page.locator("#step").fill("0,0")
                                page.locator("#solution").fill(malformed)
                                with page.expect_response("**/api/f52/submit") as response:
                                    page.get_by_role("button",name="Registrar respuesta").click()
                                self.assertEqual({"status": "INVALID_INPUT"}, response.value.json())
                                expect(page.locator("#solution")).to_have_value(malformed)
                                expect(page.locator("#lab")).to_be_hidden()
                                persisted = Store(Path(tmp) / "db.sqlite", "F52")
                                self.assertEqual(before, persisted.progress(u))
                                self.assertEqual(a["attempt_id"], persisted.start(u)["attempt_id"])
                                page.locator("#step").fill(p)
                                page.locator("#solution").fill(wrong)
                            page.get_by_role("button",name="Registrar respuesta").click()
                            expect(page.locator("#feedback")).to_contain_text("Correcto." if wrong is None else "Revisa")
                            page.locator("#next").click()
                        self.assertEqual("MASTERED",store.progress(u)["mastery"])
                        expect(page.locator("#status")).to_be_focused()
                        print("MM110_COMPOSITION_MOBILE "+family+" exact mobile recovery, no guide",flush=True)
                        if family=="F52":
                            print("MM110_F52_DEPTH missing inner input versus defined reverse composition",flush=True)
                        if family=="F53":
                            print("MM110_F53_DEPTH nontrivial decomposition on disconnected input domain",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_inverse_full_graph_mobile(self):
        from test_mm110_m8_route import answer
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port);page.goto(base)
                    expect(page.locator("#m8-state")).to_contain_text("Ruta bloqueada")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    u=server.course.m2.learner_for_token(token)
                    with server.course.m1.connect() as db:db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M8","mm110-local-course-access-r1"))
                    store=server.course.m8_stores["F56"]
                    for _ in range(5):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                    a=store.start(u,"coverage",skill="inversa_grafica")
                    page.goto(base+"/m8-f56")
                    expect(page.locator("#stage")).to_contain_text("coverage")
                    expect(page.locator("#assessment-graph")).to_be_visible()
                    expect(page.locator("#learner-graph")).to_be_visible()
                    expect(page.locator("#piece-apply")).to_be_disabled()
                    expect(page.locator("#lab")).to_be_hidden()
                    page.locator("#solution").fill("-5,-3,-1,-1,closed,open;2,2,4,0,closed,closed")
                    page.locator("#piece-count").select_option("2")
                    expect(page.locator("#solution")).to_have_value("-5,-3,-1,-1,closed,open;2,2,4,0,closed,closed")
                    for i,row in enumerate([("-5","-3","-1","-1","closed","open"),("2","2","4","0","closed","closed")]):
                        for key,val in zip(("x1","y1","x2","y2","lc","hc"),row):
                            control=page.locator("#piece-"+str(i)+"-"+key)
                            if key in ("lc","hc"):control.select_option(val)
                            else:control.fill(val)
                    expect(page.locator("[data-piece-segment]")).to_have_count(2)
                    page.locator("#piece-apply").click()
                    imported=page.locator("#solution").input_value()
                    page.locator("#piece-count").select_option("3")
                    expect(page.locator("#solution")).to_have_value("")
                    page.locator("#solution").fill(imported)
                    page.locator("#piece-count").select_option("2")
                    expect(page.locator("#solution")).to_have_value(imported)
                    print("MM110_P186_GRAPH_INPUT F56 piece count; manual preserved; stale import cleared",flush=True)
                    page.locator("#step").fill("[-5,-1) union [2,4]|[-3,-1) union [0,2]")
                    page.get_by_label(a["choices"][values(a)[2]],exact=True).check()
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    self.assertEqual([],result["violations"])
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Correcto.")
                    self.assertIn("inversa_grafica",store.progress(u)["coverage"]["observed"])
                    self.assertEqual(5,store.progress(u)["completed"])
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_f59_physical_filter_transfer_mobile(self):
        from test_mm110_m8_route import Store, answer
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
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M8","mm110-local-course-access-r1"))
                    for n in range(52,59):
                        prior=server.course.m8_stores["F"+str(n)]
                        for _ in range(5):self.assertTrue(answer(prior,u,prior.start(u))["accepted"])
                    store=server.course.m8_stores["F59"]
                    for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                    page.goto(base+"/m8-f59")
                    for ident,wrong in (("3","[6,6]"),("1","0"),("4",None)):
                        expect(page.locator("#start")).to_be_enabled()
                        page.locator("#start").click()
                        expect(page.locator("#stage")).to_have_text("route · T")
                        a=page.evaluate("async()=>await(await fetch('/api/f59/active')).json()")
                        self.assertEqual("m8-f59-t-"+ident,a["id"])
                        self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
                        expect(page.locator("#lab")).to_be_hidden()
                        if wrong is None:
                            for width in (320,390):
                                page.set_viewport_size({"width":width,"height":844})
                                self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                        p,z,k=values(a)
                        if wrong is None:
                            # Roots 3 and 5; only 3 lies in the sampling windows.
                            self.assertEqual(("2*(x-4)^2+5|[7,37]|s|m","[3,3]"),(p,z))
                        page.locator("#step").fill(p)
                        page.get_by_label(a["choices"][k],exact=True).check()
                        if ident in ("1","3"):
                            before = store.progress(u)
                            if ident=="3":
                                page.locator("#step").fill("0|[12,30]|m|m2")
                            page.locator("#solution").fill("@@@")
                            with page.expect_response("**/api/f59/submit") as response:
                                page.get_by_role("button",name="Registrar respuesta").click()
                            self.assertEqual({"status": "INVALID_INPUT"}, response.value.json())
                            expect(page.locator("#solution")).to_have_value("@@@")
                            expect(page.locator("#lab")).to_be_hidden()
                            persisted = Store(Path(tmp) / "db.sqlite", "F59")
                            self.assertEqual(before, persisted.progress(u))
                            self.assertEqual(a["attempt_id"], persisted.start(u)["attempt_id"])
                            page.locator("#step").fill(p)
                        page.locator("#solution").fill(z if wrong is None else wrong)
                        page.get_by_role("button",name="Registrar respuesta").click()
                        expect(page.locator("#feedback")).to_contain_text("Correcto." if wrong is None else "Revisa")
                        if wrong is None:
                            expect(page.locator("#feedback")).to_contain_text("excluye 5")
                            expect(page.locator("#feedback")).to_be_focused()
                        page.locator("#next").click()
                    self.assertEqual("MASTERED",store.progress(u)["mastery"])
                    expect(page.locator("#status")).to_be_focused()
                    print("MM110_F59_PHYSICAL_FILTER_MOBILE unique preimage; recovery verified",flush=True)
                    print("MM110_F59_DEPTH unique admissible time after discarding excluded endpoint",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_f59_quadratic_sensor_recovery_mobile(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    page.goto("http://127.0.0.1:"+str(server.server_port)+"/m8-f59")
                    expect(page.locator("#tutor-a")).to_be_visible()
                    expect(page.locator("#start")).to_be_hidden()
                    page.locator("#prediction").fill("Dos tiempos pueden dar la misma lectura.")
                    page.locator("#predict").click()
                    page.locator("#case").select_option("2")
                    expect(page.locator("#lab-result")).to_have_text("Dos entradas admisibles: 4 y 8 s")
                    expect(page.locator("#marks circle")).to_have_count(2)
                    expect(page.locator("#representation-values tr").filter(has_text="Imagen")).to_contain_text("[4,22] m²")
                    expect(page.locator("#representation-values tr").filter(has_text="¿Inyectiva en todo")).to_contain_text("no")
                    page.locator("#case").select_option("3")
                    expect(page.locator("#lab-result")).to_have_text("Una entrada admisible: 8 s")
                    expect(page.locator("#marks circle")).to_have_count(1)
                    expect(page.locator("#representation-values tr").filter(has_text="Candidatos algebraicos")).to_contain_text("4, 8 s")
                    page.locator("#case").select_option("4")
                    expect(page.locator("#lab-result")).to_have_text("Una entrada admisible: 4 s")
                    page.locator("#case").select_option("2")
                    page.locator("#reading").focus();page.keyboard.press("Home")
                    expect(page.locator("#lab-result")).to_have_text("Ninguna entrada admisible")
                    expect(page.locator("#marks circle")).to_have_count(0)
                    for _ in range(4):page.keyboard.press("ArrowRight")
                    expect(page.locator("#lab-result")).to_have_text("Una entrada admisible: 6 s")
                    expect(page.locator("#representation-values tr").filter(has_text="¿Inyectiva en todo")).to_contain_text("no")
                    page.keyboard.press("End")
                    expect(page.locator("#lab-result")).to_have_text("Ninguna entrada admisible")
                    expect(page.locator("#marks circle")).to_have_count(0)
                    for width in (390,320):
                        page.set_viewport_size({"width":width,"height":844})
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"),width)
                    page.set_viewport_size({"width":390,"height":844})
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    self.assertEqual([],result["violations"])
                    expect(page.locator("#progress")).to_have_attribute("value","0")
                    page.locator("#reset-lab").click()
                    expect(page.locator("#manipulation")).to_be_hidden()
                    expect(page.locator("#case")).to_have_value("0")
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
                    expect(page.locator("#m8-state")).to_contain_text("Ruta bloqueada")
                    for n in range(52,60):
                        page.goto(base+"/m8-f"+str(n))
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
                        if n==52:
                            page.locator("#order").select_option("1")
                            expect(page.locator("#lab-result")).to_contain_text("resultado 25")
                            page.locator("#limited").select_option("1")
                            expect(page.locator("#lab-result")).to_contain_text("fuera del dominio")
                        elif n==53:
                            page.locator("#u").focus();page.keyboard.press("End")
                            expect(page.locator("#representation-values")).to_contain_text("9x²")
                            expect(page.locator("#representation-values")).to_contain_text("Descomposición alternativa")
                        elif n==54:
                            expect(page.locator("#lab-result")).to_contain_text("bloqueado")
                            expect(page.locator('#marks circle[data-boundary="excluded"]')).to_have_count(1)
                            expect(page.locator('#marks circle[data-boundary="threshold"][fill="#174c7c"]')).to_have_count(2)
                            page.locator("#v").focus();page.keyboard.press("Home")
                            page.keyboard.press("ArrowRight");page.keyboard.press("ArrowRight")
                            expect(page.locator('#marks circle[data-boundary="excluded"]')).to_have_count(0)
                            expect(page.locator('#marks circle[data-boundary="threshold"][fill="#fff"]')).to_have_count(1)
                            expect(page.locator("#representation-values")).to_contain_text("(0,∞)")
                            page.keyboard.press("Home")
                            expect(page.locator("#lab-result")).to_contain_text("admitido")
                            expect(page.locator("#representation-values")).to_contain_text("ninguna")
                            expect(page.locator('#marks circle[data-boundary="excluded"]')).to_have_count(0)
                            expect(page.locator('#marks circle[data-boundary="threshold"][fill="#174c7c"]')).to_have_count(2)
                        elif n==55:
                            expect(page.locator("#marks circle")).to_have_count(2)
                            vertex = page.locator("#u")
                            for key, left_y, right_y in (("Home", 4, 16), ("End", 16, 4)):
                                vertex.press(key)
                                endpoints = page.locator("#marks path").evaluate("""path => {
                                    const start = path.getPointAtLength(0);
                                    const end = path.getPointAtLength(path.getTotalLength());
                                    return [start.x, start.y, end.x, end.y];
                                }""")
                                expected = [160 - 300/17, 130 - 100*left_y/17,
                                            160 + 300/17, 130 - 100*right_y/17]
                                for observed, coordinate in zip(endpoints, expected):
                                    self.assertAlmostEqual(coordinate, observed, delta=0.02)
                                expect(page.locator("#representation-values")).to_contain_text("[-3,3]")
                            page.locator("#case").select_option("1")
                            expect(page.locator("#marks circle")).to_have_count(1)
                            expect(page.locator("#lab-result")).to_contain_text("rama restringida inyectiva")
                        elif n==56:
                            expect(page.locator("#marks path")).to_have_count(2)
                            page.locator("#k").focus();page.keyboard.press("Home")
                            expect(page.locator("#lab-result")).to_contain_text("(-2,-3) ↔ (-3,-2)")
                        elif n==57:
                            page.locator("#case").select_option("1")
                            expect(page.locator("#lab-result")).to_contain_text("inversa 1−")
                            page.locator("#kind").select_option("2")
                            expect(page.locator("#representation-values")).to_contain_text("R sin")
                        elif n==58:
                            expect(page.locator("#representation-values tr").filter(has_text="g(f(x))")).to_contain_text("3")
                            expect(page.locator("#representation-values tr").filter(has_text="f(g(y))")).to_contain_text("7")
                            page.locator("#y").focus();page.keyboard.press("ArrowLeft")
                            expect(page.locator("#representation-values tr").filter(has_text="f(g(y))")).to_contain_text("6")
                            expect(page.locator("#representation-values tr").filter(has_text="g(f(x))")).to_contain_text("3")
                            page.locator("#case").select_option("1")
                            expect(page.locator("#lab-result")).to_contain_text("Falla dominio")
                            expect(page.locator("#representation-values")).to_contain_text("fuera")
                            expect(page.locator("#inverse-depth")).to_be_visible()
                            for case,rg,gf,fg,boundary,decision,why in (
                                ("0","[2,18]","-2","11","indefinida","yes","both"),
                                ("1","[2,18]","4","indefinida","indefinida","no","branch"),
                                ("2","[1,10]","indefinida","7","indefinida","no","cut"),
                                ("3","[1,9)","3","1","indefinida","yes","both"),
                                ("4","(5,inf) ∪ (-inf,5)","3","4","indefinida","yes","both")):
                                page.locator("#inverse-case").select_option(case)
                                page.locator("#inverse-range").fill("[-99,99]")
                                page.locator("#inverse-range-check").click()
                                expect(page.locator("#inverse-range-status")).to_contain_text("Revisa")
                                expect(page.locator("#inverse-roundtrip")).to_be_hidden()
                                if case=="4":
                                    for wrong in ("R","(-inf,5] union (5,inf)","(5,inf)"):
                                        page.locator("#inverse-range").fill(wrong)
                                        page.locator("#inverse-range-check").click()
                                        expect(page.locator("#inverse-roundtrip")).to_be_hidden()
                                page.locator("#inverse-range").fill(rg)
                                page.locator("#inverse-range-check").click()
                                expect(page.locator("#inverse-roundtrip")).to_be_visible()
                                for field,value in (("gf",gf),("fg",fg),("boundary",boundary)):
                                    page.locator("#inverse-"+field).fill(value)
                                for field,value in (("gf",gf),("fg",fg),("boundary",boundary)):
                                    page.locator("#inverse-"+field).fill("999")
                                    page.locator("#inverse-roundtrip-check").click()
                                    expect(page.locator("#inverse-roundtrip-status")).to_contain_text("Revisa")
                                    expect(page.locator("#inverse-proof")).to_be_hidden()
                                    page.locator("#inverse-"+field).fill(value)
                                page.locator("#inverse-roundtrip-check").click()
                                expect(page.locator("#inverse-proof")).to_be_visible()
                                page.locator("#inverse-decision").select_option(decision)
                                if case=="4":
                                    expect(page.locator("#inverse-symbolic-panel")).to_be_visible()
                                    page.locator("#inverse-why").select_option(why)
                                    for wrong in ("one","swap"):
                                        page.locator("#inverse-symbolic").select_option(wrong)
                                        page.locator("#inverse-proof-check").click()
                                        expect(page.locator("#inverse-result")).to_contain_text("Revisa")
                                    page.locator("#inverse-symbolic").select_option("identity")
                                else:
                                    expect(page.locator("#inverse-symbolic-panel")).to_be_hidden()
                                page.locator("#inverse-why").select_option("sample")
                                page.locator("#inverse-proof-check").click()
                                expect(page.locator("#inverse-result")).to_contain_text("Revisa")
                                page.locator("#inverse-why").select_option(why)
                                page.locator("#inverse-proof-check").click()
                                expect(page.locator("#inverse-result")).to_contain_text("Correcto")
                                for width in (320,390):
                                    page.set_viewport_size({"width":width,"height":844})
                                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"),(case,width))
                                page.locator("#inverse-range").fill("")
                                expect(page.locator("#inverse-proof")).to_be_hidden()
                                if case=="3":
                                    expect(page.locator("#progress")).to_have_attribute("value","0")
                                    print("MM110_F58_DEPTH 4 exact inverse-domain cases; 20 negative checks; no credit",flush=True)
                            expect(page.locator("#progress")).to_have_attribute("value","0")
                            expect(page.locator("#inverse-symbolic-panel")).to_be_hidden()
                            expect(page.locator("#inverse-symbolic")).to_have_value("")
                            print("MM110_F58_MOBIUS_EXCLUSIONS 1 inverse pair, 10 negative checks, no credit",flush=True)
                        elif n==59:
                            page.locator("#u").focus();page.keyboard.press("ArrowRight")
                            page.locator("#case").select_option("1")
                            expect(page.locator("#lab-result")).to_contain_text("fuera")
                        if n in (54,55):
                            expect(page.locator("#m8-depth")).to_be_visible()
                            fixtures = {
                                54:[("correct","no","swapped"),("correct","no","closed")],
                                55:[("disjoint","yes","overlap"),("overlap","no","disjoint")],
                            }
                            for i,(first,second,wrong) in enumerate(fixtures[n]):
                                page.locator("#m8-depth-case").select_option(str(i))
                                for width in (320,390):
                                    page.set_viewport_size({"width":width,"height":844})
                                    overflow = page.evaluate("""() => ({width:innerWidth, scroll:document.documentElement.scrollWidth, fields:[...document.querySelectorAll('#m8-depth select')].map(e=>({id:e.id,right:e.getBoundingClientRect().right,left:e.getBoundingClientRect().left}))})""")
                                    self.assertLessEqual(overflow["scroll"],width, (n,i,overflow))
                                    for field in overflow["fields"]:
                                        self.assertGreaterEqual(field["left"],0,(n,i,field))
                                        self.assertLessEqual(field["right"],width,(n,i,field))
                                page.set_viewport_size({"width":390,"height":844})
                                page.locator("#m8-depth-check").click()
                                expect(page.locator("#m8-depth-result")).to_have_text("Completa las dos decisiones.")
                                page.locator("#m8-depth-first").select_option(wrong)
                                page.locator("#m8-depth-second").select_option(second)
                                page.locator("#m8-depth-check").click()
                                expect(page.locator("#m8-depth-result")).to_have_attribute("data-correct","false")
                                page.locator("#m8-depth-first").select_option(first)
                                page.locator("#m8-depth-second").select_option("yes" if second=="no" else "no")
                                page.locator("#m8-depth-check").click()
                                expect(page.locator("#m8-depth-result")).to_have_attribute("data-correct","false")
                                page.locator("#m8-depth-second").select_option(second)
                                page.locator("#m8-depth-check").click()
                                expect(page.locator("#m8-depth-result")).to_have_attribute("data-correct","true")
                                expect(page.locator("#m8-depth-result")).to_contain_text("Correcto.")
                            expect(page.locator("#progress")).to_have_attribute("value","0")
                            print("MM110_M8_DEPTH",n,len(fixtures[n]),"paired decisions; negative checks",flush=True)
                            if n==54:
                                page.locator("#m8-depth-case").select_option("2")
                                expect(page.locator("#m8-depth-preimage-panel")).to_be_visible()
                                page.locator("#m8-depth-first").select_option("empty")
                                page.locator("#m8-depth-second").select_option("no")
                                page.locator("#m8-depth-check").click()
                                expect(page.locator("#m8-depth-result")).to_contain_text("Completa primero la preimagen")
                                for wrong in ("sign","open","raw"):
                                    page.locator("#m8-depth-preimage").select_option(wrong)
                                    page.locator("#m8-depth-check").click()
                                    expect(page.locator("#m8-depth-result")).to_have_attribute("data-correct","false")
                                page.locator("#m8-depth-preimage").select_option("exact")
                                for wrong in ("preonly","raw"):
                                    page.locator("#m8-depth-first").select_option(wrong)
                                    page.locator("#m8-depth-check").click()
                                    expect(page.locator("#m8-depth-result")).to_have_attribute("data-correct","false")
                                page.locator("#m8-depth-first").select_option("empty")
                                page.locator("#m8-depth-second").select_option("yes")
                                page.locator("#m8-depth-check").click()
                                expect(page.locator("#m8-depth-result")).to_have_attribute("data-correct","false")
                                page.locator("#m8-depth-second").select_option("no")
                                expect(page.locator("#m8-depth-result")).to_have_text("")
                                page.locator("#m8-depth-check").click()
                                expect(page.locator("#m8-depth-result")).to_have_attribute("data-correct","true")
                                expect(page.locator("#m8-depth-result")).to_contain_text("dominio compuesto es vacío")
                                for width in (320,390):
                                    page.set_viewport_size({"width":width,"height":844})
                                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                                page.locator("#m8-depth-case").select_option("0")
                                expect(page.locator("#m8-depth-preimage-panel")).to_be_hidden()
                                expect(page.locator("#m8-depth-preimage")).to_have_value("")
                                expect(page.locator("#progress")).to_have_attribute("value","0")
                                print("MM110_F54_EMPTY_RECIPROCAL 1 exact preimage intersection, 7 negative checks, no credit",flush=True)
                        expect(page.locator("#lab-result")).not_to_have_text(before)
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                        page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                        result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                        print("M8_F"+str(n)+"_AXE",len(result["passes"]),[x["id"] for x in result["incomplete"]],[x["id"] for x in result["violations"]],flush=True)
                        assert_svg_label_contrast(self,page)
                        self.assertEqual([],result["violations"])
                        page.locator("#reset-lab").click()
                        expect(page.locator("#manipulation")).to_be_hidden()
                        page.locator("#prediction").fill("Nueva predicción")
                        page.locator("#predict").click()
                        expect(page.locator("#lab-result")).to_have_text(before)
                        if n in (54,55):
                            expect(page.locator("#m8-depth-case")).to_have_value("0")
                            expect(page.locator("#m8-depth-result")).to_have_text("")
                        if n==58:
                            expect(page.locator("#inverse-case")).to_have_value("0")
                            expect(page.locator("#inverse-range")).to_have_value("")
                            expect(page.locator("#inverse-roundtrip")).to_be_hidden()
                        page.locator("#tutor-a").click()
                        expect(page.locator("#stage")).to_contain_text("tutor")
                        a=page.evaluate("async()=>await(await fetch('/api/f"+str(n)+"/active')).json()")
                        if n==56:
                            expect(page.locator("#assessment-graph")).to_be_visible()
                            self.assertEqual(len(a["point_spec"]),page.locator("#assessment-marks circle").count())
                            self.assertTrue(all(len(p)==2 for p in a["point_spec"]))
                            self.assertFalse({"expected","correct_reason","feedback","stimulus"}&set(a))
                        else:expect(page.locator("#assessment-graph")).to_be_hidden()
                        p,z,k=values(a)
                        if n==56:
                            expect(page.locator("#learner-graph")).to_be_visible()
                            expect(page.locator("#learner-graph-apply")).to_be_disabled()
                            for key,value in [["x0","4"],["y0","1"],["x1","5"],["y1","2"],["x2","7"],["y2","3"]]:page.locator("#learner-graph-"+key).fill(value)
                            target="step"; expected="4,1;5,2;7,3"
                            expect(page.locator("[data-learner-mark]")).to_have_count(3)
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
                    page.goto(base+"/m8-exam")
                    expect(page.locator("#status")).to_contain_text("Completa las ocho rutas")
                    expect(page.locator("#start")).to_be_hidden()
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
