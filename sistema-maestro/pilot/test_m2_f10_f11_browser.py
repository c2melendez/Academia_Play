"""Real browser test: F10 and F11 bridges and route."""
import os,sys,tempfile,threading,unittest
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
sys.path.insert(0,str(ROOT/"tests"))
from mm110_m2_f08 import Store,ALL_INDEX
from mm110_m2_f08_http import Server
from test_mm110_m2_f10_f11 import FIXTURES,solve

class BrowserF10F11(unittest.TestCase):
    def test_bridges(self):
        with tempfile.TemporaryDirectory() as tmp, Server(("127.0.0.1",0),Store(Path(tmp)/"m2.sqlite")) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    url="http://127.0.0.1:"+str(server.server_port)
                    page.goto(url+"/m2-f10")
                    expect(page.locator("#status")).to_contain_text("Completa F09")
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="m2f08")
                    learner=server.store.learner_for_token(token)
                    for family in ("F08","F09"):
                        for _ in range(5):
                            self.assertTrue(solve(server.store,learner,server.store.start(learner,family))["accepted"])
                    page.reload()
                    for family in ("F10","F11"):
                        if family=="F11":page.get_by_role("link",name="F11 Fracciones complejas").click()
                        page.locator("#start").click()
                        for n in range(1,6):
                            a=page.evaluate("async()=>await(await fetch('/api/f08/active')).json()")
                            p,q,ex,lcd,key=FIXTURES[a["id"]]
                            page.locator("#numerator").fill(p)
                            page.locator("#denominator").fill(q)
                            page.locator("#excluded").fill("; ".join(ex))
                            if lcd:page.locator("#lcd").fill(lcd)
                            page.get_by_label(ALL_INDEX[a["id"]]["choices"][key],exact=True).check()
                            submit = page.locator("#answer button")
                            if family == "F10" and n == 5:
                                expect(page.locator("#lcd-worked")).to_be_hidden()
                                page.locator("#numerator").fill("0")
                                page.locator("#lcd").fill("@@@")
                                with page.expect_response("**/api/f08/submit") as malformed:
                                    submit.click()
                                self.assertEqual({"status": "INVALID_INPUT"}, malformed.value.json())
                                expect(page.locator("#feedback")).to_contain_text("Formato inválido")
                                expect(page.locator("#status")).to_contain_text("4 de 5")
                                expect(page.locator("#lcd-worked")).to_be_hidden()
                                self.assertEqual(a, server.store.active(learner))
                                page.locator("#numerator").fill(p)
                                page.locator("#lcd").fill(lcd)
                            submit.click()
                            expect(page.locator("#feedback")).to_be_focused()
                            print("MM110_FOCUS_RETURN "+family,flush=True)
                            expect(page.locator("#status")).to_contain_text(str(n)+" de 5")
                            if n==2:
                                if family=="F10":
                                    page.locator("#lcd-reveal").click()
                                    expect(page.locator("#lcd-result")).to_be_visible()
                                    for case,pow1,pow2,m1,m2 in (("0",2,3,"(x+2)^2","(x−3)"),("1",3,2,"(x+2)^2","(x−3)^3"),("2",2,2,"(x−3)","(x+2)")):
                                        page.locator("#lcd-case").select_option(case)
                                        for x,y,msg in ((pow1-1,pow2,"Falta"),(pow1+1,pow2,"no mínimo"),(pow1,pow2,"Correcto")):
                                            page.locator("#lcd-p").fill(str(x))
                                            page.locator("#lcd-q").fill(str(y))
                                            page.locator("#lcd-check-depth").click()
                                            expect(page.locator("#lcd-depth-status")).to_contain_text(msg)
                                            if msg=="Correcto":
                                                expect(page.locator("#lcd-proof")).to_be_visible()
                                                expect(page.locator("#lcd-mult1")).to_have_text(m1)
                                                expect(page.locator("#lcd-mult2")).to_have_text(m2)
                                            else:expect(page.locator("#lcd-proof")).to_be_hidden()
                                    expect(page.locator("#status")).to_contain_text("2 de 5")
                                    print("MM110_F10_DEPTH 3 minimal denominator constructions 6 negative cases",flush=True)
                                else:
                                    page.locator("#complex-combine").click()
                                    expect(page.locator("#complex-result")).to_contain_text("exclusiones 0 y 4")
                                    page.locator("#complex-clear").click()
                                    expect(page.locator("#complex-result")).to_contain_text("x(1+3/x)")
                                page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                                r=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                                print(family+"_AXE",len(r["passes"]),[x["id"] for x in r["incomplete"]],[x["id"] for x in r["violations"]],flush=True)
                                self.assertEqual([],r["violations"])
                            if n<5:page.locator("#next").click()
                        expect(page.locator("#status")).to_contain_text("alcanzado")
                    browser.close()
            finally:
                server.shutdown()
                thread.join(timeout=5)
