"""Native general laboratory, mobile keyboard and exact result contrast."""
import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_course_http import Server

class LabInequalitiesBrowser(unittest.TestCase):
    def test_mobile_prediction_reset_and_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":320,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port)
                    page.goto(base);page.get_by_role("link",name="Abrir laboratorio de inecuaciones").click()
                    expect(page.locator("#work")).to_be_visible()
                    page.locator("#prediction").select_option("interior")
                    page.locator("#contrast").click()
                    expect(page.locator("#solution")).to_have_text("[11/5,23/5]")
                    expect(page.locator("#membership")).to_have_text("Sí")
                    expect(page.locator("#line [data-endpoint=closed]")).to_have_count(2)
                    page.locator("#relation").select_option(">")
                    expect(page.locator("#result")).to_be_hidden()
                    page.locator("#prediction").select_option("exterior")
                    page.locator("#contrast").click()
                    expect(page.locator("#solution")).to_have_text("(-∞,11/5) ∪ (23/5,∞)")
                    expect(page.locator("#membership")).to_have_text("No")
                    expect(page.locator("#line [data-endpoint=open]")).to_have_count(2)
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    self.assertEqual([],result["violations"])
                    page.get_by_role("button",name="Reiniciar modelo").click()
                    expect(page.locator("#result")).to_be_hidden()
                    expect(page.locator("#prediction")).to_have_value("")
                    expect(page.locator("#relation")).to_have_value("<=")
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
