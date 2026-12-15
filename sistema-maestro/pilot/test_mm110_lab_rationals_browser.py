"""General M2 lab: actual mobile contrast, domain, reset and accessibility."""
import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_course_http import Server

class RationalLabBrowser(unittest.TestCase):
    def test_general_rational_radical_models_mobile(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"db.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":320,"height":844})
                    base="http://127.0.0.1:"+str(server.server_port)
                    page.goto(base+"/#laboratorios")
                    page.get_by_role("link",name="Abrir laboratorio de racionales y radicales").click()
                    expect(page.locator("#work")).to_be_visible()
                    page.locator("#prediction").fill("17;19")
                    page.locator("#contrast").press("Enter")
                    expect(page.locator("#result-title")).to_be_focused()
                    expect(page.locator("#excluded-text")).to_have_text("Dominio original: R excepto 17; 19")
                    expect(page.locator("#point-result")).to_contain_text("no definido")
                    expect(page.locator("#line [data-excluded=true]")).to_have_count(2)
                    page.locator("#operation").select_option("divide")
                    expect(page.locator("#result")).to_be_hidden()
                    page.locator("#prediction").fill("-13;17;19")
                    page.locator("#contrast").click()
                    expect(page.locator("#feedback")).to_contain_text("Tu predicción coincide")
                    page.locator("#mode").select_option("sum")
                    for field,value in (("s","17"),("m","2"),("n","2"),("a","5"),("b","5")):
                        page.locator("#"+field).fill(value)
                    page.locator("#prediction").fill("17")
                    page.locator("#contrast").click()
                    expect(page.locator("#result-expression")).to_have_text("Resultado: 0")
                    expect(page.locator("#point-result")).to_contain_text("no definido")
                    page.locator("#mode").select_option("complex")
                    page.locator("#point").fill("24")
                    page.locator("#prediction").fill("17;24")
                    page.locator("#contrast").click()
                    expect(page.locator("#point-result")).to_contain_text("no definido")
                    page.locator("#mode").select_option("root")
                    page.locator("#prediction").fill("no real")
                    page.locator("#contrast").click()
                    expect(page.locator("#result-expression")).to_have_text("Resultado: no real")
                    page.locator("#index").select_option("3")
                    page.locator("#prediction").fill("-6;2")
                    page.locator("#contrast").click()
                    expect(page.locator("#result-expression")).to_have_text("Resultado: -6*cbrt(2)")
                    page.locator("#mode").select_option("domain")
                    page.locator("#choice").select_option("no")
                    page.locator("#contrast").click()
                    expect(page.locator("#result-expression")).to_have_text("Resultado: x ≤ 19/7")
                    page.locator("#mode").select_option("conjugate")
                    page.locator("#prediction").fill("-11")
                    page.locator("#contrast").click()
                    expect(page.locator("#feedback")).to_contain_text("Tu predicción coincide")
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth<=innerWidth"))
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    audit=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    self.assertEqual([],audit["violations"])
                    page.get_by_role("button",name="Reiniciar modelo").click()
                    expect(page.locator("#result")).to_be_hidden()
                    expect(page.locator("#prediction")).to_have_value("")
                    expect(page.locator("#a")).to_be_focused()
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
