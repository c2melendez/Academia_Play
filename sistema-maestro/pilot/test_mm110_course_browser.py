"""Integrated course hub mobile navigation and shared session."""
import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from mm110_course_http import Server

class CourseBrowser(unittest.TestCase):
    def test_support_recovers_signs_from_hub(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch();page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url)
                    expect(page.locator("#support")).to_be_visible()
                    expect(page.locator("#support-target option")).to_have_count(67)
                    expect(page.locator("#support-target optgroup")).to_have_count(10)
                    page.locator("#support-target").select_option("F63")
                    expect(page.locator("#support-list li").filter(has_text="Preimagen afín").get_by_role("link")).to_have_attribute("href","/m8-f54")
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                    page.locator("#support-target").select_option("F03")
                    edge=page.locator("#support-list li").filter(has_text="foundation-sign")
                    expect(edge).to_contain_text("Aún no observada")
                    edge.get_by_role("link").click()
                    expect(page.locator("#item")).to_have_value("f01-a-sign-positive")
                    page.locator("#start").click()
                    page.locator("#answer").fill("-15")
                    page.locator('input[name="reason"][value="0"]').check()
                    page.locator("#form button[type=submit]").click()
                    expect(page.locator("#feedback")).to_contain_text("signos")
                    page.goto(url)
                    page.locator("#support-target").select_option("F03")
                    edge=page.locator("#support-list li").filter(has_text="foundation-sign")
                    expect(edge).to_contain_text("Revisar tras un intento")
                    edge.get_by_role("link").click()
                    expect(page.locator("#item")).to_have_value("f01-a-sign-recovery")
                    page.locator("#start").click()
                    page.locator("#answer").fill("24")
                    page.locator('input[name="reason"][value="0"]').check()
                    page.locator("#form button[type=submit]").click()
                    expect(page.locator("#feedback")).to_contain_text("Respuesta aceptada")
                    page.goto(url)
                    page.locator("#support-target").select_option("F03")
                    expect(page.locator("#support-list li").filter(has_text="foundation-sign")).to_contain_text("Observada sin ayuda")
                    expect(page.locator("#m1-state")).to_contain_text("Ruta bloqueada")
                    expect(page.locator("#support-list li").filter(has_text="Coeficiente ausente").get_by_role("link")).to_have_attribute("href","/m1#F02")
                    page.locator("#support-list li").filter(has_text="Coeficiente ausente").get_by_role("link").click()
                    expect(page.locator("#review-title")).to_contain_text("F02")
                    expect(page.locator("#practice-mode")).to_have_value("free")
                    browser.close()
            finally:
                server.shutdown();thread.join(timeout=5)

    def test_hub_navigation(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Path(tmp)/"course.sqlite") as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url)
                    expect(page.locator("#m1-state")).to_contain_text("Ruta bloqueada")
                    expect(page.locator("#m9-coverage")).to_contain_text("0 de 33 observadas")
                    expect(page.locator("#m0-coverage")).to_contain_text("0 de 8 observadas")
                    expect(page.locator("#m0-coverage")).to_contain_text("no equivale a certificación")
                    expect(page.locator("#m1-coverage")).to_contain_text("0 de 39 observadas")
                    expect(page.locator("#m1-coverage")).to_contain_text("no equivale a certificación")
                    expect(page.locator("#m2-coverage")).to_contain_text("0 de 38 observadas")
                    expect(page.locator("#m9-coverage")).to_contain_text("no equivale a certificación")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="mm110")
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("MM110_COURSE_AXE",len(result["passes"]),[x["id"] for x in result["incomplete"]],[x["id"] for x in result["violations"]],flush=True)
                    self.assertEqual([],result["violations"])
                    page.get_by_role("link",name="Abrir repaso y ruta M1").click()
                    expect(page.get_by_role("link",name="Volver al curso MM-110")).to_be_visible()
                    expect(page.locator("#activity")).to_be_enabled()
                    page.get_by_role("link",name="Volver al curso MM-110").click()
                    expect(page.locator("#m2-state")).to_contain_text("Ruta bloqueada")
                    page.get_by_role("link",name="Aprender distributividad y equivalencia").click()
                    expect(page.get_by_role("link",name="Volver al curso MM-110")).to_be_visible()
                    page.get_by_role("link",name="Volver al curso MM-110").click()
                    expect(page.locator("#m0-state")).to_contain_text("Ruta disponible")
                    self.assertEqual(token,next(c["value"] for c in page.context.cookies() if c["name"]=="mm110"))
                    self.assertTrue(page.evaluate("document.documentElement.scrollWidth <= innerWidth"))
                    browser.close()
            finally:
                server.shutdown();thread.join(timeout=5)
