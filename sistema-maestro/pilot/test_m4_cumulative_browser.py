import json,os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from mm110_set_test_support import fill_set,fill_step
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
sys.path.insert(0,str(ROOT/"tests"))
from mm110_course_http import Server
from test_mm110_m4_cumulative import complete,values
class CumulativeBrowser(unittest.TestCase):
    def test_balanced_exam_mobile(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/m4-exam")
                    expect(page.locator("#status")).to_contain_text("Completa las siete")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    u=server.course.m2.learner_for_token(token)
                    complete(server.course.m4_stores,u)
                    # Test fixture: local access grant; real prerequisite path is
                    # separately verified by test_identity_and_real_prerequisites.
                    with server.course.m1.connect() as db:
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M4","mm110-local-course-access-r1"))
                    page.reload();expect(page.locator("#start")).to_be_visible();page.locator("#start").click()
                    expect(page.locator("#heading")).to_contain_text("F22")
                    self.assertEqual(403,page.evaluate("async()=> (await fetch('/api/f22/progress')).status"))
                    for n in range(7):
                        a=page.evaluate("async()=> (await(await fetch('/api/m4-exam/active')).json()).current")
                        p,q,k=values(a)
                        if a["family"]=="F28":
                            m=json.loads(p)
                            page.locator("#constraint1").fill(m["constraints"][0])
                            if len(m["constraints"])==2:page.locator("#constraint2").fill(m["constraints"][1])
                            page.locator("#context-connective").select_option(m["connective"])
                            fill_set(page,"context-domain",m["domain"])
                            page.locator("#context-kind").select_option(m["kind"])
                            page.locator("#context-unit").fill(m["unit"])
                        elif a["family"]!="F22":fill_step(page,a["family"],p)
                        else:expect(page.locator("#step")).to_be_hidden()
                        fill_set(page,"solution",q)
                        page.get_by_label(a["choices"][k],exact=True).check()
                        page.get_by_role("button",name="Registrar y continuar").click()
                        expect(page.locator("#status")).to_contain_text(str(n+1)+" de 7")
                        expect(page.locator("#review")).to_be_hidden()
                        if n==3:page.reload();expect(page.locator("#status")).to_contain_text("4 de 7")
                    expect(page.locator("#finish-title")).to_be_focused()
                    page.reload()
                    expect(page.locator("#finish-title")).to_be_focused()
                    page.keyboard.press("Tab")
                    expect(page.locator("#finish")).to_be_focused()
                    page.keyboard.press("Enter")
                    expect(page.locator("#review-heading")).to_be_focused()
                    expect(page.locator("#score")).to_have_text("7 de 7 aciertos.")
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    r=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("M4_EXAM_AXE",len(r["passes"]),[x["id"] for x in r["incomplete"]],[x["id"] for x in r["violations"]],flush=True)
                    self.assertEqual([],r["violations"])
                    page.reload();expect(page.locator("#last")).to_be_visible()
                    page.locator("#last").click();expect(page.locator("#score")).to_have_text("7 de 7 aciertos.")
                    expect(page.locator("#bar")).to_have_attribute("value","7")
                    expect(page.locator("#review-heading")).to_be_focused()
                    page.locator("#again").click()
                    expect(page.locator("#status")).to_be_focused()
                    print("MM110_EXAM_FOCUS M4",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_contextual_transfer_block_mobile(self):
        from test_mm110_m4_cumulative import native_submit
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port);page.goto(url+"/m4-exam")
                    expect(page.locator("#status")).to_contain_text("Completa las siete")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    u=server.course.m2.learner_for_token(token)
                    with server.course.m1.connect() as db:
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M4","mm110-local-course-access-r1"))
                    for n in range(22,29):
                        family="F"+str(n);store=server.course.m4_stores[family]
                        for _ in range(4):
                            a=store.start(u);self.assertTrue(native_submit(store,u,a)["accepted"])
                        page.goto(url+"/m4-f"+str(n));page.locator("#start").click()
                        expect(page.locator("#stage")).to_have_text("route · T")
                        for panel in ("explore","order-demo","compound-demo","context-demo","absolute-demo","rational-demo","poly-demo","sign-builder"):
                            expect(page.locator("#"+panel)).to_be_hidden()
                        a=page.evaluate("async f=>await(await fetch('/api/'+f+'/active')).json()",family.lower())
                        self.assertEqual("m4-f"+str(n)+"-t-3",a["id"])
                        self.assertFalse({"expected","model","feedback","correct_reason"}&set(a))
                        if n == 26:
                            expect(page.locator("#choices")).not_to_contain_text("valor 11")
                        p,z,k=values(a)
                        if n==28:
                            page.locator("#constraint1").fill("4x>=27")
                            page.locator("#constraint2").fill("3x<29")
                            page.locator("#context-connective").select_option("AND")
                            fill_set(page,"context-domain","[0,14]")
                            page.locator("#context-kind").select_option("integer")
                            page.locator("#context-unit").fill("cajas")
                        elif n!=22:fill_step(page,family,p)
                        else:expect(page.locator("#step-field")).to_be_hidden()
                        fill_set(page,"solution",z)
                        page.get_by_label(a["choices"][k],exact=True).check()
                        page.get_by_role("button",name="Registrar respuesta").click()
                        expect(page.locator("#feedback")).to_contain_text("Correcto.")
                        expect(page.locator("#feedback")).to_be_focused()
                        self.assertEqual("MASTERED",store.progress(u)["mastery"])
                        page.locator("#next").click();expect(page.locator("#status")).to_be_focused()
                        print("MM110_M4_CONTEXTUAL_TRANSFER "+family,flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
