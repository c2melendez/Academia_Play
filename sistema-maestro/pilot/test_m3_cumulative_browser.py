import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
sys.path.insert(0,str(ROOT/"tests"))
from mm110_course_http import Server
from test_mm110_m3_cumulative import complete,values
class CumulativeBrowser(unittest.TestCase):
    def test_balanced_exam_mobile(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/m3-exam")
                    expect(page.locator("#status")).to_contain_text("Completa las ocho")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    u=server.course.m2.learner_for_token(token)
                    complete(server.course.m3_stores,u)
                    # Test fixture: local access grant; real prerequisite path is
                    # separately verified by test_identity_and_real_prerequisites.
                    with server.course.m1.connect() as db:
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M3","mm110-local-course-access-r1"))
                    page.reload();expect(page.locator("#start")).to_be_visible();page.locator("#start").click()
                    expect(page.locator("#heading")).to_contain_text("F14")
                    self.assertEqual(403,page.evaluate("async()=> (await fetch('/api/f14/progress')).status"))
                    for n in range(8):
                        a=page.evaluate("async()=> (await(await fetch('/api/m3-exam/active')).json()).current")
                        p,q,k=values(a)
                        page.locator("#step").fill(p);page.locator("#solution").fill(q)
                        page.get_by_label(a["choices"][k],exact=True).check()
                        page.get_by_role("button",name="Registrar y continuar").click()
                        expect(page.locator("#status")).to_contain_text(str(n+1)+" de 8")
                        expect(page.locator("#review")).to_be_hidden()
                        if n==3:page.reload();expect(page.locator("#status")).to_contain_text("4 de 8")
                    expect(page.locator("#finish-title")).to_be_focused()
                    page.reload()
                    expect(page.locator("#finish-title")).to_be_focused()
                    page.keyboard.press("Tab")
                    expect(page.locator("#finish")).to_be_focused()
                    page.keyboard.press("Enter")
                    expect(page.locator("#review-heading")).to_be_focused()
                    expect(page.locator("#score")).to_have_text("8 de 8 aciertos.")
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    r=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("M3_EXAM_AXE",len(r["passes"]),[x["id"] for x in r["incomplete"]],[x["id"] for x in r["violations"]],flush=True)
                    self.assertEqual([],r["violations"])
                    page.reload();expect(page.locator("#last")).to_be_visible()
                    page.locator("#last").click();expect(page.locator("#score")).to_have_text("8 de 8 aciertos.")
                    expect(page.locator("#bar")).to_have_attribute("value","8")
                    expect(page.locator("#review-heading")).to_be_focused()
                    page.locator("#again").click()
                    expect(page.locator("#status")).to_be_focused()
                    print("MM110_EXAM_FOCUS M3",flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_contextual_transfer_block_mobile(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port);page.goto(url+"/m3-exam")
                    expect(page.locator("#status")).to_contain_text("Completa las ocho")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    u=server.course.m2.learner_for_token(token)
                    with server.course.m1.connect() as db:
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(u,"M3","mm110-local-course-access-r1"))
                    for n in range(14,22):
                        family="F"+str(n);store=server.course.m3_stores[family]
                        for _ in range(4):
                            a=store.start(u);self.assertTrue(store.submit(u,a["attempt_id"],*values(a))["accepted"])
                        page.goto(url+"/m3-f"+str(n));page.locator("#start").click()
                        expect(page.locator("#stage")).to_have_text("Ruta · T")
                        for panel in ("balance","factor","square","domain","substitution","radical","absolute","model"):
                            expect(page.locator("#"+panel+"-panel")).to_be_hidden()
                        a=page.evaluate("async f=>await(await fetch('/api/'+f+'/active')).json()",family.lower())
                        self.assertEqual("m3-f"+str(n)+"-t-3",a["id"])
                        self.assertFalse({"expected","spec","feedback","correct_reason"}&set(a))
                        p,z,k=values(a)
                        step=page.locator("#step")
                        solution=page.locator("#solution")
                        submit=page.get_by_role("button",name="Registrar respuesta")
                        page.get_by_label(a["choices"][k],exact=True).check()
                        malformed_after_wrong_proof={
                            17:"7|(x-7)*(x+5)|5x+1",18:"x^2-8x-32",
                            19:"-x^2+9x+9|-1;10",20:"5x-20;5x-13",
                            21:"x*(x+8)=105|cm|real>0",
                        }.get(n)
                        if malformed_after_wrong_proof:
                            prior=store.progress(u)
                            step.fill(malformed_after_wrong_proof)
                            solution.fill("@@@")
                            with page.expect_response(f"**/api/{family.lower()}/submit") as malformed:
                                submit.click()
                            self.assertEqual({"status":"INVALID_INPUT"},malformed.value.json())
                            self.assertEqual(prior,store.progress(u))
                            self.assertEqual(a["attempt_id"],store.start(u)["attempt_id"])
                            for panel in ("domain","substitution","radical","absolute","model"):
                                expect(page.locator("#"+panel+"-panel")).to_be_hidden()
                        step.fill(p);solution.fill(z)
                        submit.click()
                        expect(page.locator("#feedback")).to_be_focused()
                        expect(page.locator("#next")).to_be_visible()
                        self.assertEqual("MASTERED",store.progress(u)["mastery"])
                        page.locator("#next").click();expect(page.locator("#status")).to_be_focused()
                        print("MM110_M3_CONTEXTUAL_TRANSFER "+family,flush=True)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
