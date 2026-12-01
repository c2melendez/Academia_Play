import json,os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"));sys.path.insert(0,str(ROOT/"tests"))
from mm110_course_http import Server
from test_mm110_m4_f28 import answer

class ContextBrowser(unittest.TestCase):
    def test_contextual_tutor(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/m4-f28")
                    expect(page.locator("#tutor-a")).to_be_visible()
                    expect(page.locator("#start")).to_be_hidden()
                    page.locator("#tutor-a").click()
                    expect(page.locator("#context-demo")).to_be_visible()
                    expect(page.locator("#model-result")).to_contain_text("0, 1, 2, 3")
                    page.locator("#model-limit").select_option("lt")
                    expect(page.locator("#model-result")).to_contain_text("0, 1, 2.")
                    page.goto(url+"/m4-f27")
                    expect(page).to_have_url(url+"/m4-f28")
                    a=page.evaluate("async()=>await(await fetch('/api/f28/active')).json()")
                    self.assertNotIn("model",a)
                    proof,q,k=answer(a);m=json.loads(proof)
                    page.locator("#constraint1").fill(m["constraints"][0])
                    page.locator("#context-domain").fill(m["domain"])
                    page.locator("#context-kind").select_option(m["kind"])
                    page.locator("#context-unit").fill(m["unit"])
                    page.locator("#solution").fill(q)
                    page.locator("input[name=reason]").nth(k).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_contain_text("Correcto")
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    r=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("F28_AXE",len(r["passes"]),[x["id"] for x in r["incomplete"]],[x["id"] for x in r["violations"]],flush=True)
                    self.assertEqual([],r["violations"])
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
