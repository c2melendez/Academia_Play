"""Browser checks for both new bridges and intra-module isolation."""
import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
sys.path.insert(0,str(ROOT/"tests"))
from mm110_course_http import Server
from mm110_m3_f14 import ALL_INDEX
from test_mm110_m3_f15_f16 import FIXTURES

class QuadraticBrowser(unittest.TestCase):
    def test_quadratic_bridges(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    for f,other in (("f15","f16"),("f16","f15")):
                        page.goto(url+"/m3-"+f)
                        expect(page.locator("#status")).to_contain_text("Completa M0–M2")
                        expect(page.locator("#start")).to_be_hidden()
                        page.locator("#tutor-b").click()
                        a=page.evaluate("async f=>await(await fetch('/api/'+f+'/active')).json()",f)
                        self.assertEqual(403,page.evaluate("async f=>(await fetch('/api/'+f+'/progress')).status",other))
                        page.goto(url+"/m3-"+other)
                        expect(page).to_have_url(url+"/m3-"+f)
                        p,q,k=FIXTURES[a["id"]]
                        page.locator("#step").fill(p);page.locator("#solution").fill(q)
                        page.get_by_label(ALL_INDEX[a["id"]]["choices"][k],exact=True).check()
                        page.get_by_role("button",name="Registrar respuesta").click()
                        expect(page.locator("#feedback")).to_be_focused()
                        print("MM110_FOCUS_RETURN "+f.upper(),flush=True)
                        if f=="f15":
                            expect(page.locator("#factor-panel")).to_be_visible()
                            page.locator("#sign").click()
                            expect(page.locator("#root-branch")).to_contain_text("x = -3")
                        else:
                            expect(page.locator("#square-panel")).to_be_visible()
                            page.locator("#area").click()
                            expect(page.locator("#area-result")).to_be_visible()
                            # Independent predictions for all six a/k cases;
                            # check geometry, text and reset on each parameter change.
                            for acoef,kval,count,D in ((1,-4,2,16),(1,0,1,0),(1,4,0,-16),(-1,-4,0,-16),(-1,0,1,0),(-1,4,2,16)):
                                page.locator("#disc-a").select_option(str(acoef))
                                page.locator("#disc-k").select_option(str(kval))
                                expect(page.locator("#disc-explanation")).to_be_hidden()
                                expect(page.locator("#disc-check")).to_be_disabled()
                                page.locator("#disc-predict").select_option(str((count+1)%3))
                                page.locator("#disc-check").click()
                                expect(page.locator("#disc-feedback")).to_contain_text("Revisa tu predicción")
                                expect(page.locator("#disc-result")).to_contain_text("D="+str(D)+";")
                                expect(page.locator("#disc-roots circle")).to_have_count(count)
                                expect(page.locator("#disc-vertex")).to_have_attribute("cy",str(100-6*kval))
                                if count==2:
                                    expect(page.locator("#disc-roots circle").nth(0)).to_have_attribute("cx","74")
                                    expect(page.locator("#disc-roots circle").nth(1)).to_have_attribute("cx","242")
                                if count==1:
                                    expect(page.locator("#disc-roots circle")).to_have_attribute("cx","158")
                                page.locator("#disc-predict").select_option(str(count))
                                page.locator("#disc-check").click()
                                expect(page.locator("#disc-feedback")).to_contain_text("Predicción correcta")

                        page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                        r=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                        print(f.upper()+"_AXE",len(r["passes"]),[x["id"] for x in r["incomplete"]],[x["id"] for x in r["violations"]],flush=True)
                        self.assertEqual([],r["violations"])
                        page.locator("#next").click()
                        expect(page.locator("#status")).to_be_focused()
                        expect(page.locator("#status")).to_contain_text("0 de 5")
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_quadratic_transfer_recovers_a_malformed_proof(self):
        from test_mm110_m3_cumulative import values
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/m3-f15")
                    expect(page.locator("#status")).to_contain_text("0 de 5 etapas")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    learner=server.course.m2.learner_for_token(token)
                    with server.course.m1.connect() as db:
                        db.execute("INSERT INTO mm110_access VALUES (?,?,?)",(learner,"M3","mm110-local-course-access-r1"))
                    predecessor=server.course.m3_stores["F14"]
                    self.assertFalse(server.course.m3_ready(learner,"F15"))
                    for _ in range(5):
                        prior=predecessor.start(learner)
                        self.assertTrue(predecessor.submit(learner,prior["attempt_id"],*values(prior))["accepted"])
                    for family,invalid in (("F15","-13;@@@"),("F16","1;3;-11;@@@")):
                        self.assertTrue(server.course.m3_ready(learner,family))
                        store=server.course.m3_stores[family]
                        for _ in range(4):
                            a=store.start(learner)
                            self.assertTrue(store.submit(learner,a["attempt_id"],*values(a))["accepted"])
                        page.goto(url+"/m3-"+family.lower())
                        page.locator("#start").click()
                        expect(page.locator("#stage")).to_have_text("Ruta · T")
                        for panel in ("#factor-panel","#square-panel"):
                            expect(page.locator(panel)).to_be_hidden()
                        a=store.active(learner)
                        self.assertEqual(f"m3-{family.lower()}-t-3",a["id"])
                        p,q,k=values(a)
                        before=store.progress(learner)
                        page.locator("#step").fill(invalid)
                        page.locator("#solution").fill("999")
                        page.get_by_label(a["choices"][k],exact=True).check()
                        submit=page.get_by_role("button",name="Registrar respuesta")
                        with page.expect_response(f"**/api/{family.lower()}/submit") as corrected:
                            submit.click()
                        self.assertEqual({"status":"INVALID_INPUT"},corrected.value.json())
                        self.assertEqual(before,store.progress(learner))
                        self.assertEqual(a,store.active(learner))
                        for panel in ("#factor-panel","#square-panel"):
                            expect(page.locator(panel)).to_be_hidden()
                        page.locator("#step").fill(p)
                        page.locator("#solution").fill(q)
                        submit.click()
                        expect(page.locator("#feedback")).to_contain_text("Correcto.")
                        page.locator("#next").click()
                    browser.close()
            finally:
                server.shutdown()
                thread.join(timeout=5)
