"""M6 browser interaction and keyboard, no mastery from voluntary tutor."""
import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from mm110_svg_contrast import assert_svg_label_contrast
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"));sys.path.insert(0,str(ROOT/"tests"))
from mm110_course_http import Server
from test_mm110_m6_route import values
class M6Browser(unittest.TestCase):
    def test_f43_discrete_transfer_recovers_without_interpolation(self):
        from test_mm110_m6_route import Store, answer

        with tempfile.TemporaryDirectory() as tmp:
            database = Path(tmp) / "m6.sqlite"
            with Server(("127.0.0.1", 0), database) as server:
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    with sync_playwright() as pw:
                        browser = pw.chromium.launch()
                        page = browser.new_page(viewport={"width": 390, "height": 844})
                        home = "http://127.0.0.1:" + str(server.server_port)
                        page.goto(home)
                        expect(page.locator("#status")).to_have_text("Sesión local compartida entre módulos.")
                        token = next(c["value"] for c in page.context.cookies() if c["name"] == "mm110")
                        learner = server.course.m2.learner_for_token(token)
                        with server.course.m1.connect() as db:
                            db.execute("INSERT INTO mm110_access VALUES (?,?,?)", (learner, "M6", "mm110-local-course-access-r1"))
                        for number in range(36, 43):
                            prior = server.course.m6_stores[f"F{number}"]
                            for _ in range(5):
                                self.assertTrue(answer(prior, learner, prior.start(learner))["accepted"])
                        store = server.course.m6_stores["F43"]
                        for _ in range(4):
                            self.assertTrue(answer(store, learner, store.start(learner))["accepted"])
                        for ident in ("m6-f43-t-5", "m6-f43-t-3", "m6-f43-t-4"):
                            prior = store.start(learner)
                            self.assertEqual(ident, prior["id"])
                            step, output, reason = values(prior)
                            self.assertFalse(store.submit(learner, prior["attempt_id"], output, (reason + 1) % 3, step)["accepted"])

                        page.goto(home + "/m6-f43")
                        for ident in ("m6-f43-t-6", "m6-f43-t-7"):
                            page.locator("#start").click()
                            expect(page.locator("#stage")).to_have_text("route · T")
                            expect(page.locator("#lab")).to_be_hidden()
                            expect(page.locator("#learner-graph")).to_be_hidden()
                            active = page.evaluate("async () => (await fetch('/api/f43/active')).json()")
                            self.assertEqual(ident, active["id"])
                            self.assertFalse({"expected", "stimulus", "feedback", "correct_reason"} & set(active))
                            step, output, reason = values(active)
                            expect(page.locator("#choices")).not_to_contain_text(output)
                            submit = page.get_by_role("button", name="Registrar respuesta")
                            page.get_by_label(active["choices"][reason], exact=True).check()
                            if ident.endswith("-6"):
                                previous = store.progress(learner)
                                page.locator("#step").fill("3,6,8,10,14|cajas|L")
                                page.locator("#solution").fill("@@@")
                                with page.expect_response("**/api/f43/submit") as invalid:
                                    submit.click()
                                self.assertEqual({"status": "INVALID_INPUT"}, invalid.value.json())
                                expect(page.locator("#step")).to_be_focused()
                                expect(page.locator("#lab")).to_be_hidden()
                                reopened = Store(database, "F43")
                                self.assertEqual(previous, reopened.progress(learner))
                                self.assertEqual(active, reopened.active(learner))
                                output = "29"
                            page.locator("#step").fill(step)
                            page.locator("#solution").fill(output)
                            with page.expect_response("**/api/f43/submit") as graded:
                                submit.click()
                            result = graded.value.json()
                            self.assertEqual("ASSESSED", result["status"])
                            self.assertEqual(ident.endswith("-7"), result["eligible_evidence"])
                            page.locator("#next").click()
                        self.assertEqual("MASTERED", Store(database, "F43").progress(learner)["mastery"])
                finally:
                    server.shutdown()
                    thread.join(timeout=5)

    def test_p08_mandatory_piecewise_and_transform_mobile(self):
        from test_mm110_m6_route import answer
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
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M6","mm110-local-course-access-r1"))
                    predecessor=server.course.m6_stores["F41"]
                    for _ in range(5):self.assertTrue(answer(predecessor,u,predecessor.start(u))["accepted"])
                    cases=[
                        ("F42","m6-f42-t-5","[1,1] union (3,6]",[("1","9","1","9","closed","closed"),("3","-1","6","11","open","closed")]),
                        ("F43","m6-f43-t-5","[0,7]",[("0","1","2","7","closed","closed"),("2","7","4","7","open","closed"),("4","7","7","1","open","closed")]),
                    ]
                    for f,ident,proof,rows in cases:
                        # A failed predecessor must not silently redirect the next family.
                        self.assertIsNone(server.course.m6_active(u),f)
                        store=server.course.m6_stores[f]
                        for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                        a=store.start(u);self.assertEqual(ident,a["id"])
                        if f=="F42":
                            page.goto(base+"/m6-f43")
                            expect(page).to_have_url(base+"/m6-f42")
                        page.goto(base+"/m6-"+f.lower())
                        expect(page).to_have_url(base+"/m6-"+f.lower())
                        expect(page.locator("#stage")).to_have_text("route · T")
                        expect(page.locator("#expression")).to_have_text(a["expression"])
                        expect(page.locator("#learner-graph")).to_be_visible()
                        expect(page.locator("#lab")).to_be_hidden()
                        if f=="F42":expect(page.locator("#assessment-graph")).to_be_visible()
                        else:expect(page.locator("#assessment-graph")).to_be_hidden()
                        expect(page.locator("#piece-apply")).to_be_disabled()
                        page.locator("#piece-count").select_option(str(len(rows)))
                        for i,row in enumerate(rows):
                            for key,val in zip(("x1","y1","x2","y2","lc","hc"),row):
                                control=page.locator("#piece-"+str(i)+"-"+key)
                                if key in ("lc","hc"):control.select_option(val)
                                else:control.fill(val)
                        expect(page.locator("#piece-apply")).to_be_enabled()
                        page.locator("#piece-apply").click()
                        _,z,reason=values(a)
                        expect(page.locator("#solution")).to_have_value(z)
                        page.locator("#step").fill(proof)
                        page.get_by_label(a["choices"][reason],exact=True).check()
                        if f == "F42":
                            before = store.progress(u)
                            page.locator("#step").fill("[1,6]")
                            page.locator("#solution").fill("1,9,1,9,closed,@@@")
                            with page.expect_response("**/api/f42/submit") as response:
                                page.get_by_role("button",name="Registrar respuesta").click()
                            self.assertEqual({"status": "INVALID_INPUT"}, response.value.json())
                            self.assertEqual(before, store.progress(u))
                            self.assertEqual(a["attempt_id"], store.start(u)["attempt_id"])
                            expect(page.locator("#step")).to_be_focused()
                            expect(page.locator("#lab")).to_be_hidden()
                            expect(page.locator("#assessment-graph")).to_be_visible()
                            page.locator("#step").fill(proof)
                            page.locator("#solution").fill(z)
                        page.get_by_role("button",name="Registrar respuesta").click()
                        expect(page.locator("#feedback")).to_contain_text("Correcto.")
                        self.assertEqual("MASTERED",store.progress(u)["mastery"])
                        self.assertEqual("COMPLETE",store.progress(u)["status"])
                        self.assertIsNone(server.course.m6_active(u),f)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_autonomous_piecewise_graph_mobile(self):
        from test_mm110_m6_route import answer
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port)
                    page.goto(base)
                    expect(page.locator("#m6-state")).to_contain_text("Ruta bloqueada")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    u=server.course.m2.learner_for_token(token)
                    # Fixture grants access only in this temporary DB. Real prerequisite paths
                    # are verified by CourseTests and M6Routes.
                    with server.course.m1.connect() as db:
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M6","mm110-local-course-access-r1"))
                    for family in ("F42","F43"):
                        store=server.course.m6_stores[family]
                        for _ in range(5):
                            self.assertTrue(answer(store,u,store.start(u))["accepted"])
                    store=server.course.m6_stores["F43"]
                    while True:
                        a=store.start(u,"coverage")
                        if a["operation"]=="construct_piecewise":break
                        self.assertTrue(answer(store,u,a)["coverage_evidence"])
                    page.goto(base+"/m6-f43")
                    expect(page.locator("#stage")).to_contain_text("coverage")
                    expect(page.locator("#learner-graph")).to_be_visible()
                    expect(page.locator("#lab")).to_be_hidden()
                    expect(page.locator("#assessment-graph")).to_be_hidden()
                    expect(page.locator("#piece-apply")).to_be_disabled()
                    self.assertFalse({"expected","feedback","stimulus","correct_reason","graph_segments"}&set(a))
                    page.locator("#piece-count").select_option("2")
                    def fill(rows):
                        for i,row in enumerate(rows):
                            for key,val in zip(("x1","y1","x2","y2","lc","hc"),row):
                                control=page.locator("#piece-"+str(i)+"-"+key)
                                if key in ("lc","hc"):control.select_option(val)
                                else:control.fill(val)
                    fill([("-2","3","1","0","closed","open"),("1","-1","4","-1","closed","closed")])
                    expect(page.locator("[data-piece-segment]")).to_have_count(2)
                    expect(page.locator('[data-piece-endpoint="open"]')).to_have_count(1)
                    page.locator("#piece-apply").click()
                    expect(page.locator("#solution")).to_have_value("-2,3,1,0,closed,open;1,-1,4,-1,closed,closed")
                    page.locator("#step").fill("[-2,4]")
                    page.get_by_label(a["choices"][values(a)[2]],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Revisa tu respuesta.")
                    page.locator("#next").click()
                    expect(page.locator("#coverage-skill")).to_be_visible()
                    page.locator("#coverage-skill").select_option("construccion_grafica")
                    page.locator("#coverage-start").click()
                    a=page.evaluate("async()=>await(await fetch('/api/f43/active')).json()")
                    self.assertEqual("m6-f43-c2-graph-2",a["id"])
                    expect(page.locator("#piece-count")).to_have_value("1")
                    page.locator("#piece-count").select_option("3")
                    fill([("-3","4","-1","2","closed","closed"),("1","0","4","6","open","open"),("1","5","1","5","closed","closed")])
                    expect(page.locator("[data-piece-segment]")).to_have_count(2)
                    expect(page.locator('[data-piece-endpoint="open"]')).to_have_count(2)
                    page.locator("#piece-apply").click()
                    expect(page.locator("#solution")).to_have_value("-3,4,-1,2,closed,closed;1,0,4,6,open,open;1,5,1,5,closed,closed")
                    page.locator("#step").fill("[-3,-1] union [1,4)")
                    page.get_by_label(a["choices"][values(a)[2]],exact=True).check()
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("M6_F43_CONSTRUCTION_AXE",len(result["passes"]),[x["id"] for x in result["incomplete"]],[x["id"] for x in result["violations"]],flush=True)
                    assert_svg_label_contrast(self,page)
                    self.assertEqual([],result["violations"])
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Correcto.")
                    page.locator("#next").click()
                    expect(page.locator("#coverage")).to_contain_text("pendientes: ninguna")
                    self.assertIn("construccion_grafica",store.progress(u)["coverage"]["observed"])
                    self.assertEqual(5,store.progress(u)["completed"])
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_transform_full_graph_mobile(self):
        from test_mm110_m6_route import answer
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port)
                    page.goto(base)
                    expect(page.locator("#m6-state")).to_contain_text("Ruta bloqueada")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    u=server.course.m2.learner_for_token(token)
                    with server.course.m1.connect() as db:
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M6","mm110-local-course-access-r1"))
                    store=server.course.m6_stores["F42"]
                    for _ in range(5):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                    a=store.start(u,"coverage",skill="transformacion_grafica")
                    page.goto(base+"/m6-f42")
                    expect(page.locator("#stage")).to_contain_text("coverage")
                    expect(page.locator("#assessment-graph")).to_be_visible()
                    expect(page.locator("#learner-graph")).to_be_visible()
                    expect(page.locator("#piece-apply")).to_be_disabled()
                    expect(page.locator("#lab")).to_be_hidden()
                    page.locator("#piece-count").select_option("2")
                    for i,row in enumerate([("-1","-5","1","-5","closed","closed"),("1","-3","4","9","open","closed")]):
                        for key,val in zip(("x1","y1","x2","y2","lc","hc"),row):
                            control=page.locator("#piece-"+str(i)+"-"+key)
                            if key in ("lc","hc"):control.select_option(val)
                            else:control.fill(val)
                    expect(page.locator("[data-piece-segment]")).to_have_count(2)
                    expect(page.locator('[data-piece-endpoint="open"]')).to_have_count(1)
                    page.locator("#piece-apply").click()
                    expect(page.locator("#solution")).to_have_value("-1,-5,1,-5,closed,closed;1,-3,4,9,open,closed")
                    page.locator("#step").fill("[-1,4]")
                    page.get_by_label(a["choices"][values(a)[2]],exact=True).check()
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    self.assertEqual([],result["violations"])
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Correcto.")
                    self.assertIn("transformacion_grafica",store.progress(u)["coverage"]["observed"])
                    self.assertEqual(5,store.progress(u)["completed"])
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
                    expect(page.locator("#m6-state")).to_contain_text("Ruta bloqueada")
                    for n in range(36,44):
                        page.goto(base+"/m6-f"+str(n))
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
                        if n==36:
                            page.locator("#case").select_option("2")
                            expect(page.locator("#lab-result")).to_contain_text("dos salidas")
                        elif n==39:
                            page.locator("#case").select_option("1")
                            expect(page.locator("#lab-result")).to_contain_text("[0,2]")
                        elif n==41:
                            page.locator("#case").select_option("6")
                            expect(page.locator("#lab-result")).to_contain_text("1/x")
                        elif n==42:
                            expect(page.locator("#marks path")).to_have_count(2)
                            expect(page.locator("#representation-values")).to_contain_text("Rango de g")
                            expect(page.locator("#representation-values")).to_contain_text("(−∞,1]")
                            before_curve=page.locator('#marks path[stroke="#a14200"]').get_attribute("d")
                            page.locator("#u").select_option("2")
                            expect(page.locator("#representation-values")).to_contain_text("[1,∞)")
                            self.assertNotEqual(before_curve,page.locator('#marks path[stroke="#a14200"]').get_attribute("d"))
                            page.locator("#v").select_option("-1")
                        elif n==43:
                            page.locator("#case").select_option("2")
                            expect(page.locator("#lab-result")).to_contain_text("fuera")
                            expect(page.locator("#piece-context")).to_be_visible()
                            for case,kind,fields,domain,a,b,reason in (
                                ("0","real",("[0,3]","2","0","(3,6]","5","-9"),"[0,6]","6","11","join"),
                                ("1","real",("[0,2)","0","4","[2,5]","3","1"),"[0,5]","7","4","jump"),
                                ("2","real",("[0,2]","1","1","(4,6]","2","-3"),"(4,6] union [0,2]","fuera","7","gap"),
                                ("3","discrete",("[0,2]","3","2","(2,6]","1","6"),"6;4;2;0","fuera","10","discrete"),
                                ("4","real",("[0,2)","2","1","[3,3]","0","8","(4,7]","-1","10"),"[3,3] union (4,7] union [0,2)","8","fuera","isolated")):
                                page.locator("#piece-context-case").select_option(case)
                                page.locator("#piece-context-kind").select_option("discrete" if kind=="real" else "real")
                                if case=="4":
                                    expect(page.locator("#piece-context-third")).to_be_visible()
                                else:
                                    expect(page.locator("#piece-context-third")).to_be_hidden()
                                for key,value in zip(("d1","m1","b1","d2","m2","b2","d3","m3","b3"),fields):
                                    page.locator("#piece-context-"+key).fill(value)
                                page.locator("#piece-context-check").click()
                                expect(page.locator("#piece-context-status")).to_contain_text("Revisa")
                                expect(page.locator("#piece-context-evaluate")).to_be_hidden()
                                page.locator("#piece-context-kind").select_option(kind)
                                page.locator("#piece-context-d2").fill("[0,99]")
                                page.locator("#piece-context-check").click()
                                expect(page.locator("#piece-context-status")).to_contain_text("frontera")
                                page.locator("#piece-context-d2").fill(fields[3])
                                page.locator("#piece-context-b2").fill("999")
                                page.locator("#piece-context-check").click()
                                expect(page.locator("#piece-context-status")).to_contain_text("fórmula")
                                page.locator("#piece-context-b2").fill(fields[5])
                                if case=="4":
                                    for key,wrong,correct in (("d3","[4,7]","(4,7]"),("m3","1","-1"),("b3","0","10")):
                                        page.locator("#piece-context-"+key).fill(wrong)
                                        page.locator("#piece-context-check").click()
                                        expect(page.locator("#piece-context-status")).to_contain_text("Revisa")
                                        expect(page.locator("#piece-context-evaluate")).to_be_hidden()
                                        page.locator("#piece-context-"+key).fill(correct)
                                page.locator("#piece-context-check").click()
                                expect(page.locator("#piece-context-evaluate")).to_be_visible()
                                page.locator("#piece-context-domain").fill("[0,99]")
                                page.locator("#piece-context-a").fill(a)
                                page.locator("#piece-context-b").fill(b)
                                page.locator("#piece-context-eval-check").click()
                                expect(page.locator("#piece-context-eval-status")).to_contain_text("Revisa")
                                if case=="4":
                                    page.locator("#piece-context-domain").fill("[0,2) union (4,7]")
                                    page.locator("#piece-context-eval-check").click()
                                    expect(page.locator("#piece-context-justify")).to_be_hidden()
                                page.locator("#piece-context-domain").fill(domain)
                                page.locator("#piece-context-a").fill("999")
                                page.locator("#piece-context-eval-check").click()
                                expect(page.locator("#piece-context-justify")).to_be_hidden()
                                page.locator("#piece-context-a").fill(a)
                                page.locator("#piece-context-eval-check").click()
                                expect(page.locator("#piece-context-justify")).to_be_visible()
                                page.locator("#piece-context-reason").select_option("connect")
                                page.locator("#piece-context-final-check").click()
                                expect(page.locator("#piece-context-final")).to_contain_text("Revisa")
                                page.locator("#piece-context-reason").select_option(reason)
                                page.locator("#piece-context-final-check").click()
                                expect(page.locator("#piece-context-final")).to_contain_text("Correcto")
                                for width in (320,390):
                                    page.set_viewport_size({"width":width,"height":844})
                                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"),(case,width))
                                page.locator("#piece-context-d1").fill("")
                                expect(page.locator("#piece-context-evaluate")).to_be_hidden()
                                if case=="3":
                                    expect(page.locator("#progress")).to_have_attribute("value","0")
                                    print("MM110_F43_CONTEXT_DEPTH 4 original models, 24 negative checks, no credit",flush=True)
                            expect(page.locator("#progress")).to_have_attribute("value","0")
                            page.locator("#piece-context-case").select_option("0")
                            expect(page.locator("#piece-context-third")).to_be_hidden()
                            expect(page.locator("#piece-context-d3")).to_have_value("")
                            expect(page.locator("#piece-context-evaluate")).to_be_hidden()
                            print("MM110_F43_THREE_RULES 1 isolated-point model, 10 negative checks, no credit",flush=True)
                        else:
                            page.locator("#u").focus()
                            page.keyboard.press("Home")
                        expect(page.locator("#lab-result")).not_to_have_text(before)
                        if n==38:
                            for a,b,closed,opened in ((-2,1,[-2],[1]),(1,1,[],[1]),(2,-1,[2],[])):
                                page.locator("#u").fill(str(a))
                                page.locator("#v").fill(str(b))
                                expect(page.locator('[data-domain-ray="right"]')).to_have_count(1)
                                expect(page.locator('[data-domain-arrow="right"]')).to_have_count(1)
                                self.assertEqual(closed,[int(x) for x in page.locator('[data-domain-end="closed"]').evaluate_all("xs=>xs.map(x=>x.dataset.x)")])
                                self.assertEqual(opened,[int(x) for x in page.locator('[data-domain-end="open"]').evaluate_all("xs=>xs.map(x=>x.dataset.x)")])
                            expect(page.locator("#domain-build")).to_be_visible()
                            for case,selected,answer in (("0",[2,3,5,6],"[1, 4) ∪ (4, 6]"),("1",[0,1],"[0, 5)"),("2",[1,2,4],"{-2, 0, 4}"),("3",[],"vacío")):
                                page.locator("#domain-case").select_option(case)
                                for i in selected:page.locator("#domain-atom-"+str(i)).check()
                                page.locator("#domain-atom-0").set_checked(0 not in selected)
                                page.locator("#domain-check").click()
                                expect(page.locator("#domain-msg")).to_contain_text("Revisa")
                                page.locator("#domain-atom-0").set_checked(0 in selected)
                                page.locator("#domain-check").click()
                                expect(page.locator("#domain-msg")).to_contain_text("dominio "+answer+".")
                            print("MM110_F38_DEPTH 4 domains 4 negative cases",flush=True)
                        if n==40:
                            def quantity(name):
                                return page.locator("#representation-values tr").filter(has=page.get_by_role("rowheader",name=name,exact=True)).locator("td")
                            for slope,case,maximum,minimum,sup,inf in (
                                ("1","0","no existe","1","4","1"),
                                ("-1","0","1","no existe","1","-2"),
                                ("0","0","1","1","1","1"),
                                ("1","1","4","1","4","1"),
                                ("-1","1","1","-2","1","-2")):
                                page.locator("#u").fill(slope)
                                page.locator("#case").select_option(case)
                                page.locator("#v").fill("3")
                                expect(quantity("Máximo absoluto")).to_have_text(maximum)
                                expect(quantity("Mínimo absoluto")).to_have_text(minimum)
                                expect(quantity("Supremo")).to_have_text(sup)
                                expect(quantity("Ínfimo")).to_have_text(inf)
                                expect(page.locator("[data-query-image]")).to_have_count(int(case=="1"))
                                expect(quantity("f(3)")).to_have_text("fuera del dominio" if case=="0" else str(1+3*int(slope)))
                                page.locator("#v").fill("2")
                                expect(page.locator("[data-query-image]")).to_have_count(1)
                            expect(page.locator("#extrema-build")).to_be_visible()
                            for case,high,low,rate in (("0","4","no existe","2/3"),("1","2","-1","1/6"),("2","1","-2","-3/4"),("3","no existe","no existe","1")):
                                page.locator("#extrema-case").select_option(case)
                                page.locator("#extrema-max").fill("999")
                                page.locator("#extrema-min").fill(low)
                                page.locator("#extrema-check").click()
                                expect(page.locator("#extrema-msg")).to_contain_text("Revisa")
                                expect(page.locator("#extrema-rate")).to_be_hidden()
                                page.locator("#extrema-max").fill(high)
                                page.locator("#extrema-check").click()
                                expect(page.locator("#extrema-msg")).to_contain_text("Correcto")
                                page.locator("#extrema-value").fill("999")
                                page.locator("#extrema-rate-check").click()
                                expect(page.locator("#extrema-result")).to_contain_text("Revisa")
                                page.locator("#extrema-value").fill(rate)
                                page.locator("#extrema-rate-check").click()
                                expect(page.locator("#extrema-result")).to_contain_text("Correcto")
                            print("MM110_F40_DEPTH 4 extrema and rate cases 8 negative checks",flush=True)
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                        page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                        result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                        print("M6_F"+str(n)+"_AXE",len(result["passes"]),[x["id"] for x in result["incomplete"]],[x["id"] for x in result["violations"]],flush=True)
                        assert_svg_label_contrast(self,page)
                        self.assertEqual([],result["violations"])
                        page.locator("#reset-lab").click()
                        expect(page.locator("#manipulation")).to_be_hidden()
                        page.locator("#prediction").fill("Nueva predicción")
                        page.locator("#predict").click()
                        expect(page.locator("#lab-result")).to_have_text(before)
                        if n==43:
                            expect(page.locator("#piece-context-case")).to_have_value("0")
                            expect(page.locator("#piece-context-d1")).to_have_value("")
                            expect(page.locator("#piece-context-evaluate")).to_be_hidden()
                        page.locator("#tutor-a").click()
                        expect(page.locator("#stage")).to_contain_text("tutor")
                        a=page.evaluate("async()=>await(await fetch('/api/f"+str(n)+"/active')).json()")
                        if n in (39,40):
                            expect(page.locator("#assessment-graph")).to_be_visible()
                            self.assertGreaterEqual(page.locator("#assessment-marks circle").count(),2)
                            self.assertTrue(a["graph_segments"])
                            self.assertFalse({"expected","correct_reason","feedback","stimulus"}&set(a))
                            self.assertTrue(all(set(v)=={"x1","y1","x2","y2","lc","hc"} for v in a["graph_segments"]))
                        else:expect(page.locator("#assessment-graph")).to_be_hidden()
                        p,z,k=values(a)
                        if n==39:
                            expect(page.locator("#learner-graph")).to_be_visible()
                            for key,value in (("x1","0"),("y1","2"),("x2","3"),("y2","2")):page.locator("#learner-graph-"+key).fill(value)
                            page.locator("#learner-graph-lc").select_option("open")
                            page.locator("#learner-graph-hc").select_option("closed")
                            expect(page.locator('[data-learner-mark="endpoint-open"]')).to_have_count(1)
                            expect(page.locator('[data-learner-mark="endpoint-closed"]')).to_have_count(1)
                            page.locator("#learner-graph-apply").click()
                            expect(page.locator("#step")).to_have_value("(0,3]")
                            expect(page.locator("#solution")).to_have_value("[2,2]")
                            self.assertEqual((p,z),("(0,3]","[2,2]"))
                        elif n==42:
                            expect(page.locator("#learner-graph")).to_be_visible()
                            expect(page.locator("#learner-graph-apply")).to_be_disabled()
                            page.locator("#learner-graph-x").fill("1/0")
                            page.locator("#learner-graph-y").fill("2")
                            expect(page.locator("#learner-graph-apply")).to_be_disabled()
                            expect(page.locator("[data-learner-mark]")).to_have_count(0)
                            page.locator("#learner-graph-x").fill("5")
                            page.locator("#learner-graph-apply").click()
                            expect(page.locator("#solution")).to_have_value("5,2")
                            page.locator("#step").fill(p)
                            page.get_by_label(a["choices"][k],exact=True).check()
                            page.get_by_role("button",name="Registrar respuesta").click()
                            expect(page.locator("#feedback")).to_contain_text("Revisa tu respuesta.")
                            page.locator("#next").click()
                            page.locator("#tutor-a").click()
                            a=page.evaluate("async()=>await(await fetch('/api/f42/active')).json()")
                            p,z,k=values(a)
                            expect(page.locator("#learner-graph-x")).to_have_value("")
                            expect(page.locator("#learner-graph-apply")).to_be_disabled()
                            for key,value in [["x","6"],["y","2"]]:page.locator("#learner-graph-"+key).fill(value)
                            target="solution"; expected="6,2"
                            expect(page.locator("[data-learner-mark]")).to_have_count(1)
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
                    page.goto(base+"/m6-exam")
                    expect(page.locator("#status")).to_contain_text("Completa las ocho rutas")
                    expect(page.locator("#start")).to_be_hidden()
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_contextual_transfer_block_mobile(self):
        from test_mm110_m6_route import answer
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port);page.goto(base+"/m6-exam")
                    expect(page.locator("#status")).to_contain_text("Completa las ocho")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    u=server.course.m2.learner_for_token(token)
                    with server.course.m1.connect() as db:
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M6","mm110-local-course-access-r1"))
                    for n in range(36,43):
                        family="F"+str(n);store=server.course.m6_stores[family]
                        for _ in range(4):self.assertTrue(answer(store,u,store.start(u))["accepted"])
                        page.goto(base+"/m6-f"+str(n));page.locator("#start").click()
                        expect(page.locator("#stage")).to_have_text("route · T")
                        expect(page.locator("#lab")).to_be_hidden()
                        a=page.evaluate("async f=>await(await fetch('/api/'+f+'/active')).json()",family.lower())
                        ident="m6-f"+str(n)+"-t-"+("5" if n==42 else "3")
                        self.assertEqual(ident,a["id"]);self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
                        if n in (39,40,42):expect(page.locator("#assessment-graph")).to_be_visible()
                        p,z,k=values(a)
                        if n == 36:
                            before = store.progress(u)
                            for entered_step, entered_decision in (("conflicto", "ilegible"), ("unico?", "no")):
                                page.locator("#step").fill(entered_step)
                                page.locator("#solution").fill(entered_decision)
                                page.get_by_label(a["choices"][k], exact=True).check()
                                with page.expect_response("**/api/f36/submit") as pending:
                                    page.get_by_role("button", name="Registrar respuesta").click()
                                self.assertEqual({"status": "INVALID_INPUT"}, pending.value.json())
                                expect(page.locator("#step")).to_have_value(entered_step)
                                expect(page.locator("#solution")).to_have_value(entered_decision)
                                expect(page.locator("#lab")).to_be_hidden()
                                self.assertEqual(before, store.progress(u))
                                self.assertEqual(a["attempt_id"], store.start(u)["attempt_id"])
                            page.locator("#step").fill(p)
                            page.locator("#solution").fill("no")
                            page.get_by_role("button", name="Registrar respuesta").click()
                            expect(page.locator("#feedback")).to_contain_text("Revisa")
                            page.locator("#next").click()
                            with page.expect_response("**/api/f36/start") as started:
                                page.locator("#start").click()
                            self.assertTrue(started.value.ok, started.value.status)
                            expect(page.locator("#stage")).to_have_text("route · T")
                            expect(page.locator("#lab")).to_be_hidden()
                            a = store.active(u)
                            self.assertEqual("m6-f36-t-1", a["id"])
                            p,z,k=values(a)
                            # (2,3] is missing; neither piece contradicts the other.
                            self.assertEqual(("cobertura","no"),(p,z))
                        if n==37:
                            expect(page.locator("#choices")).not_to_contain_text("5 L")
                            expect(page.locator("#feedback")).to_have_text("")
                            before=store.progress(u)
                            page.locator("#step").fill("R")
                            page.locator("#solution").fill("@@@")
                            page.get_by_label(a["choices"][k],exact=True).check()
                            with page.expect_response("**/api/f37/submit") as invalid:
                                page.get_by_role("button",name="Registrar respuesta").click()
                            self.assertEqual({"status":"INVALID_INPUT"},invalid.value.json())
                            self.assertEqual(before,store.progress(u))
                            self.assertEqual(a["attempt_id"],store.start(u)["attempt_id"])
                            expect(page.locator("#lab")).to_be_hidden()
                            page.locator("#step").fill(p);page.locator("#solution").fill("[2,2]")
                            page.get_by_label(a["choices"][k],exact=True).check()
                            page.get_by_role("button",name="Registrar respuesta").click()
                            expect(page.locator("#feedback")).to_contain_text("Revisa")
                            expect(page.locator("#feedback")).to_contain_text("[2,6]")
                            page.locator("#next").click();page.locator("#start").click()
                            a=page.evaluate("async()=>await(await fetch('/api/f37/active')).json()")
                            self.assertEqual("m6-f37-t-4",a["id"])
                            expect(page.locator("#expression")).to_contain_text("a=−7/3")
                            self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
                            expect(page.locator("#lab")).to_be_hidden()
                            expect(page.locator("#learner-graph")).to_be_hidden()
                            self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                            p,z,k=values(a)
                            # -7/3 + 5/6 = -3/2 and 7 + 15/2 + 27/4 = 85/4.
                            self.assertEqual(("-3/2","85/4"),(p,z))
                        if n in (38,39):
                            prior = store.progress(u)
                            invalid_step = "3,6" if n==38 else "R"
                            page.locator("#step").fill(invalid_step)
                            page.locator("#solution").fill("@@@")
                            page.get_by_label(a["choices"][k],exact=True).check()
                            with page.expect_response(f"**/api/f{n}/submit") as invalid:
                                page.get_by_role("button",name="Registrar respuesta").click()
                            self.assertEqual({"status":"INVALID_INPUT"},invalid.value.json())
                            self.assertEqual(prior,store.progress(u))
                            self.assertEqual(a["attempt_id"],store.start(u)["attempt_id"])
                            expect(page.locator("#lab")).to_be_hidden()
                            if n==39:
                                expect(page.locator("#assessment-graph")).to_be_visible()
                        if n==39:
                            page.locator("#step").fill(p);page.locator("#solution").fill("[-4,7]")
                            page.get_by_label(a["choices"][k],exact=True).check()
                            page.get_by_role("button",name="Registrar respuesta").click()
                            expect(page.locator("#feedback")).to_contain_text("Revisa")
                            page.locator("#next").click();page.locator("#start").click()
                            a=page.evaluate("async()=>await(await fetch('/api/f39/active')).json()")
                            self.assertEqual("m6-f39-t-4",a["id"])
                            self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
                            expect(page.locator("#assessment-graph")).to_be_visible()
                            expect(page.locator("#lab")).to_be_hidden()
                            expect(page.locator("#learner-graph")).to_be_hidden()
                            self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                            p,z,k=values(a)
                            # Include the entire horizontal segment and the isolated point.
                            self.assertEqual(("[-8,-5) union [-3/2,-3/2] union [2,2]","3"),(p,z))
                        if n==40:
                            before = store.progress(u)
                            page.locator("#step").fill("9,0")
                            page.locator("#solution").fill("@@@")
                            page.get_by_label(a["choices"][k],exact=True).check()
                            with page.expect_response("**/api/f40/submit") as response:
                                page.get_by_role("button",name="Registrar respuesta").click()
                            self.assertEqual({"status": "INVALID_INPUT"}, response.value.json())
                            self.assertEqual(before, store.progress(u))
                            self.assertEqual(a["attempt_id"], store.start(u)["attempt_id"])
                            expect(page.locator("#assessment-graph")).to_be_visible()
                            expect(page.locator("#lab")).to_be_hidden()
                            page.locator("#step").fill(p);page.locator("#solution").fill("-1")
                            page.get_by_label(a["choices"][k],exact=True).check()
                            page.get_by_role("button",name="Registrar respuesta").click()
                            expect(page.locator("#feedback")).to_contain_text("Revisa")
                            page.locator("#next").click();page.locator("#start").click()
                            a=page.evaluate("async()=>await(await fetch('/api/f40/active')).json()")
                            self.assertEqual("m6-f40-t-4",a["id"])
                            self.assertFalse({"expected","stimulus","feedback","correct_reason"}&set(a))
                            expect(page.locator("#assessment-graph")).to_be_visible()
                            expect(page.locator("#lab")).to_be_hidden()
                            expect(page.locator("#learner-graph")).to_be_hidden()
                            self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                            p,z,k=values(a)
                        if n == 41:
                            before = store.progress(u)
                            page.get_by_label(a["choices"][k], exact=True).check()
                            for raw_step, raw_parity in (("[-6,6];@@@", "par"), ("[-6,6];(9,36]", "@@@")):
                                page.locator("#step").fill(raw_step)
                                page.locator("#solution").fill(raw_parity)
                                with page.expect_response("**/api/f41/submit") as invalid:
                                    page.get_by_role("button", name="Registrar respuesta").click()
                                self.assertEqual({"status": "INVALID_INPUT"}, invalid.value.json())
                                self.assertEqual(before, store.progress(u))
                                self.assertEqual(a["attempt_id"], store.start(u)["attempt_id"])
                                expect(page.locator("#lab")).to_be_hidden()
                        if n==42:
                            expect(page.locator("#choices")).not_to_contain_text("3−u")
                            expect(page.locator("#choices")).not_to_contain_text("1−2v")
                        page.locator("#step").fill(p);page.locator("#solution").fill(z)
                        page.get_by_label(a["choices"][k],exact=True).check()
                        page.get_by_role("button",name="Registrar respuesta").click()
                        expect(page.locator("#feedback")).to_contain_text("Correcto.")
                        expect(page.locator("#feedback")).to_be_focused()
                        self.assertEqual("MASTERED",store.progress(u)["mastery"])
                        page.locator("#next").click();expect(page.locator("#status")).to_be_focused()
                        if n==37:print("MM110_F37_SHIFTED_INPUT_TRANSFER exact mobile recovery, no guide",flush=True)
                        elif n==39:print("MM110_F39_COMPLETE_ZEROS_TRANSFER exact mobile recovery, graph without guide",flush=True)
                        elif n==40:print("MM110_F40_ABSOLUTE_EXTREMA_TRANSFER exact mobile recovery, graph without guide",flush=True)
                        else:print("MM110_M6_CONTEXTUAL_TRANSFER "+family,flush=True)
                        if n==42:
                            self.assertEqual(("[1,1] union (3,6]","1,9,1,9,closed,closed;3,-1,6,11,open,closed"),(p,z))
                            from mm110_function_checks import verify
                            fixture=("construct_transform","-2,-1,3,1#[-3,0)|2|1;[2,2]|0|-4","[1,1] union (3,6]")
                            self.assertEqual("VERIFIED",verify(*fixture,"1,9,1,9,closed,closed;3,-1,6,11,open,closed").status)
                            self.assertEqual("FUNCTION_MISMATCH",verify(*fixture,"1,9,1,9,closed,closed;3,-1,6,11,closed,closed").reason)
                            print("MM110_F42_DEPTH reflected segment with open endpoint and isolated point",flush=True)
                        if n==41:
                            self.assertEqual(("[-6,-3) union (3,6];(9,36]","par"),(p,z))
                            from mm110_function_checks import verify
                            fixture=("generator_restricted","cuadratica#[-6,-3) union (3,6]","[-6,-3) union (3,6];(9,36]")
                            self.assertEqual("VERIFIED",verify(*fixture,"par").status)
                            self.assertEqual("FUNCTION_MISMATCH",verify(*fixture,"impar").reason)
                            print("MM110_F41_DEPTH symmetric disconnected domain and parity",flush=True)
                        if n==36:
                            print("MM110_F36_DEPTH coverage gap after shared endpoint and malformed decisions",flush=True)
                        if n==37:
                            print("MM110_F37_DEPTH shifted rational input after incorrect preimage",flush=True)
                        if n==39:
                            print("MM110_F39_DEPTH zero interval plus two isolated zeros after incomplete set",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
