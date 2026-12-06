"""Integrated F14 repaso and prerequisite boundary in real Chromium."""
import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
sys.path.insert(0,str(ROOT/"tests"))
from mm110_course_http import Server
from mm110_m3_f14 import INDEX
from test_mm110_m3_f14 import FIXTURES

class F14Browser(unittest.TestCase):
    def test_balance_and_lock(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/m3-f14")
                    expect(page.locator("#status")).to_contain_text("Completa M0–M2")
                    expect(page.locator("#start")).to_be_hidden()
                    self.assertEqual(403,page.evaluate("async()=> (await fetch('/api/f14/start',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})).status"))
                    page.locator("#tutor-b").click()
                    a=page.evaluate("async()=>await(await fetch('/api/f14/active')).json()")
                    step,solution,key=FIXTURES[a["id"]]
                    page.locator("#step").fill(step);page.locator("#solution").fill(solution)
                    page.get_by_label(INDEX[a["id"]]["choices"][key],exact=True).check()
                    page.get_by_role("button",name="Registrar respuesta").click()
                    expect(page.locator("#feedback")).to_be_focused()
                    print("MM110_FOCUS_RETURN F14",flush=True)
                    expect(page.locator("#balance-panel")).to_be_visible()
                    page.locator("#remove").fill("3")
                    expect(page.locator("#left")).to_have_text("2x");expect(page.locator("#right")).to_have_text("8")
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    r=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("F14_AXE",len(r["passes"]),[x["id"] for x in r["incomplete"]],[x["id"] for x in r["violations"]],flush=True)
                    self.assertEqual([],r["violations"])
                    page.locator("#next").click()
                    expect(page.locator("#status")).to_be_focused()
                    expect(page.locator("#status")).to_contain_text("0 de 5")
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
