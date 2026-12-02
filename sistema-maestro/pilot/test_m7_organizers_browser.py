"""M7 browser interaction and keyboard, no mastery from voluntary tutor."""
import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"));sys.path.insert(0,str(ROOT/"tests"))
from mm110_course_http import Server
from test_mm110_m7_route import values
class M7Browser(unittest.TestCase):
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
                    page.locator("#quad-a").fill("4")
                    expect(page.locator("[data-quad-curve]")).to_have_count(1)
                    page.locator("#quad-apply").click()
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
                        page.locator("#polycurve-a").fill("0")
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
                        expect(page.locator("#lab-result")).not_to_have_text(before)
                        self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                        page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                        result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                        print("M7_F"+str(n)+"_AXE",len(result["passes"]),[x["id"] for x in result["incomplete"]],[x["id"] for x in result["violations"]],flush=True)
                        self.assertEqual([],result["violations"])
                        page.locator("#reset-lab").click()
                        expect(page.locator("#manipulation")).to_be_hidden()
                        page.locator("#prediction").fill("Nueva predicción")
                        page.locator("#predict").click()
                        expect(page.locator("#lab-result")).to_have_text(before)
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
                            for key,value in (("hole","2,1/3"),("pole","-1"),("zero","vacio"),("intercept","1")):page.locator("#learner-graph-"+key).fill(value)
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
                        page.locator("#next").click()
                        expect(page.locator("#tutor-a")).to_be_visible()
                        expect(page.locator("#progress")).to_have_attribute("value","0")
                    page.goto(base+"/m7-exam")
                    expect(page.locator("#status")).to_contain_text("Completa las ocho rutas")
                    expect(page.locator("#start")).to_be_hidden()
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
