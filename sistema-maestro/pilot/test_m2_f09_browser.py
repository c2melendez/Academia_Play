"""Browser integration F08 -> F09, no answer disclosure before exam finish."""
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
sys.path.insert(0,str(ROOT/"tests"))
from mm110_m2_f08 import Store,ALL_INDEX
from mm110_m2_f08_http import Server
from test_mm110_m2_f09 import F08,FIXTURES,E08

class BrowserF09(unittest.TestCase):
    def test_interfamily_and_exam(self):
        with tempfile.TemporaryDirectory() as tmp, Server(("127.0.0.1",0),Store(Path(tmp)/"m2.sqlite")) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/m2-f09")
                    expect(page.locator("#status")).to_contain_text("Completa F08")
                    page.get_by_role("link",name="F08 Dominio").click()
                    page.locator("#tutor-a").click()
                    page.locator("#excluded").fill("7")
                    page.get_by_label(ALL_INDEX["m2-f08-a"]["choices"][0],exact=True).check()
                    page.locator("#answer button").click()
                    expect(page.locator("#feedback")).to_contain_text("Correcto")
                    expect(page.locator("#status")).to_contain_text("0 de 5")
                    page.locator("#next").click()
                    def answer(ex,p=None,q=None):
                        a=page.evaluate("async()=>await(await fetch('/api/f08/active')).json()")
                        self.assertNotIn("expected",a)
                        page.locator("#excluded").fill("; ".join(ex))
                        if p is not None:
                            page.locator("#numerator").fill(p)
                            page.locator("#denominator").fill(q)
                        page.get_by_label(ALL_INDEX[a["id"]]["choices"][0],exact=True).check()
                        page.locator("#answer button").click()
                        expect(page.locator("#feedback")).to_be_focused()
                        print("MM110_FOCUS_RETURN "+page.locator("#heading").inner_text().split(" · ")[1].split()[0],flush=True)
                    for n,(i,ex) in enumerate(F08.items(),1):
                        answer(ex)
                        expect(page.locator("#status")).to_contain_text(str(n)+" de 5")
                        if n<5:page.locator("#next").click()
                    page.locator("#exam-start").click()
                    answer(E08["m2-f08-e-1"])
                    expect(page.locator("#feedback")).to_contain_text("Respuesta registrada")
                    page.reload()
                    expect(page.locator("#finish-exam")).to_be_visible()
                    page.locator("#finish-exam").click()
                    expect(page.locator("#feedback")).to_contain_text("no altera el dominio")
                    page.get_by_role("link",name="F09 Reducción y operaciones").click()
                    page.locator("#start").click()
                    for n,i in enumerate(("a","b","c1-1","c2-1","t-1"),1):
                        p,q,ex=FIXTURES["m2-f09-"+i]
                        answer(ex,p,q)
                        expect(page.locator("#status")).to_contain_text(str(n)+" de 5")
                        if n==2:
                            expect(page.locator("#factor-worked")).to_be_visible()
                            page.locator("#factor-cancel").click()
                            expect(page.locator("#factor-reduced")).to_be_visible()
                            expect(page.locator("#factor-reduced")).to_contain_text("x distinto de 7")
                        if n<5:page.locator("#next").click()
                    expect(page.locator("#status")).to_contain_text("alcanzado")
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    r=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("F09_AXE",len(r["passes"]),[x["id"] for x in r["incomplete"]],[x["id"] for x in r["violations"]],flush=True)
                    self.assertEqual([],r["violations"])
                    browser.close()
            finally:
                server.shutdown()
                thread.join(timeout=5)
