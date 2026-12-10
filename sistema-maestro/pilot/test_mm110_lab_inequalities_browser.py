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
                    coefficient = page.locator("#a")
                    coefficient.fill("0")
                    page.locator("#contrast").press("Enter")
                    expect(coefficient).to_be_focused()
                    expect(coefficient).to_have_attribute("aria-invalid", "true")
                    expect(coefficient).to_have_accessible_description(
                        "Usa un coeficiente distinto de cero. Con a = 0, la expresión es constante y el modelo de distancia pierde su centro único."
                    )
                    expect(page.locator("#result")).to_be_hidden()
                    expect(page.locator("#prediction")).to_have_value("interior")
                    coefficient.fill("-5")
                    expect(coefficient).not_to_have_attribute("aria-invalid", "true")
                    expect(page.locator("#error")).to_be_empty()
                    page.locator("#contrast").press("Enter")
                    expect(page.locator("#solution")).to_have_text("[11/5,23/5]")
                    expect(page.locator("#result-title")).to_be_focused()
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

    def test_compound_and_sign_models_mobile(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":320,"height":844})
                    page.goto("http://127.0.0.1:"+str(server.server_port)+"/laboratorio-inecuaciones")
                    expect(page.locator("#lab-menu")).to_be_visible()
                    page.locator("#lab-mode").select_option("compound")
                    page.locator("#ext-prediction").select_option("no")
                    page.locator("#ext-submit").click()
                    expect(page.locator("#ext-rows")).to_contain_text("(19/7,23/5]")
                    page.locator("#ext-connector").select_option("or")
                    expect(page.locator("#ext-result")).to_be_hidden()
                    page.locator("#ext-prediction").select_option("yes")
                    page.locator("#ext-submit").click()
                    expect(page.locator("#ext-rows")).to_contain_text("(-∞,∞)")
                    page.locator("#lab-mode").select_option("sign")
                    page.locator("#ext-t").fill("7");page.locator("#ext-n").fill("7");page.locator("#ext-d").fill("1")
                    page.locator("#ext-prediction").select_option("undefined")
                    page.locator("#ext-submit").click()
                    expect(page.locator("#ext-feedback")).to_contain_text("Tu predicción coincide")
                    expect(page.locator("#ext-details")).to_contain_text("denominador original es cero")
                    expect(page.locator("#ext-rows")).to_contain_text("(-∞,7) ∪ (7,∞)")
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    self.assertEqual([],result["violations"])
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)

    def test_context_projection_and_sign_table_mobile(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":320,"height":844})
                    page.goto("http://127.0.0.1:"+str(server.server_port)+"/laboratorio-inecuaciones")
                    expect(page.locator("#lab-menu")).to_be_visible()
                    page.locator("#lab-mode").select_option("context")
                    page.locator("#ext-n").fill("9");page.locator("#ext-d").fill("2")
                    page.locator("#ext-prediction").select_option("yes");page.locator("#ext-submit").press("Enter")
                    expect(page.locator("#ext-feedback")).to_contain_text("Tu predicción coincide")
                    expect(page.get_by_role("heading", name="Contraste de la predicción")).to_be_focused()
                    expect(page.locator("#ext-rows")).to_contain_text("(46/11,51/11)")
                    expect(page.locator("#ext-line")).to_have_attribute("viewBox","0 0 360 290")
                    expect(page.locator("#ext-line text")).to_have_count(5)
                    self.assertGreater(page.locator("#ext-line").bounding_box()["height"],180)
                    page.locator("#ext-kind").select_option("integer")
                    expect(page.locator("#ext-result")).to_be_hidden()
                    page.locator("#ext-prediction").select_option("no");page.locator("#ext-submit").click()
                    expect(page.locator("#ext-feedback")).to_contain_text("no contiene ningún entero")
                    expect(page.locator("#ext-details")).to_contain_text("No es un número entero de ciclos")
                    expect(page.locator("#ext-rows dd").last).to_have_text("∅")
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    self.assertEqual([],result["violations"])
                    page.locator("#lab-mode").select_option("sign")
                    page.locator("#ext-t").fill("7");page.locator("#ext-n").fill("7");page.locator("#ext-d").fill("1")
                    page.locator("#ext-prediction").select_option("undefined");page.locator("#ext-submit").click()
                    expect(page.locator("#critical-points")).to_contain_text("x=7: hueco")
                    expect(page.locator("#sign-cells li")).to_have_count(3)
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
