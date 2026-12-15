"""Integrated general algebra lab: actual mobile interactions, exact contrast and reset."""
import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_course_http import Server

class AlgebraLabBrowser(unittest.TestCase):
    def test_general_algebra_models_mobile(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":320,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port)
                    page.goto(base+"/#laboratorios")
                    page.get_by_role("link",name="Abrir laboratorio de fundamentos y álgebra").click()
                    expect(page.locator("#work")).to_be_visible()
                    page.locator("#prediction").fill("1")
                    page.locator("#contrast").press("Enter")
                    expect(page.locator("#result-title")).to_be_focused()
                    expect(page.locator("#result-expression")).to_have_text("Resultado: 1")
                    expect(page.locator("#coefficient-table")).to_contain_text("-9")
                    page.locator("#operation").select_option("subtract")
                    expect(page.locator("#result")).to_be_hidden()
                    page.locator("#b").fill("5/3,-7,9")
                    page.locator("#prediction").fill("0")
                    page.locator("#contrast").click()
                    expect(page.locator("#degree")).to_have_text("Grado del cero: no definido.")
                    page.locator("#mode").select_option("product")
                    page.locator("#prediction").fill("35/3,33/2,-6")
                    page.locator("#contrast").click()
                    expect(page.locator("#product-table")).to_contain_text("-7/2*x")
                    expect(page.locator("#sample")).to_contain_text("producto=62/3")
                    expect(page.locator("#area")).to_be_visible()
                    page.locator("#point").fill("4")
                    expect(page.locator("#result")).to_be_hidden()
                    page.locator("#contrast").click()
                    expect(page.locator("#sample")).to_contain_text("No es un rectángulo físico")
                    expect(page.locator("#area")).to_be_hidden()
                    page.locator("#mode").select_option("factor")
                    page.locator("#valid-prediction").select_option("yes")
                    page.locator("#contrast").click()
                    expect(page.locator("#identity")).to_have_text("Identidad: sí")
                    page.locator("#mode").select_option("division")
                    page.locator("#remainder").fill("0,1")
                    page.locator("#target").fill("35/3,35/2,-6")
                    page.locator("#valid-prediction").select_option("no")
                    page.locator("#contrast").click()
                    expect(page.locator("#identity")).to_have_text("Identidad: sí; condición del residuo: no")
                    expect(page.locator("#feedback")).to_contain_text("Tu predicción coincide")
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    audit=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    self.assertEqual([],audit["violations"])
                    page.get_by_role("button",name="Reiniciar modelo").click()
                    expect(page.locator("#result")).to_be_hidden()
                    expect(page.locator("#valid-prediction")).to_have_value("")
                    expect(page.locator("#a")).to_be_focused()
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
