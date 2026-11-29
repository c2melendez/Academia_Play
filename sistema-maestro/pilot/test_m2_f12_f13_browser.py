"""Chromium radical bridges, persistence, accessibility and exact input."""
import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
sys.path.insert(0,str(ROOT/"tests"))
from mm110_m2_f08 import Store,ALL_INDEX
from mm110_m2_f08_http import Server
from test_mm110_m2_f12_f13 import FIXTURES,solve

class BrowserF12F13(unittest.TestCase):
    def test_radical_bridges(self):
        with tempfile.TemporaryDirectory() as tmp, Server(("127.0.0.1",0),Store(Path(tmp)/"m2.sqlite")) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/m2-f12")
                    expect(page.locator("#status")).to_contain_text("Completa F11")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="m2f08")
                    learner=server.store.learner_for_token(token)
                    for f in ("F08","F09","F10","F11"):
                        for _ in range(5):
                            self.assertTrue(solve(server.store,learner,server.store.start(learner,f))["accepted"])
                    page.reload()
                    for f in ("F12","F13"):
                        if f=="F13":page.get_by_role("link",name="F13 Racionalización").click()
                        page.locator("#start").click()
                        for n in range(1,6):
                            a=page.evaluate("async()=>await(await fetch('/api/f08/active')).json()")
                            p,q,key=FIXTURES[a["id"]]
                            if a["stage"] in ("C1","C2","T"):
                                self.assertNotIn(p,page.locator("#numerator-label").inner_text())
                                self.assertTrue(page.locator("#radical-worked").is_hidden())
                                self.assertTrue(page.locator("#conjugate-worked").is_hidden())
                            page.locator("#numerator").fill(p)
                            if f=="F13":page.locator("#denominator").fill(q)
                            page.get_by_label(ALL_INDEX[a["id"]]["choices"][key],exact=True).check()
                            page.locator("#answer button").click()
                            expect(page.locator("#status")).to_contain_text(str(n)+" de 5")
                            if n==2:
                                if f=="F12":
                                    page.locator("#radical-x").fill("3")
                                    expect(page.locator("#radical-result")).to_contain_text("raíz principal = 5")
                                else:
                                    page.locator("#conjugate-reveal").click()
                                    expect(page.locator("#conjugate-result")).to_be_visible()
                                page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                                result=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                                print(f+"_AXE",len(result["passes"]),[x["id"] for x in result["incomplete"]],[x["id"] for x in result["violations"]],flush=True)
                                self.assertEqual([],result["violations"])
                            if n<5:page.locator("#next").click()
                        expect(page.locator("#status")).to_contain_text("alcanzado")
                    browser.close()
            finally:
                server.shutdown()
                thread.join(timeout=5)
