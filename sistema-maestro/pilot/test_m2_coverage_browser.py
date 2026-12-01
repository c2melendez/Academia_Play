"""Mobile coverage diagnostic real interaction."""
import sys,tempfile,threading,unittest,os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
sys.path.insert(0,str(ROOT/"tests"))
from mm110_m2_f08 import Store,ALL_INDEX
from mm110_m2_f08_http import Server
from test_mm110_m2_coverage import values
from test_mm110_m2_f12_f13 import solve

class M2CoverageBrowser(unittest.TestCase):
    def test_coverage_mobile(self):
        with tempfile.TemporaryDirectory() as tmp,Server(("127.0.0.1",0),Store(Path(tmp)/"m2.sqlite")) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch()
                    page=browser.new_page(viewport={"width":390,"height":844})
                    page.goto("http://127.0.0.1:"+str(server.server_port)+"/m2-f08")
                    expect(page.locator("#start")).to_be_visible()
                    token=next(c["value"] for c in page.context.cookies() if c["name"]=="m2f08")
                    u=server.store.learner_for_token(token)
                    for _ in range(5):self.assertTrue(solve(server.store,u,server.store.start(u,"F08"))["accepted"])
                    page.reload()
                    expect(page.locator("#coverage-summary")).to_contain_text("3 de 6")
                    page.locator("#coverage-start").click()
                    expect(page.locator("#stage")).to_contain_text("Cobertura complementaria")
                    page.reload()
                    expect(page.locator("#stage")).to_contain_text("Cobertura complementaria")
                    a=page.evaluate("async()=>await(await fetch('/api/f08/active')).json()")
                    ex,p,q,lcd,key=values(a["id"])
                    page.locator("#excluded").fill("; ".join(ex))
                    page.get_by_label(ALL_INDEX[a["id"]]["choices"][key],exact=True).check()
                    page.locator("#answer button").click()
                    expect(page.locator("#coverage-summary")).to_contain_text("4 de 6")
                    expect(page.locator("#status")).to_contain_text("alcanzado")
                    page.evaluate(Path(os.environ["F01_AXE_PATH"]).read_text(encoding="utf8"))
                    r=page.evaluate("async()=>await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                    print("M2_COVERAGE_AXE",len(r["passes"]),[x["id"] for x in r["incomplete"]],[x["id"] for x in r["violations"]],flush=True)
                    self.assertEqual([],r["violations"])
                    browser.close()
            finally:server.shutdown();thread.join(timeout=5)
