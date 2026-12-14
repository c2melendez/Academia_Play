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
                            if a["id"] == "m2-f13-t-1":
                                expect(page.locator("#choices")).not_to_contain_text("10−4")
                            page.locator("#numerator").fill(p)
                            if f=="F13":page.locator("#denominator").fill(q)
                            page.get_by_label(ALL_INDEX[a["id"]]["choices"][key],exact=True).check()
                            submit=page.locator("#answer button")
                            if a["id"]=="m2-f13-t-1":
                                page.locator("#numerator").fill("@@@")
                                page.locator("#denominator").fill("sqrt(10)-2")
                                with page.expect_response("**/api/f13/submit") as response:
                                    submit.click()
                                self.assertEqual({"status":"INVALID_INPUT"},response.value.json())
                                expect(page.locator("#feedback")).to_contain_text("Formato inválido")
                                expect(page.locator("#status")).to_contain_text("4 de 5")
                                expect(page.locator("#conjugate-worked")).to_be_hidden()
                                self.assertEqual(a,server.store.active(learner))
                                page.locator("#numerator").fill(p)
                                page.locator("#denominator").fill(q)
                            submit.click()
                            expect(page.locator("#feedback")).to_be_focused()
                            print("MM110_FOCUS_RETURN "+f,flush=True)
                            expect(page.locator("#status")).to_contain_text(str(n)+" de 5")
                            if n==2:
                                if f=="F12":
                                    page.locator("#radical-x").fill("3")
                                    expect(page.locator("#radical-result")).to_contain_text("raíz principal = 5")
                                    for case,m,d,value in (("0",2,3,"4"),("1",1,2,"no real"),("2",-2,3,"1/4"),("3",-1,3,"indefinido"),("4",1,3,"-2"),("5",3,4,"8"),("6",1,2,"0")):
                                        page.locator("#power-case").select_option(case)
                                        page.locator("#power-m").fill(str(2*m))
                                        page.locator("#power-n").fill(str(2*d))
                                        page.locator("#power-value").fill(value)
                                        page.locator("#power-check").click()
                                        expect(page.locator("#power-status")).to_contain_text("Reduce")
                                        expect(page.locator("#power-proof")).to_be_hidden()
                                        page.locator("#power-m").fill(str(m))
                                        page.locator("#power-n").fill(str(d))
                                        page.locator("#power-value").fill("999")
                                        page.locator("#power-check").click()
                                        expect(page.locator("#power-status")).to_contain_text("Revisa")
                                        page.locator("#power-value").fill(value)
                                        page.locator("#power-check").click()
                                        expect(page.locator("#power-status")).to_contain_text("Correcto")
                                        expect(page.locator("#power-proof")).to_be_visible()
                                    expect(page.locator("#status")).to_contain_text("2 de 5")
                                    print("MM110_F12_DEPTH 7 exponent cases 14 negative checks",flush=True)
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
