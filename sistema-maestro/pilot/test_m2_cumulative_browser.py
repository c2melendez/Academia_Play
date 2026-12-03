"""Real browser cumulative exam with reload, cross-route barrier and axe."""
import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
sys.path.insert(0,str(ROOT/"tests"))
from mm110_m2_f08 import Store
from mm110_m2_f08_http import Server
from test_mm110_m2_cumulative import complete,answer_for

class CumulativeM2Browser(unittest.TestCase):
    def test_cumulative_exam_resume_and_review(self):
        with tempfile.TemporaryDirectory() as tmp, Server(("127.0.0.1",0),Store(Path(tmp)/"m2.sqlite")) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/m2-exam")
                    expect(page.locator("#availability")).to_contain_text("Completa las seis familias")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="m2f08")
                    learner=server.store.learner_for_token(token)
                    complete(server.store,learner)
                    page.reload()
                    page.locator("#start").click()
                    expect(page.locator("#question-title")).to_contain_text("Pregunta 1")
                    def axe(label):
                        page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                        r=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                        print("M2_CUMULATIVE_AXE",label,len(r["passes"]),[x["id"] for x in r["incomplete"]],[x["id"] for x in r["violations"]],flush=True)
                        self.assertEqual([],r["violations"])
                    axe("active")
                    active=page.evaluate("async()=>await(await fetch('/api/m2-exam/status')).json()")
                    page.goto(url+"/m2-f08")
                    expect(page).to_have_url(url+"/m2-exam")
                    expect(page.locator("#question-title")).to_contain_text("Pregunta 1")
                    self.assertEqual(active,page.evaluate("async()=>await(await fetch('/api/m2-exam/status')).json()"))
                    self.assertEqual(403,page.evaluate("async()=> (await fetch('/api/f08/progress')).status"))
                    for n in range(6):
                        v=page.evaluate("async()=>await(await fetch('/api/m2-exam/status')).json()")
                        a=v["question"];r=answer_for(a)
                        if a["family"] not in ("F12","F13"):page.locator("#exclusions").fill("; ".join(r["exclusions"]))
                        if a["family"]!="F08":page.locator("#numerator").fill(r["numerator"])
                        if a["family"] not in ("F08","F12"):page.locator("#denominator").fill(r["denominator"])
                        if a["family"]=="F10":page.locator("#lcd").fill(r["lcd"])
                        page.locator("input[name=reason]").nth(r["reason"]).check()
                        page.get_by_role("button",name="Registrar respuesta").click()
                        expect(page.locator("#status")).to_contain_text(str(n+1)+" de 6")
                        expect(page.locator("#review")).to_be_hidden()
                    expect(page.locator("#finish-title")).to_be_focused()
                    page.reload()
                    expect(page.locator("#finish")).to_be_visible()
                    expect(page.locator("#finish-title")).to_be_focused()
                    axe("ready")
                    page.keyboard.press("Tab")
                    expect(page.locator("#finish")).to_be_focused()
                    page.keyboard.press("Enter")
                    expect(page.locator("#review-title")).to_be_focused()
                    expect(page.locator("#score")).to_have_text("Resultado: 6 de 6.")
                    expect(page.locator("#reviews article")).to_have_count(6)
                    axe("review")
                    page.reload()
                    expect(page.locator("#score")).to_have_text("Resultado: 6 de 6.")
                    page.locator("#again").click()
                    expect(page.locator("#status")).to_be_focused()
                    print("MM110_EXAM_FOCUS M2",flush=True)
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                    browser.close()
            finally:
                server.shutdown()
                thread.join(timeout=5)
