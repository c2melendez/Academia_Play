import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
sys.path.insert(0,str(ROOT/"tests"))
from mm110_course_http import Server
from mm110_m3_f14 import ALL_INDEX
from test_mm110_m3_f21 import FIXTURES
class ModelBrowser(unittest.TestCase):
    def test_model_bridge(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    page.goto("http://127.0.0.1:"+str(server.server_port)+"/m3-f21")
                    expect(page.locator("#start")).to_be_hidden()
                    page.locator("#tutor-b").click()
                    a=page.evaluate("async()=>await(await fetch('/api/f21/active')).json()")
                    p,q,k=FIXTURES[a["id"]]
                    page.locator("#step").fill(p);page.locator("#solution").fill(q)
                    page.get_by_label(ALL_INDEX[a["id"]]["choices"][k],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_be_focused()
                    print("MM110_FOCUS_RETURN "+"F21",flush=True)
                    expect(page.locator("#model-panel")).to_be_visible()
                    page.locator("#width-model").fill("5")
                    expect(page.locator("#model-area")).to_have_text("40")
                    expect(page.locator("#context-build")).to_be_visible()
                    for case,unit,coeff,x,valid,interpretation in (
                        ("0","h",("12","6","20","0"),"3/4","yes","45 min"),
                        ("1","L",("1/2","1","0","3"),"4","yes","3 L de soluto"),
                        ("2","h",("5/12","0","0","1"),"12/5","yes","2 h 24 min"),
                        ("3","L",("3/10","4/5","0","28/5"),"16","no","no tiene solución admisible")):
                        page.locator("#context-case").select_option(case)
                        page.locator("#context-unit").select_option("km")
                        for field,val in zip("abcd",coeff):
                            page.locator("#context-"+field).fill(val)
                        page.locator("#context-check").click()
                        expect(page.locator("#context-model-status")).to_contain_text("Revisa la unidad")
                        expect(page.locator("#context-solve")).to_be_hidden()
                        page.locator("#context-unit").select_option(unit)
                        page.locator("#context-a").fill("1/0")
                        page.locator("#context-check").click()
                        expect(page.locator("#context-model-status")).to_contain_text("Revisa las cantidades")
                        page.locator("#context-a").fill(coeff[0])
                        page.locator("#context-check").click()
                        expect(page.locator("#context-solve")).to_be_visible()
                        page.locator("#context-x").fill("999")
                        page.locator("#context-solve-check").click()
                        expect(page.locator("#context-solve-status")).to_contain_text("Revisa")
                        expect(page.locator("#context-interpret")).to_be_hidden()
                        page.locator("#context-x").fill(x)
                        page.locator("#context-solve-check").click()
                        expect(page.locator("#context-interpret")).to_be_visible()
                        page.locator("#context-valid").select_option("no" if valid=="yes" else "yes")
                        page.locator("#context-verify").click()
                        expect(page.locator("#context-result")).to_contain_text("Revisa")
                        page.locator("#context-valid").select_option(valid)
                        page.locator("#context-verify").click()
                        expect(page.locator("#context-result")).to_contain_text(interpretation)
                        page.locator("#context-a").fill("")
                        expect(page.locator("#context-solve")).to_be_hidden()
                        expect(page.locator("#context-interpret")).to_be_hidden()
                    print("MM110_F21_CONTEXT_DEPTH 4 cases, exact quantities, unit checks and physical admissibility",flush=True)
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    r=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("F21_AXE",len(r["passes"]),[x["id"] for x in r["incomplete"]],[x["id"] for x in r["violations"]],flush=True)
                    self.assertEqual([],r["violations"])
                    page.locator("#next").click()
                    expect(page.locator("#status")).to_be_focused()
                    expect(page.locator("#status")).to_contain_text("0 de 5")
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_receipt_transfer_requires_an_independent_model(self):
        from test_mm110_m3_cumulative import values
        from test_mm110_m3_f21 import respond
        with tempfile.TemporaryDirectory() as tmp, Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    with page.expect_response("**/api/mm110/session") as initialized:
                        page.goto(url+"/m3-f21")
                    self.assertTrue(initialized.value.ok, initialized.value.status)
                    expect(page.locator("#status")).to_contain_text("repaso disponible.")
                    tokens=[c["value"] for c in page.context.cookies([url]) if c["name"]=="mm110"]
                    self.assertEqual(1,len(tokens),"Session initialization must set exactly one mm110 cookie")
                    learner=server.course.m2.learner_for_token(tokens[0])
                    self.assertIsNotNone(learner,"Session cookie must resolve to a learner")
                    with server.course.m1.connect() as db:
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(learner,"M3","mm110-local-course-access-r1"))
                    predecessor=server.course.m3_stores["F20"]
                    self.assertFalse(server.course.m3_ready(learner,"F21"))
                    for _ in range(5):
                        prior=predecessor.start(learner)
                        self.assertTrue(predecessor.submit(learner,prior["attempt_id"],*values(prior))["accepted"])
                    self.assertTrue(server.course.m3_ready(learner,"F21"))
                    store=server.course.m3_stores["F21"]
                    for _ in range(4):
                        self.assertTrue(respond(store,learner,store.start(learner))["accepted"])
                    for ident in ("m3-f21-t-3","m3-f21-t-1"):
                        item=store.start(learner)
                        self.assertEqual(ident,item["id"])
                        step,_,index=FIXTURES[ident]
                        chosen=item["choices"].index(ALL_INDEX[ident]["choices"][index])
                        self.assertFalse(store.submit(learner,item["attempt_id"],step,"999",chosen)["accepted"])
                    page.reload()
                    expect(page.locator("#start")).to_be_visible()
                    expect(page.locator("#start")).to_be_enabled()
                    with page.expect_response("**/api/f21/start") as started:
                        page.locator("#start").click()
                    self.assertTrue(started.value.ok,started.value.status)
                    expect(page.locator("#stage")).to_have_text("Ruta · T")
                    expect(page.locator("#expression")).to_contain_text("L213")
                    for hint in ("#model-panel","#context-build"):
                        expect(page.locator(hint)).to_be_hidden()
                    expect(page.locator("#choices")).not_to_contain_text("L108")
                    expect(page.locator("#choices")).not_to_contain_text("L21")
                    expect(page.locator("#choices")).not_to_contain_text("L297")
                    expect(page.locator("#choices")).to_contain_text("las piezas añadidas")
                    attempt=store.active(learner)
                    self.assertIsNotNone(attempt,"Successful start must persist the attempt")
                    self.assertEqual(started.value.json(),attempt)
                    self.assertEqual("m3-f21-t-5",attempt["id"])
                    page.reload()
                    expect(page.locator("#stage")).to_have_text("Ruta · T")
                    self.assertEqual(attempt,store.active(learner))
                    step,answer,reason=FIXTURES[attempt["id"]]
                    page.locator("#step").fill(step)
                    page.locator("#solution").fill(answer)
                    page.get_by_label(ALL_INDEX[attempt["id"]]["choices"][reason],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Correcto.")
                    self.assertEqual("MASTERED",store.progress(learner)["mastery"])
                    browser.close()
            finally:
                server.shutdown()
                thread.join(timeout=5)
