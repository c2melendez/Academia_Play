"""Reuse native geometry and function labs without any assessment request."""
import sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_course_http import Server

class VisualLabBrowser(unittest.TestCase):
    def test_general_visual_labs_reuse_without_attempts(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":375,"height":812})
                    base="http://127.0.0.1:"+str(server.server_port)
                    page.goto(base+"/#laboratorios")
                    expect(page.locator("#status")).to_have_text("Sesión local compartida entre módulos.")
                    before=page.evaluate("async()=>await (await fetch('/api/mm110/status')).json()")
                    requests=[];errors=[]
                    page.on("request",lambda r:requests.append(r.url))
                    page.on("pageerror",lambda e:errors.append(str(e)))
                    page.get_by_role("link",name="Abrir laboratorio de geometría analítica").click()
                    expect(page.locator("main section a")).to_have_count(7)
                    page.locator("a[href='/laboratorio-visual/m5-f29']").click()
                    for slug in ("m5-f29","m6-f36","m7-f44","m8-f52","m9-f60"):
                        page.goto(base+"/laboratorio-visual/"+slug)
                        expect(page.locator("#lab")).to_be_visible()
                        expect(page.locator("#manipulation")).to_be_visible()
                        expect(page.locator("#controls")).to_be_hidden()
                        expect(page.locator("#question")).to_be_hidden()
                        expect(page.locator("#progress")).to_be_hidden()
                        expect(page.locator("#bridge-link")).to_have_attribute("href","/puentes#"+slug.split("-")[1].upper())
                        expect(page.locator("#status")).to_have_text("Exploración libre · sin crédito de dominio")
                        self.assertGreater(page.locator("#lab svg").count(),0)
                    page.goto(base+"/laboratorio-visual/m7-f44")
                    slider=page.locator("#controls-demo input[type=range]").first
                    old=page.locator("#lab svg").first.inner_html()
                    slider.evaluate("(e)=>{e.value=e.value===e.max?e.min:e.max;e.dispatchEvent(new Event('input',{bubbles:true}))}")
                    self.assertNotEqual(old,page.locator("#lab svg").first.inner_html())
                    page.goto(base+"/laboratorio-visual/funciones")
                    expect(page.locator("main section a")).to_have_count(32)
                    self.assertFalse([x for x in requests if "/api/" in x or not x.startswith(base)])
                    self.assertEqual([],errors)
                    after=page.evaluate("async()=>await (await fetch('/api/mm110/status')).json()")
                    self.assertEqual(before,after)
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    u=server.course.m2.learner_for_token(token)
                    server.course.f01.start_exam_set(u)
                    page.goto(base+"/laboratorio-visual/m5-f29")
                    expect(page).to_have_url(base+"/")
                    expect(page.locator("#active")).to_be_visible()
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
