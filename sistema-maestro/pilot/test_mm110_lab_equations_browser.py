"""General M3 exploration: mobile, exact feedback, visible schema, focus and reset."""
import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_course_http import Server

class EquationLabBrowser(unittest.TestCase):
    def test_general_equation_models_mobile(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":320,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port)
                    page.goto(base+"/#laboratorios")
                    page.get_by_role("link",name="Abrir laboratorio de ecuaciones").click()
                    expect(page.locator("#work")).to_be_visible()
                    def contrast(want,solution):
                        page.locator("#prediction").select_option(want)
                        page.locator("#contrast").press("Enter")
                        expect(page.locator("#result-title")).to_be_focused()
                        expect(page.locator("#feedback")).to_contain_text("Tu predicción coincide")
                        expect(page.locator("#result-expression")).to_have_text("Soluciones: "+solution)
                    contrast("1","23/8")
                    expect(page.locator("#balance-panel")).to_be_visible()
                    page.locator("#operation").select_option("scale")
                    page.locator("#k").fill("0")
                    expect(page.locator("#result")).to_be_hidden()
                    contrast("1","23/8")
                    expect(page.locator("#result-rows tr").filter(has_text="Operación reversible")).to_contain_text("no")
                    expect(page.locator("#result-rows tr").filter(has_text="Soluciones después")).to_contain_text("R")
                    page.locator("#mode").select_option("quadratic")
                    contrast("1","-2")
                    page.locator("#c").fill("9")
                    contrast("0","vacío")
                    page.locator("#mode").select_option("rational")
                    contrast("restricted","R excepto 17")
                    expect(page.locator("#balance-panel")).to_be_hidden()
                    page.locator("#mode").select_option("higher")
                    contrast("3","0; -sqrt(11); sqrt(11)")
                    page.locator("#mode").select_option("radical")
                    contrast("1","17")
                    expect(page.locator("#result-rows")).to_contain_text("rechazado por signo")
                    page.locator("#mode").select_option("absolute")
                    contrast("1","-19/7")
                    expect(page.locator("#distance-svg [data-solution=true]")).to_have_count(1)
                    page.locator("#k").fill("-5")
                    contrast("0","vacío")
                    expect(page.locator("#distance-svg [data-solution=true]")).to_have_count(0)
                    page.locator("#mode").select_option("context")
                    contrast("0","vacío")
                    expect(page.locator("#distance-panel")).to_be_hidden()
                    page.locator("#budget").fill("87")
                    contrast("1","10")
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    audit=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    self.assertEqual([],audit["violations"])
                    page.get_by_role("button",name="Reiniciar modelo").click()
                    expect(page.locator("#result")).to_be_hidden()
                    expect(page.locator("#prediction")).to_have_value("")
                    expect(page.locator("#fixed")).to_be_focused()
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
