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
                    expect(page.locator("#model-panel")).to_be_visible()
                    page.locator("#width-model").fill("5")
                    expect(page.locator("#model-area")).to_have_text("40")
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    r=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("F21_AXE",len(r["passes"]),[x["id"] for x in r["incomplete"]],[x["id"] for x in r["violations"]],flush=True)
                    self.assertEqual([],r["violations"])
                    page.locator("#next").click()
                    expect(page.locator("#status")).to_contain_text("0 de 5")
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
